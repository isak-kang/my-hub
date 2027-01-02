"""PostgreSQL repositories (SQLAlchemy Core, async)."""

from collections.abc import Mapping
from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from app.contexts.identity.domain.login import LoginState
from app.contexts.identity.domain.repository import LoginStateRepository, UserRepository
from app.contexts.identity.domain.user import User, UserStatus
from app.contexts.identity.infrastructure.tables import oauth_states, users


def _user(row: Mapping[str, Any]) -> User:
    return User(
        id=row["id"],
        google_sub=row["google_sub"],
        email=row["email"],
        name=row["name"],
        picture_url=row["picture_url"],
        time_zone=row["time_zone"],
        status=UserStatus(row["status"]),
        created_at=row["created_at"],
        last_login_at=row["last_login_at"],
    )


def _user_values(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "google_sub": user.google_sub,
        "email": user.email,
        "name": user.name,
        "picture_url": user.picture_url,
        "time_zone": user.time_zone,
        "status": user.status.value,
        "created_at": user.created_at,
        "last_login_at": user.last_login_at,
    }


class SqlUserRepository(UserRepository):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def _one(self, condition: sa.ColumnElement[bool]) -> User | None:
        async with self._engine.connect() as conn:
            row = (await conn.execute(sa.select(users).where(condition))).mappings().first()
        return _user(row) if row else None

    async def get(self, user_id: str) -> User | None:
        return await self._one(users.c.id == user_id)

    async def get_by_google_sub(self, google_sub: str) -> User | None:
        return await self._one(users.c.google_sub == google_sub)

    async def add(self, user: User) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(users.insert().values(**_user_values(user)))

    async def update(self, user: User) -> None:
        # status is never written here: blocking is an operator's change in the DB (backend spec 3).
        async with self._engine.begin() as conn:
            await conn.execute(
                users.update()
                .where(users.c.id == user.id)
                .values(
                    email=user.email,
                    name=user.name,
                    picture_url=user.picture_url,
                    last_login_at=user.last_login_at,
                )
            )


class SqlLoginStateRepository(LoginStateRepository):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def add(self, login_state: LoginState) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(
                oauth_states.insert().values(
                    state=login_state.state,
                    code_verifier=login_state.code_verifier,
                    nonce=login_state.nonce,
                    next_path=login_state.next_path,
                    browser_hash=login_state.browser_hash,
                    expires_at=login_state.expires_at,
                )
            )

    async def take(self, state: str) -> LoginState | None:
        async with self._engine.begin() as conn:
            row = (
                (await conn.execute(oauth_states.delete().where(oauth_states.c.state == state).returning(oauth_states)))
                .mappings()
                .first()
            )
        if row is None:
            return None
        return LoginState(
            state=row["state"],
            code_verifier=row["code_verifier"],
            nonce=row["nonce"],
            next_path=row["next_path"],
            browser_hash=row["browser_hash"],
            expires_at=row["expires_at"],
        )

    async def delete_expired(self, now: datetime) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(oauth_states.delete().where(oauth_states.c.expires_at <= now))
