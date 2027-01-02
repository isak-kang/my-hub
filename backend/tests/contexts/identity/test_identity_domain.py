from datetime import UTC, datetime, timedelta

import pytest

from app.contexts.identity.domain.errors import IdentityErrorCode
from app.contexts.identity.domain.login import LoginState, safe_next_path
from app.contexts.identity.domain.user import GoogleProfile, User, UserStatus

NOW = datetime(2027, 1, 2, 1, 30, tzinfo=UTC)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, "/"),
        ("", "/"),
        ("/", "/"),
        ("/todos", "/todos"),
        ("/ledger?month=2027-01", "/ledger?month=2027-01"),
        ("/todos?tab=done", "/todos?tab=done"),
        ("/schedule/new?date=2027-01-02", "/schedule/new?date=2027-01-02"),
        ("/me#top", "/me"),
        ("//evil.com", "/"),
        ("/\\evil.com", "/"),
        ("/\t/evil.com", "/"),
        ("/todos\r\nSet-Cookie: x", "/"),
        ("https://evil.com", "/"),
        ("javascript:alert(1)", "/"),
        ("/todosx", "/"),
        ("/admin", "/"),
        ("todos", "/"),
    ],
)
def test_next_path_keeps_only_app_paths(raw: str | None, expected: str) -> None:
    assert safe_next_path(raw) == expected


@pytest.mark.unit
def test_login_state_expires_after_ten_minutes_and_is_tied_to_the_browser() -> None:
    login = LoginState.begin("/todos", "browser-token", NOW)

    assert login.next_path == "/todos"
    assert 43 <= len(login.code_verifier) <= 128
    assert not login.is_expired(NOW + timedelta(minutes=9, seconds=59))
    assert login.is_expired(NOW + timedelta(minutes=10))
    assert login.belongs_to("browser-token")
    assert not login.belongs_to("other-browser")
    assert not login.belongs_to(None)


@pytest.mark.unit
def test_sign_up_creates_an_active_user_and_login_refreshes_display_fields() -> None:
    profile = GoogleProfile(sub="s", email="a@example.com", email_verified=True, name="  ", picture_url=None)
    user = User.sign_up(profile, NOW)

    assert user.status is UserStatus.ACTIVE
    assert user.time_zone == "Asia/Seoul"
    assert user.name == "a"  # blank Google name falls back to the email's local part

    later = NOW + timedelta(days=1)
    user.record_login(GoogleProfile("s", "b@example.com", True, "새 이름", "https://pic"), later)

    assert (user.email, user.name, user.picture_url, user.last_login_at) == (
        "b@example.com",
        "새 이름",
        "https://pic",
        later,
    )
    assert not user.is_blocked


@pytest.mark.unit
def test_unknown_error_code_reads_as_login_failed() -> None:
    assert IdentityErrorCode.from_code("IDENTITY_001") is IdentityErrorCode.USER_BLOCKED
    assert IdentityErrorCode.from_code("<script>") is IdentityErrorCode.LOGIN_FAILED
