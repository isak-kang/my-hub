from dataclasses import replace
from datetime import timedelta

import pytest

from app.contexts.identity.application.service import IdentityService, LoginFailure
from app.contexts.identity.domain.errors import IdentityErrorCode
from app.contexts.identity.domain.user import UserStatus
from app.shared.auth import CurrentUser, hash_session_token
from tests.fakes import (
    GOOGLE_PROFILE,
    FakeGoogle,
    FakeSessionStore,
    FixedClock,
    InMemoryLoginStateRepository,
    InMemoryUserRepository,
)

pytestmark = [pytest.mark.unit, pytest.mark.anyio]


class Setup:
    def __init__(self, google: FakeGoogle | None = None) -> None:
        self.users = InMemoryUserRepository()
        self.states = InMemoryLoginStateRepository()
        self.sessions = FakeSessionStore()
        self.google = google or FakeGoogle()
        self.clock = FixedClock()
        self.service = IdentityService(self.users, self.states, self.sessions, self.google, self.clock)

    async def start(self, next_path: str | None = "/todos") -> tuple[str, str]:
        start = await self.service.start_login(next_path)
        state = next(iter(self.states.states))
        return state, start.browser_token


async def test_first_login_signs_up_an_active_user_and_creates_a_session() -> None:
    s = Setup()
    state, browser = await s.start("/todos")

    success = await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    assert success.next_path == "/todos"
    [user] = s.users.users.values()
    assert user.status is UserStatus.ACTIVE
    [record] = s.sessions.records.values()
    assert record.user_id == user.id
    assert record.token_hash == hash_session_token(success.session_token)
    assert s.states.states == {}  # a state works once


async def test_second_login_updates_the_same_user() -> None:
    s = Setup()
    state, browser = await s.start()
    await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)
    s.google.profile = replace(GOOGLE_PROFILE, name="바뀐 이름")
    state, browser = await s.start()

    await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    [user] = s.users.users.values()
    assert user.name == "바뀐 이름"
    assert len(s.sessions.records) == 2


async def test_blocked_user_gets_no_session() -> None:
    s = Setup()
    state, browser = await s.start()
    await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)
    [user] = s.users.users.values()
    user.status = UserStatus.BLOCKED
    s.sessions.records.clear()
    state, browser = await s.start()

    with pytest.raises(LoginFailure) as failure:
        await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    assert failure.value.error_code is IdentityErrorCode.USER_BLOCKED
    assert s.sessions.records == {}


async def test_unverified_email_creates_no_user() -> None:
    s = Setup(FakeGoogle(replace(GOOGLE_PROFILE, email_verified=False)))
    state, browser = await s.start()

    with pytest.raises(LoginFailure) as failure:
        await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    assert failure.value.error_code is IdentityErrorCode.EMAIL_NOT_VERIFIED
    assert s.users.users == {} and s.sessions.records == {}


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"state": "unknown"}, IdentityErrorCode.LOGIN_EXPIRED),
        ({"browser_token": None}, IdentityErrorCode.LOGIN_EXPIRED),
        ({"browser_token": "someone-else"}, IdentityErrorCode.LOGIN_EXPIRED),
        ({"error": "access_denied"}, IdentityErrorCode.LOGIN_FAILED),
        ({"code": None}, IdentityErrorCode.LOGIN_FAILED),
    ],
)
async def test_callback_failures(kwargs: dict[str, str | None], expected: IdentityErrorCode) -> None:
    s = Setup()
    state, browser = await s.start("/todos")
    call: dict[str, str | None] = {"code": "c", "state": state, "error": None, "browser_token": browser} | kwargs

    with pytest.raises(LoginFailure) as failure:
        await s.service.finish_login(**call)  # type: ignore[arg-type]

    assert failure.value.error_code is expected
    assert s.sessions.records == {}
    if kwargs.get("state") != "unknown":
        assert failure.value.next_path == "/todos"
        assert s.states.states == {}  # cancelled or rejected logins still use up the state


async def test_expired_state_is_rejected() -> None:
    s = Setup()
    state, browser = await s.start()
    s.clock.current += timedelta(minutes=11)

    with pytest.raises(LoginFailure) as failure:
        await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    assert failure.value.error_code is IdentityErrorCode.LOGIN_EXPIRED


async def test_google_failure_is_reported() -> None:
    s = Setup(FakeGoogle(unavailable=True))
    state, browser = await s.start()

    with pytest.raises(LoginFailure) as failure:
        await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    assert failure.value.error_code is IdentityErrorCode.GOOGLE_UNAVAILABLE


async def test_start_login_cleans_expired_states_and_sanitises_next() -> None:
    s = Setup()
    await s.start("/todos")
    s.clock.current += timedelta(minutes=11)

    await s.service.start_login("//evil.com")

    [login] = s.states.states.values()
    assert login.next_path == "/"


async def test_logout_deletes_only_that_session_and_ignores_unknown_tokens() -> None:
    s = Setup()
    state, browser = await s.start()
    success = await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)

    await s.service.logout(None)
    await s.service.logout("not-a-session")
    assert len(s.sessions.records) == 1

    await s.service.logout(success.session_token)
    assert s.sessions.records == {}


async def test_me_returns_the_user_or_401() -> None:
    s = Setup()
    state, browser = await s.start()
    await s.service.finish_login(code="c", state=state, error=None, browser_token=browser)
    [user] = s.users.users.values()

    me = await s.service.me(CurrentUser(user.id))
    assert (me.email, me.time_zone) == ("tester@example.com", "Asia/Seoul")

    with pytest.raises(Exception) as missing:
        await s.service.me(CurrentUser("gone"))
    assert getattr(missing.value, "status_code", None) == 401
