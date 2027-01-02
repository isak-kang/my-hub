"""Login session rules shared by the identity context and the platform session check.

Framework-free on purpose: identity (login, logout) and ``app.platform.auth`` (the per-request
check) both import this module, and neither may import the other (decisions 0009, 0011).
"""

import hashlib
import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

SESSION_IDLE_LIMIT = timedelta(days=30)
"""A session ends this long after its last use."""

SESSION_ABSOLUTE_LIMIT = timedelta(days=90)
"""A session ends this long after it was created, even while in use."""

SESSION_TOUCH_INTERVAL = timedelta(days=1)
"""``last_used_at`` is written at most this often."""

SESSION_COOKIE_MAX_AGE = int(SESSION_IDLE_LIMIT.total_seconds())

DEFAULT_TIME_ZONE = "Asia/Seoul"


def session_cookie_name(secure: bool) -> str:
    """``__Host-`` requires ``Secure``, so local http development drops the prefix."""
    return "__Host-myhub_session" if secure else "myhub_session"


def new_session_token() -> str:
    """A random 32-byte token for the cookie. Only its hash is stored."""
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CurrentUser:
    """Who sent the request. Every context's application layer takes this as an argument."""

    user_id: str
    time_zone: str = DEFAULT_TIME_ZONE


@dataclass(frozen=True)
class SessionRecord:
    id: str
    user_id: str
    token_hash: str
    created_at: datetime
    last_used_at: datetime
    expires_at: datetime

    @classmethod
    def start(cls, session_id: str, user_id: str, token_hash: str, now: datetime) -> "SessionRecord":
        return cls(
            id=session_id,
            user_id=user_id,
            token_hash=token_hash,
            created_at=now,
            last_used_at=now,
            expires_at=now + SESSION_ABSOLUTE_LIMIT,
        )

    def is_valid(self, now: datetime) -> bool:
        return now < self.expires_at and now < self.last_used_at + SESSION_IDLE_LIMIT

    def needs_touch(self, now: datetime) -> bool:
        return now - self.last_used_at >= SESSION_TOUCH_INTERVAL

    def touched(self, now: datetime) -> "SessionRecord":
        return replace(self, last_used_at=now)


class SessionStore(ABC):
    """Where sessions live. PostgreSQL now (``SqlSessionStore``); Redis later without changing callers."""

    @abstractmethod
    async def create(self, record: SessionRecord) -> None: ...

    @abstractmethod
    async def find_by_token_hash(self, token_hash: str) -> SessionRecord | None: ...

    @abstractmethod
    async def touch(self, session_id: str, last_used_at: datetime) -> None: ...

    @abstractmethod
    async def delete(self, session_id: str) -> None: ...

    @abstractmethod
    async def delete_for_user(self, user_id: str) -> None: ...

    @abstractmethod
    async def delete_expired(self, now: datetime) -> None: ...
