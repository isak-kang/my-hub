"""Google login, session and "who am I" endpoints (API-01 to API-05)."""

from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse

from app.contexts.identity.application.service import IdentityService, LoginFailure
from app.contexts.identity.dependencies import app_base_url, get_current_user, get_identity_service, secure_cookies
from app.contexts.identity.presentation.schemas import LoginErrorResponse, MeResponse
from app.shared.auth import CurrentUser, session_cookie_name
from app.shared.response.api_response import ApiResponse
from app.shared.session_cookie import clear_session_cookie, set_session_cookie

router = APIRouter(prefix="/auth", tags=["identity"])

IdentityServiceDep = Annotated[IdentityService, Depends(get_identity_service)]
CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]

LOGIN_COOKIE = "myhub_login"
LOGIN_COOKIE_PATH = "/api/auth/google"
LOGIN_COOKIE_MAX_AGE = 10 * 60


@router.get("/google/login", status_code=302, response_class=RedirectResponse)
async def start_google_login(
    service: IdentityServiceDep,
    next: Annotated[str | None, Query(description="App path to open after login, e.g. /todos")] = None,
) -> RedirectResponse:
    """API-01. Redirects to Google; not an envelope. Open with window.location, not fetch."""
    start = await service.start_login(next)
    response = RedirectResponse(start.redirect_url, status_code=302)
    response.set_cookie(
        LOGIN_COOKIE,
        start.browser_token,
        max_age=LOGIN_COOKIE_MAX_AGE,
        path=LOGIN_COOKIE_PATH,
        secure=secure_cookies(),
        httponly=True,
        samesite="lax",
    )
    return response


@router.get("/google/callback", status_code=302, response_class=RedirectResponse)
async def google_callback(
    request: Request,
    service: IdentityServiceDep,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    """API-02. Google sends the browser here. Success -> next path with the session cookie; failure -> /login."""
    secure = secure_cookies()
    try:
        success = await service.finish_login(
            code=code, state=state, error=error, browser_token=request.cookies.get(LOGIN_COOKIE)
        )
    except LoginFailure as failure:
        query = urlencode({"error": failure.error_code.code, "next": failure.next_path})
        response = RedirectResponse(f"{app_base_url()}/login?{query}", status_code=302)
    else:
        response = RedirectResponse(f"{app_base_url()}{success.next_path}", status_code=302)
        set_session_cookie(response, success.session_token, secure=secure)
    response.delete_cookie(LOGIN_COOKIE, path=LOGIN_COOKIE_PATH, secure=secure, httponly=True, samesite="lax")
    return response


@router.get("/me", response_model=ApiResponse[MeResponse])
async def me(current: CurrentUserDep, service: IdentityServiceDep) -> ApiResponse[MeResponse]:
    """API-03. 401 UNAUTHORIZED when not logged in."""
    return ApiResponse.success(MeResponse.from_dto(await service.me(current)))


@router.post("/logout", response_model=ApiResponse[None])
async def logout(request: Request, response: Response, service: IdentityServiceDep) -> ApiResponse[None]:
    """API-04. Always 200 and always clears the cookie, even if the session had already ended."""
    secure = secure_cookies()
    await service.logout(request.cookies.get(session_cookie_name(secure)))
    clear_session_cookie(response, secure=secure)
    return ApiResponse.no_content()


@router.get("/login-errors/{code}", response_model=ApiResponse[LoginErrorResponse])
async def login_error(code: str) -> ApiResponse[LoginErrorResponse]:
    """API-05. The message for a login error code; unknown codes get IDENTITY_002's message."""
    return ApiResponse.success(LoginErrorResponse.from_dto(IdentityService.login_error(code)))
