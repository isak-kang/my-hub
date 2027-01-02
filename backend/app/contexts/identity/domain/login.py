"""One Google login in progress, and where the user may be sent afterwards."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

LOGIN_STATE_TTL = timedelta(minutes=10)

# Paths of the web app. `next` must be one of these or below them (open-redirect defence).
APP_PATH_PREFIXES = ("/schedule", "/todos", "/ledger", "/me")


def random_token() -> str:
    return secrets.token_urlsafe(32)


def hash_browser_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class LoginState:
    state: str
    code_verifier: str
    nonce: str
    next_path: str
    browser_hash: str
    expires_at: datetime

    @classmethod
    def begin(cls, next_path: str | None, browser_token: str, now: datetime) -> "LoginState":
        return cls(
            state=random_token(),
            # PKCE verifier: 43-128 characters (RFC 7636). 48 random bytes -> 64 characters.
            code_verifier=secrets.token_urlsafe(48),
            nonce=random_token(),
            next_path=safe_next_path(next_path),
            browser_hash=hash_browser_token(browser_token),
            expires_at=now + LOGIN_STATE_TTL,
        )

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at

    def belongs_to(self, browser_token: str | None) -> bool:
        """The callback must come from the browser that started the login (login CSRF defence)."""
        if not browser_token:
            return False
        return hmac.compare_digest(self.browser_hash, hash_browser_token(browser_token))


def safe_next_path(raw: str | None) -> str:
    """Keep only app paths (and their query). Anything that could leave the app becomes ``/``."""
    if not raw:
        return "/"
    if any(char == "\\" or char == ":" or ord(char) < 0x20 or ord(char) == 0x7F for char in raw):
        return "/"
    if not raw.startswith("/") or raw.startswith("//"):
        return "/"
    path = raw.split("?", 1)[0].split("#", 1)[0]
    if path == "/" or any(path == prefix or path.startswith(prefix + "/") for prefix in APP_PATH_PREFIXES):
        return raw.split("#", 1)[0]
    return "/"
