"""Glue between FastAPI requests and ``SessionChecker``. Contexts call this from their ``dependencies.py``."""

from fastapi import Request, Response

from app.platform.auth.checker import SessionChecker, UserAccessReader
from app.shared.auth import CurrentUser, SessionStore, session_cookie_name
from app.shared.session_cookie import set_session_cookie


async def authenticate_request(
    request: Request,
    response: Response,
    *,
    store: SessionStore,
    users: UserAccessReader,
    secure_cookie: bool,
) -> CurrentUser:
    token = request.cookies.get(session_cookie_name(secure_cookie))
    result = await SessionChecker(store, users).check(token)
    if result.refreshed and token:
        set_session_cookie(response, token, secure=secure_cookie)
    return result.user
