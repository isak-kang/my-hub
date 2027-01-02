"""CSRF defence (backend spec 3, "CSRF"): state-changing requests must come from the app's own origin.

Session cookies are ``SameSite=Lax``, so other sites' POSTs carry no cookie. On top of that, every
POST/PUT/PATCH/DELETE under ``/api`` that carries cookies must send an ``Origin`` equal to
``APP_BASE_URL``. A request without cookies cannot act as anyone, so there is nothing to forge.
"""

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.shared.exceptions.error_code import ErrorCode
from app.shared.response.api_response import ApiResponse

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
FORBIDDEN_MESSAGE = "요청을 처리할 수 없어요. 앱을 새로고침해 주세요."


def normalize_origin(origin: str) -> str:
    return origin.strip().rstrip("/").lower()


class OriginCheckMiddleware:
    def __init__(self, app: ASGIApp, allowed_origin: str) -> None:
        self.app = app
        self.allowed_origin = normalize_origin(allowed_origin)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope["method"] in UNSAFE_METHODS
            and scope["path"].startswith("/api")
            and _header(scope, b"cookie") is not None
        ):
            origin = _header(scope, b"origin")
            if origin is None or normalize_origin(origin) != self.allowed_origin:
                body = ApiResponse.fail(status=403, code=ErrorCode.FORBIDDEN.value, message=FORBIDDEN_MESSAGE)
                await JSONResponse(status_code=403, content=body.to_dict())(scope, receive, send)
                return
        await self.app(scope, receive, send)


def _header(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None
