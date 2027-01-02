"""The platform login check (decision 0009) and the shared session rules."""

from datetime import timedelta

import pytest

from app.platform.auth.checker import SessionChecker
from app.shared.auth import SessionRecord, hash_session_token, session_cookie_name
from app.shared.exceptions.base import AppException
from tests.fakes import FakeSessionStore, FakeUserAccessReader, FixedClock

pytestmark = [pytest.mark.unit, pytest.mark.anyio]

TOKEN = "session-token"


def setup() -> tuple[SessionChecker, FakeSessionStore, FakeUserAccessReader, FixedClock]:
    store = FakeSessionStore()
    users = FakeUserAccessReader()
    clock = FixedClock()
    users.put("u1")
    store.records["s1"] = SessionRecord.start("s1", "u1", hash_session_token(TOKEN), clock.now())
    return SessionChecker(store, users, now=clock.now), store, users, clock


async def test_valid_session_gives_the_current_user_without_writing() -> None:
    checker, store, _, clock = setup()
    clock.current += timedelta(hours=23)

    result = await checker.check(TOKEN)

    assert result.user.user_id == "u1" and result.user.time_zone == "Asia/Seoul"
    assert not result.refreshed
    assert store.records["s1"].last_used_at != clock.now()


async def test_last_used_is_written_at_most_once_a_day() -> None:
    checker, store, _, clock = setup()
    clock.current += timedelta(days=1)

    result = await checker.check(TOKEN)

    assert result.refreshed
    assert store.records["s1"].last_used_at == clock.now()


@pytest.mark.parametrize("token", [None, "", "wrong"])
async def test_missing_or_unknown_token_is_401(token: str | None) -> None:
    checker, *_ = setup()

    with pytest.raises(AppException) as exc:
        await checker.check(token)

    assert exc.value.status_code == 401 and exc.value.code == "UNAUTHORIZED"


async def test_session_ends_after_30_idle_days() -> None:
    checker, store, _, clock = setup()
    clock.current += timedelta(days=30)

    with pytest.raises(AppException):
        await checker.check(TOKEN)
    assert store.records == {}


async def test_session_ends_after_90_days_even_in_use() -> None:
    checker, store, _, clock = setup()
    for _ in range(3):
        clock.current += timedelta(days=29)
        await checker.check(TOKEN)
    clock.current += timedelta(days=3)  # 90 days after creation, used 3 days ago

    with pytest.raises(AppException):
        await checker.check(TOKEN)


async def test_blocked_user_is_cut_off_and_their_sessions_deleted() -> None:
    checker, store, users, clock = setup()
    store.records["s2"] = SessionRecord.start("s2", "u1", hash_session_token("other"), clock.now())
    users.put("u1", status="blocked")

    with pytest.raises(AppException) as exc:
        await checker.check(TOKEN)

    assert exc.value.status_code == 401
    assert store.records == {}


@pytest.mark.unit
def test_cookie_name_uses_host_prefix_only_when_secure() -> None:
    assert session_cookie_name(True) == "__Host-myhub_session"
    assert session_cookie_name(False) == "myhub_session"
