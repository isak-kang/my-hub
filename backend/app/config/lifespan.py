import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime

from fastapi import FastAPI

from app.config.settings import get_settings
from app.contexts.ledger.dependencies import build_subscription_recorder
from app.platform.auth.sql_session_store import SqlSessionStore
from app.platform.persistence.database import create_database_engine
from app.platform.scheduler.periodic import run_periodically
from app.shared.logging.logger import get_logger

logger = get_logger(__name__)

RECORD_SUBSCRIPTIONS_EVERY = 600.0
"""Seconds. A subscription is recorded at most this long after its due date starts (decision 0012)."""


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
    app.state.subscription_task = None
    if settings.database.database_url:
        engine = create_database_engine(settings.database.database_url, echo=settings.database.database_echo)
        app.state.db_engine = engine
        # Also checks the connection: a wrong DATABASE_URL fails startup instead of the first request.
        await SqlSessionStore(engine).delete_expired(datetime.now(UTC))
        logger.info("Database connected")
        recorder = build_subscription_recorder(engine)
        app.state.subscription_task = asyncio.create_task(
            run_periodically("record-subscriptions", recorder.run, RECORD_SUBSCRIPTIONS_EVERY)
        )
    else:
        logger.warning("DATABASE_URL is empty: routes that need the database will fail")
    app.state.ready = True


async def _shutdown(app: FastAPI) -> None:
    app.state.ready = False
    task = getattr(app.state, "subscription_task", None)
    if task is not None:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        app.state.subscription_task = None
    engine = getattr(app.state, "db_engine", None)
    if engine is not None:
        await engine.dispose()
        app.state.db_engine = None
