"""Google OpenID Connect: authorization URL, code exchange and ID token check.

The ID token is verified here (signature against Google's keys, iss, aud, exp, nonce) with joserfc, the
JOSE library that comes with Authlib; PKCE uses Authlib's S256 helper. Google's tokens are never stored.
"""

from urllib.parse import urlencode

import httpx
from authlib.oauth2.rfc7636 import create_s256_code_challenge
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet

from app.contexts.identity.domain.errors import IdentityError, IdentityErrorCode
from app.contexts.identity.domain.ports import GoogleAuthorization
from app.contexts.identity.domain.user import GoogleProfile

AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
JWKS_URI = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ["https://accounts.google.com", "accounts.google.com"]
SCOPE = "openid email profile"
TIMEOUT_SECONDS = 10.0


class GoogleOidcClient(GoogleAuthorization):
    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri
        self._transport = transport

    def authorization_url(self, *, state: str, nonce: str, code_verifier: str) -> str:
        query = {
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "response_type": "code",
            "scope": SCOPE,
            "state": state,
            "nonce": nonce,
            "code_challenge": create_s256_code_challenge(code_verifier),
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
        return f"{AUTHORIZATION_ENDPOINT}?{urlencode(query)}"

    async def fetch_profile(self, *, code: str, code_verifier: str, nonce: str) -> GoogleProfile:
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=TIMEOUT_SECONDS) as client:
                token_response = await client.post(
                    TOKEN_ENDPOINT,
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "code_verifier": code_verifier,
                        "client_id": self._client_id,
                        "client_secret": self._client_secret,
                        "redirect_uri": self._redirect_uri,
                    },
                )
                token_response.raise_for_status()
                id_token = token_response.json()["id_token"]
                keys_response = await client.get(JWKS_URI)
                keys_response.raise_for_status()
                key_set = KeySet.import_key_set(keys_response.json())
            claims = self._verified_claims(id_token, key_set, nonce)
        except (httpx.HTTPError, KeyError, ValueError, JoseError) as exc:
            raise IdentityError(IdentityErrorCode.GOOGLE_UNAVAILABLE) from exc
        return GoogleProfile(
            sub=str(claims["sub"]),
            email=str(claims.get("email", "")),
            email_verified=claims.get("email_verified") is True,
            name=str(claims.get("name", "")),
            picture_url=claims.get("picture"),
        )

    def _verified_claims(self, id_token: str, key_set: KeySet, nonce: str) -> dict[str, object]:
        token = jwt.decode(id_token, key_set, algorithms=["RS256"])
        registry = jwt.JWTClaimsRegistry(
            iss={"essential": True, "values": ISSUERS},
            aud={"essential": True, "value": self._client_id},
            exp={"essential": True},
            sub={"essential": True},
            nonce={"essential": True, "value": nonce},
        )
        registry.validate(token.claims)
        return dict(token.claims)
