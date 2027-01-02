"""In-memory fakes shared by tests. Real ports, no database or network."""

from dataclasses import replace
from datetime import UTC, datetime

from app.platform.auth.checker import UserAccess, UserAccessReader
from app.shared.auth import SESSION_IDLE_LIMIT, SessionRecord, SessionStore


class FixedClock:
    """Works for every context's Clock port (duck-typed: ``now()``)."""

    def __init__(self, now: datetime | None = None) -> None:
        self.current = now or datetime(2027, 1, 2, 1, 30, tzinfo=UTC)

    def now(self) -> datetime:
        return self.current


class FakeSessionStore(SessionStore):
    def __init__(self) -> None:
        self.records: dict[str, SessionRecord] = {}

    async def create(self, record: SessionRecord) -> None:
        self.records[record.id] = record

    async def find_by_token_hash(self, token_hash: str) -> SessionRecord | None:
        return next((r for r in self.records.values() if r.token_hash == token_hash), None)

    async def touch(self, session_id: str, last_used_at: datetime) -> None:
        self.records[session_id] = replace(self.records[session_id], last_used_at=last_used_at)

    async def delete(self, session_id: str) -> None:
        self.records.pop(session_id, None)

    async def delete_for_user(self, user_id: str) -> None:
        self.records = {k: r for k, r in self.records.items() if r.user_id != user_id}

    async def delete_expired(self, now: datetime) -> None:
        self.records = {
            k: r for k, r in self.records.items() if r.expires_at > now and r.last_used_at > now - SESSION_IDLE_LIMIT
        }


class FakeUserAccessReader(UserAccessReader):
    def __init__(self) -> None:
        self.users: dict[str, UserAccess] = {}

    def put(self, user_id: str, status: str = "active", time_zone: str = "Asia/Seoul") -> None:
        self.users[user_id] = UserAccess(user_id=user_id, status=status, time_zone=time_zone)

    async def get(self, user_id: str) -> UserAccess | None:
        return self.users.get(user_id)


# identity ------------------------------------------------------------------------------------------

from app.contexts.identity.domain.errors import IdentityError, IdentityErrorCode  # noqa: E402
from app.contexts.identity.domain.login import LoginState  # noqa: E402
from app.contexts.identity.domain.ports import GoogleAuthorization  # noqa: E402
from app.contexts.identity.domain.repository import LoginStateRepository, UserRepository  # noqa: E402
from app.contexts.identity.domain.user import GoogleProfile, User  # noqa: E402


class InMemoryUserRepository(UserRepository):
    def __init__(self, access: FakeUserAccessReader | None = None) -> None:
        self.users: dict[str, User] = {}
        self._access = access

    async def get(self, user_id: str) -> User | None:
        return self.users.get(user_id)

    async def get_by_google_sub(self, google_sub: str) -> User | None:
        return next((u for u in self.users.values() if u.google_sub == google_sub), None)

    async def add(self, user: User) -> None:
        self.users[user.id] = user
        if self._access is not None:
            self._access.put(user.id, user.status.value, user.time_zone)

    async def update(self, user: User) -> None:
        self.users[user.id] = user


class InMemoryLoginStateRepository(LoginStateRepository):
    def __init__(self) -> None:
        self.states: dict[str, LoginState] = {}

    async def add(self, login_state: LoginState) -> None:
        self.states[login_state.state] = login_state

    async def take(self, state: str) -> LoginState | None:
        return self.states.pop(state, None)

    async def delete_expired(self, now: datetime) -> None:
        self.states = {k: s for k, s in self.states.items() if s.expires_at > now}


GOOGLE_PROFILE = GoogleProfile(
    sub="google-sub-1",
    email="tester@example.com",
    email_verified=True,
    name="테스터",
    picture_url=None,
)


class FakeGoogle(GoogleAuthorization):
    def __init__(self, profile: GoogleProfile = GOOGLE_PROFILE, *, unavailable: bool = False) -> None:
        self.profile = profile
        self.unavailable = unavailable
        self.exchanged: list[tuple[str, str, str]] = []

    def authorization_url(self, *, state: str, nonce: str, code_verifier: str) -> str:
        return f"https://accounts.example/auth?state={state}"

    async def fetch_profile(self, *, code: str, code_verifier: str, nonce: str) -> GoogleProfile:
        if self.unavailable:
            raise IdentityError(IdentityErrorCode.GOOGLE_UNAVAILABLE)
        self.exchanged.append((code, code_verifier, nonce))
        return self.profile
