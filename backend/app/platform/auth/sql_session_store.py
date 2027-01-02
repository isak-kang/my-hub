"""``SessionStore`` on PostgreSQL (decision 0011)."""

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from app.platform.auth.tables import sessions
from app.shared.auth import SESSION_IDLE_LIMIT, SessionRecord, SessionStore


class SqlSessionStore(SessionStore):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def create(self, record: SessionRecord) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(
                sessions.insert().values(
                    id=record.id,
                    user_id=record.user_id,
                    token_hash=record.token_hash,
                    created_at=record.created_at,
                    last_used_at=record.last_used_at,
                    expires_at=record.expires_at,
                )
            )

    async def find_by_token_hash(self, token_hash: str) -> SessionRecord | None:
        async with self._engine.connect() as conn:
            row = (
                (await conn.execute(sa.select(sessions).where(sessions.c.token_hash == token_hash))).mappings().first()
            )
        if row is None:
            return None
        return SessionRecord(
            id=row["id"],
            user_id=row["user_id"],
            token_hash=row["token_hash"],
            created_at=row["created_at"],
            last_used_at=row["last_used_at"],
            expires_at=row["expires_at"],
        )

    async def touch(self, session_id: str, last_used_at: datetime) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(sessions.update().where(sessions.c.id == session_id).values(last_used_at=last_used_at))

    async def delete(self, session_id: str) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(sessions.delete().where(sessions.c.id == session_id))

    async def delete_for_user(self, user_id: str) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(sessions.delete().where(sessions.c.user_id == user_id))

    async def delete_expired(self, now: datetime) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(
                sessions.delete().where(
                    sa.or_(sessions.c.expires_at <= now, sessions.c.last_used_at <= now - SESSION_IDLE_LIMIT)
                )
            )
