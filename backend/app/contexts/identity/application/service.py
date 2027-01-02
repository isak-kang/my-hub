"""Login, logout and "who am I" (backend spec 3). Depends on ports only; dependencies.py injects them."""

from uuid import uuid4

from app.contexts.identity.application.dto import LoginErrorDTO, LoginStart, LoginSuccess, UserDTO
from app.contexts.identity.domain.errors import IdentityError, IdentityErrorCode
from app.contexts.identity.domain.login import LoginState, random_token
from app.contexts.identity.domain.ports import Clock, GoogleAuthorization
from app.contexts.identity.domain.repository import LoginStateRepository, UserRepository
from app.contexts.identity.domain.user import User
from app.shared.auth import CurrentUser, SessionRecord, SessionStore, hash_session_token, new_session_token
from app.shared.exceptions.base import AppException
from app.shared.exceptions.error_code import ErrorCode


class LoginFailure(Exception):
    """The callback failed. The router sends the browser to ``/login?error=<code>&next=<next_path>``."""

    def __init__(self, error_code: IdentityErrorCode, next_path: str = "/") -> None:
        super().__init__(error_code.code)
        self.error_code = error_code
        self.next_path = next_path


class IdentityService:
    def __init__(
        self,
        users: UserRepository,
        login_states: LoginStateRepository,
        sessions: SessionStore,
        google: GoogleAuthorization,
        clock: Clock,
    ) -> None:
        self._users = users
        self._login_states = login_states
        self._sessions = sessions
        self._google = google
        self._clock = clock

    async def start_login(self, next_path: str | None) -> LoginStart:
        now = self._clock.now()
        await self._login_states.delete_expired(now)
        browser_token = random_token()
        login = LoginState.begin(next_path, browser_token, now)
        await self._login_states.add(login)
        url = self._google.authorization_url(state=login.state, nonce=login.nonce, code_verifier=login.code_verifier)
        return LoginStart(redirect_url=url, browser_token=browser_token)

    async def finish_login(
        self,
        *,
        code: str | None,
        state: str | None,
        error: str | None,
        browser_token: str | None,
    ) -> LoginSuccess:
        now = self._clock.now()
        await self._login_states.delete_expired(now)
        login = await self._login_states.take(state) if state else None
        next_path = login.next_path if login else "/"

        if error:
            raise LoginFailure(IdentityErrorCode.LOGIN_FAILED, next_path)
        if login is None or login.is_expired(now) or not login.belongs_to(browser_token):
            raise LoginFailure(IdentityErrorCode.LOGIN_EXPIRED, next_path)
        if not code:
            raise LoginFailure(IdentityErrorCode.LOGIN_FAILED, next_path)

        try:
            profile = await self._google.fetch_profile(code=code, code_verifier=login.code_verifier, nonce=login.nonce)
        except IdentityError as exc:
            raise LoginFailure(exc.error_code, next_path) from exc
        if not profile.email_verified:
            raise LoginFailure(IdentityErrorCode.EMAIL_NOT_VERIFIED, next_path)

        user = await self._users.get_by_google_sub(profile.sub)
        if user is not None and user.is_blocked:
            raise LoginFailure(IdentityErrorCode.USER_BLOCKED, next_path)
        if user is None:
            user = User.sign_up(profile, now)
            await self._users.add(user)
        else:
            user.record_login(profile, now)
            await self._users.update(user)

        await self._sessions.delete_expired(now)
        token = new_session_token()
        await self._sessions.create(SessionRecord.start(str(uuid4()), user.id, hash_session_token(token), now))
        return LoginSuccess(session_token=token, next_path=next_path)

    async def me(self, current: CurrentUser) -> UserDTO:
        user = await self._users.get(current.user_id)
        if user is None:
            raise AppException(ErrorCode.UNAUTHORIZED, "로그인이 필요해요.", status_code=401)
        return UserDTO.from_domain(user)

    async def logout(self, session_token: str | None) -> None:
        if not session_token:
            return
        record = await self._sessions.find_by_token_hash(hash_session_token(session_token))
        if record is not None:
            await self._sessions.delete(record.id)

    @staticmethod
    def login_error(code: str) -> LoginErrorDTO:
        error_code = IdentityErrorCode.from_code(code)
        return LoginErrorDTO(code=error_code.code, message=error_code.message)
