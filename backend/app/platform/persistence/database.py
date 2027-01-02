"""The one async SQLAlchemy engine the app shares (decisions 0007, 0010)."""

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def create_database_engine(url: str, *, echo: bool = False) -> AsyncEngine:
    # pool_pre_ping: drop connections PostgreSQL closed while idle instead of failing a request.
    return create_async_engine(url, echo=echo, pool_pre_ping=True)
