"""Dependency wiring: the only module in this context that picks port implementations."""

from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config.settings import get_settings
from app.contexts.ledger.application.recording import SubscriptionRecorder
from app.contexts.ledger.application.service import LedgerService
from app.contexts.ledger.domain.ports import Clock
from app.contexts.ledger.domain.repository import CategoryRepository, SubscriptionRepository, TransactionRepository
from app.contexts.ledger.infrastructure.clock import SystemClock
from app.contexts.ledger.infrastructure.sql_repository import (
    SqlCategoryRepository,
    SqlSubscriptionRepository,
    SqlTransactionRepository,
)
from app.contexts.ledger.infrastructure.user_time_zones import PlatformUserTimeZones
from app.platform.auth.checker import SqlUserAccessReader, UserAccessReader
from app.platform.auth.dependency import authenticate_request
from app.platform.auth.sql_session_store import SqlSessionStore
from app.shared.auth import CurrentUser, SessionStore
from app.shared.exceptions.base import AppException
from app.shared.exceptions.error_code import ErrorCode


def get_db_engine(request: Request) -> AsyncEngine:
    engine: AsyncEngine | None = getattr(request.app.state, "db_engine", None)
    if engine is None:
        raise AppException(
            ErrorCode.COMMON_INTERNAL_SERVER_ERROR,
            "잠시 문제가 생겼어요. 잠시 뒤 다시 시도해 주세요.",
            status_code=503,
        )
    return engine


EngineDep = Annotated[AsyncEngine, Depends(get_db_engine)]


def get_category_repository(engine: EngineDep) -> CategoryRepository:
    return SqlCategoryRepository(engine)


def get_transaction_repository(engine: EngineDep) -> TransactionRepository:
    return SqlTransactionRepository(engine)


def get_subscription_repository(engine: EngineDep) -> SubscriptionRepository:
    return SqlSubscriptionRepository(engine)


def get_clock() -> Clock:
    return SystemClock()


def get_ledger_service(
    categories: Annotated[CategoryRepository, Depends(get_category_repository)],
    transactions: Annotated[TransactionRepository, Depends(get_transaction_repository)],
    subscriptions: Annotated[SubscriptionRepository, Depends(get_subscription_repository)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> LedgerService:
    return LedgerService(categories, transactions, subscriptions, clock)


def build_subscription_recorder(engine: AsyncEngine) -> SubscriptionRecorder:
    """For the periodic job started in ``app/config/lifespan.py``."""
    time_zones = PlatformUserTimeZones(SqlUserAccessReader(engine))
    return SubscriptionRecorder(SqlSubscriptionRepository(engine), time_zones, SystemClock())


def get_session_store(engine: EngineDep) -> SessionStore:
    return SqlSessionStore(engine)


def get_user_access_reader(engine: EngineDep) -> UserAccessReader:
    return SqlUserAccessReader(engine)


async def get_current_user(
    request: Request,
    response: Response,
    store: Annotated[SessionStore, Depends(get_session_store)],
    users: Annotated[UserAccessReader, Depends(get_user_access_reader)],
) -> CurrentUser:
    secure = get_settings().session.session_cookie_secure
    return await authenticate_request(request, response, store=store, users=users, secure_cookie=secure)
