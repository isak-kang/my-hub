"""Writing and clearing the login session cookie (backend spec 3, "세션")."""

from starlette.responses import Response

from app.shared.auth import SESSION_COOKIE_MAX_AGE, session_cookie_name


def set_session_cookie(response: Response, token: str, *, secure: bool) -> None:
    response.set_cookie(
        session_cookie_name(secure),
        token,
        max_age=SESSION_COOKIE_MAX_AGE,
        path="/",
        secure=secure,
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, *, secure: bool) -> None:
    response.delete_cookie(session_cookie_name(secure), path="/", secure=secure, httponly=True, samesite="lax")
