"""GoogleOidcClient against a fake Google (httpx.MockTransport), with a locally generated signing key."""

import json
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from joserfc import jwt
from joserfc.jwk import RSAKey

from app.contexts.identity.domain.errors import IdentityError, IdentityErrorCode
from app.contexts.identity.infrastructure.google_client import GoogleOidcClient

pytestmark = [pytest.mark.unit, pytest.mark.anyio]

KEY = RSAKey.generate_key(2048, parameters={"kid": "test-key"})
CLIENT_ID = "client-id.apps.googleusercontent.com"
CLAIMS = {
    "iss": "https://accounts.google.com",
    "aud": CLIENT_ID,
    "exp": 4102444800,  # 2100-01-01
    "sub": "1234",
    "email": "tester@example.com",
    "email_verified": True,
    "name": "테스터",
    "picture": "https://example.com/p.png",
    "nonce": "the-nonce",
}


def google(claims: dict[str, object], *, token_status: int = 200) -> tuple[GoogleOidcClient, list[httpx.Request]]:
    seen: list[httpx.Request] = []
    id_token = jwt.encode({"alg": "RS256", "kid": "test-key"}, claims, KEY)

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(token_status, json={"id_token": id_token, "access_token": "a"})
        return httpx.Response(200, json={"keys": [KEY.as_dict(private=False)]})

    client = GoogleOidcClient(
        client_id=CLIENT_ID,
        client_secret="secret",
        redirect_uri="http://localhost:5173/api/auth/google/callback",
        transport=httpx.MockTransport(handler),
    )
    return client, seen


@pytest.mark.unit
def test_authorization_url_uses_pkce_and_the_account_chooser() -> None:
    client, _ = google(CLAIMS)

    query = parse_qs(urlsplit(client.authorization_url(state="st", nonce="nn", code_verifier="v" * 64)).query)

    assert query["state"] == ["st"] and query["nonce"] == ["nn"]
    assert query["code_challenge_method"] == ["S256"] and query["code_challenge"][0] != "v" * 64
    assert query["prompt"] == ["select_account"]
    assert query["scope"] == ["openid email profile"]


async def test_fetch_profile_verifies_the_id_token() -> None:
    client, seen = google(CLAIMS)

    profile = await client.fetch_profile(code="code", code_verifier="verifier", nonce="the-nonce")

    assert (profile.sub, profile.email, profile.email_verified) == ("1234", "tester@example.com", True)
    assert profile.picture_url == "https://example.com/p.png"
    form = parse_qs(seen[0].content.decode())
    assert form["code_verifier"] == ["verifier"] and form["grant_type"] == ["authorization_code"]


@pytest.mark.parametrize(
    "claims",
    [
        CLAIMS | {"nonce": "other"},
        CLAIMS | {"aud": "someone-else"},
        CLAIMS | {"iss": "https://evil.example"},
        CLAIMS | {"exp": 946684800},  # 2000-01-01
    ],
)
async def test_bad_id_tokens_are_rejected(claims: dict[str, object]) -> None:
    client, _ = google(claims)

    with pytest.raises(IdentityError) as exc:
        await client.fetch_profile(code="code", code_verifier="v", nonce="the-nonce")

    assert exc.value.error_code is IdentityErrorCode.GOOGLE_UNAVAILABLE


async def test_token_exchange_failure_is_google_unavailable() -> None:
    client, _ = google(CLAIMS, token_status=400)

    with pytest.raises(IdentityError):
        await client.fetch_profile(code="code", code_verifier="v", nonce="the-nonce")


async def test_unverified_email_claim_is_passed_on() -> None:
    client, _ = google({k: v for k, v in CLAIMS.items() if k != "email_verified"})

    profile = await client.fetch_profile(code="code", code_verifier="v", nonce="the-nonce")

    assert profile.email_verified is False
    assert json.dumps(profile.name, ensure_ascii=False) == '"테스터"'
