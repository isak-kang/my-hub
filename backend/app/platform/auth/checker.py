"""The per-request login check (decision 0009): session cookie -> ``CurrentUser``."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from app.platform.auth.tables import users_access
from app.shared.auth import CurrentUser, SessionStore, hash_session_token
from app.shared.exceptions.base import AppException
from app.shared.exceptions.error_code import ErrorCode

UNAUTHORIZED_MESSAGE = "로그인이 필요해요."
BLOCKED = "blocked"


def unauthorized() -> AppException:
    return AppException(ErrorCode.UNAUTHORIZED, UNAUTHORIZED_MESSAGE, status_code=401)


@dataclass(frozen=True)
class UserAccess:
    user_id: str
    status: str
    time_zone: str


class UserAccessReader(ABC):
    """Reads whether a user may use the app. Read-only on the identity-owned ``users`` table."""

    @abstractmethod
    async def get(self, user_id: str) -> UserAccess | None: ...


class SqlUserAccessReader(UserAccessReader):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def get(self, user_id: str) -> UserAccess | None:
        async with self._engine.connect() as conn:
            row = (await conn.execute(sa.select(users_access).where(users_access.c.id == user_id))).mappings().first()
        if row is None:
            return None
        return UserAccess(user_id=row["id"], status=row["status"], time_zone=row["time_zone"])


@dataclass(frozen=True)
class SessionCheck:
    user: CurrentUser
    refreshed: bool
    """True when ``last_used_at`` was just written: re-issue the cookie so its Max-Age restarts."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


class SessionChecker:
    def __init__(
        self,
        store: SessionStore,
        users: UserAccessReader,
        now: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._store = store
        self._users = users
        self._now = now

    async def check(self, token: str | None) -> SessionCheck:
        if not token:
            raise unauthorized()
        record = await self._store.find_by_token_hash(hash_session_token(token))
        now = self._now()
        if record is None:
            raise unauthorized()
        if not record.is_valid(now):
            await self._store.delete(record.id)
            raise unauthorized()
        access = await self._users.get(record.user_id)
        if access is None or access.status == BLOCKED:
            await self._store.delete_for_user(record.user_id)
            raise unauthorized()
        refreshed = record.needs_touch(now)
        if refreshed:
            await self._store.touch(record.id, now)
        return SessionCheck(user=CurrentUser(user_id=access.user_id, time_zone=access.time_zone), refreshed=refreshed)
