from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI

from app.config.settings import get_settings
from app.platform.auth.sql_session_store import SqlSessionStore
from app.platform.persistence.database import create_database_engine
from app.shared.logging.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Application startup")
    await _startup(app)

    try:
        yield
    finally:
        await _shutdown(app)
        logger.info("Application shutdown")


async def _startup(app: FastAPI) -> None:
    settings = get_settings()
    app.state.db_engine = None
    if settings.database.database_url:
        engine = create_database_engine(settings.database.database_url, echo=settings.database.database_echo)
        app.state.db_engine = engine
        # Also checks the connection: a wrong DATABASE_URL fails startup instead of the first request.
        await SqlSessionStore(engine).delete_expired(datetime.now(UTC))
        logger.info("Database connected")
    else:
        logger.warning("DATABASE_URL is empty: routes that need the database will fail")
    app.state.ready = True


async def _shutdown(app: FastAPI) -> None:
    app.state.ready = False
    engine = getattr(app.state, "db_engine", None)
    if engine is not None:
        await engine.dispose()
        app.state.db_engine = None
