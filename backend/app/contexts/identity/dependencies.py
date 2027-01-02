"""Dependency wiring: the only module in this context that picks port implementations."""

from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config.settings import get_settings
from app.contexts.identity.application.service import IdentityService
from app.contexts.identity.domain.ports import Clock, GoogleAuthorization
from app.contexts.identity.domain.repository import LoginStateRepository, UserRepository
from app.contexts.identity.infrastructure.clock import SystemClock
from app.contexts.identity.infrastructure.google_client import GoogleOidcClient
from app.contexts.identity.infrastructure.sql_repository import SqlLoginStateRepository, SqlUserRepository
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


def get_user_repository(engine: EngineDep) -> UserRepository:
    return SqlUserRepository(engine)


def get_login_state_repository(engine: EngineDep) -> LoginStateRepository:
    return SqlLoginStateRepository(engine)


def get_session_store(engine: EngineDep) -> SessionStore:
    return SqlSessionStore(engine)


def get_user_access_reader(engine: EngineDep) -> UserAccessReader:
    return SqlUserAccessReader(engine)


def get_google() -> GoogleAuthorization:
    google = get_settings().google
    return GoogleOidcClient(
        client_id=google.google_client_id,
        client_secret=google.google_client_secret,
        redirect_uri=google.google_redirect_uri,
    )


def get_clock() -> Clock:
    return SystemClock()


def get_identity_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    login_states: Annotated[LoginStateRepository, Depends(get_login_state_repository)],
    sessions: Annotated[SessionStore, Depends(get_session_store)],
    google: Annotated[GoogleAuthorization, Depends(get_google)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> IdentityService:
    return IdentityService(users, login_states, sessions, google, clock)


def secure_cookies() -> bool:
    return get_settings().session.session_cookie_secure


def app_base_url() -> str:
    return get_settings().app.app_base_url.rstrip("/")


async def get_current_user(
    request: Request,
    response: Response,
    store: Annotated[SessionStore, Depends(get_session_store)],
    users: Annotated[UserAccessReader, Depends(get_user_access_reader)],
) -> CurrentUser:
    return await authenticate_request(request, response, store=store, users=users, secure_cookie=secure_cookies())
