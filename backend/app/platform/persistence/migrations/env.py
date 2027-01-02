"""Alembic entry point. Run from backend/: ``uv run alembic upgrade head``.

Migrations are written by hand with literal DDL and never import contexts (platform-no-contexts),
so there is no ``target_metadata`` and no autogenerate.
"""

import asyncio

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.config.settings import get_settings


def _url() -> str:
    url = get_settings().database.database_url
    if not url:
        raise RuntimeError("DATABASE_URL is empty. Set it in backend/.env before running migrations.")
    return url


def run_migrations_offline() -> None:
    context.configure(url=_url(), literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def _run_sync(connection) -> None:  # type: ignore[no-untyped-def]
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(_url())
    async with engine.connect() as connection:
        await connection.run_sync(_run_sync)
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
