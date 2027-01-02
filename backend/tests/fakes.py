"""In-memory fakes shared by tests. Real ports, no database or network."""

import copy
from dataclasses import replace
from datetime import UTC, date, datetime

from app.contexts.identity.domain.errors import IdentityError, IdentityErrorCode
from app.contexts.identity.domain.login import LoginState
from app.contexts.identity.domain.ports import GoogleAuthorization
from app.contexts.identity.domain.repository import LoginStateRepository, UserRepository
from app.contexts.identity.domain.user import GoogleProfile, User
from app.contexts.ledger.domain.category import Category
from app.contexts.ledger.domain.repository import CategoryRepository, SubscriptionRepository, TransactionRepository
from app.contexts.ledger.domain.subscription import Subscription
from app.contexts.ledger.domain.transaction import Transaction
from app.contexts.schedule.domain.cursor import DoneKey, OpenKey
from app.contexts.schedule.domain.event import Event
from app.contexts.schedule.domain.repository import EventRepository, TodoRepository
from app.contexts.schedule.domain.todo import Todo, open_sort_key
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


# schedule ------------------------------------------------------------------------------------------


class InMemoryEventRepository(EventRepository):
    """Stores copies, like a database would, so tests see only what was saved."""

    def __init__(self) -> None:
        self.rows: dict[str, Event] = {}

    async def add(self, event: Event) -> None:
        self.rows[event.id] = copy.deepcopy(event)

    async def update(self, event: Event) -> bool:
        if await self.get(event.user_id, event.id) is None:
            return False
        self.rows[event.id] = replace(event, deleted_at=None)
        return True

    async def set_deleted(self, event: Event) -> None:
        self.rows[event.id].deleted_at = event.deleted_at

    async def get(self, user_id: str, event_id: str) -> Event | None:
        event = await self.get_including_deleted(user_id, event_id)
        return event if event and event.deleted_at is None else None

    async def get_including_deleted(self, user_id: str, event_id: str) -> Event | None:
        event = self.rows.get(event_id)
        return copy.deepcopy(event) if event and event.user_id == user_id else None

    async def list_between(self, user_id: str, start: date, end: date) -> list[Event]:
        return [
            copy.deepcopy(e)
            for e in self.rows.values()
            if e.user_id == user_id and e.deleted_at is None and start <= e.date <= end
        ]

    async def count_by_date(self, user_id: str, start: date, end: date) -> dict[date, int]:
        counts: dict[date, int] = {}
        for event in await self.list_between(user_id, start, end):
            counts[event.date] = counts.get(event.date, 0) + 1
        return counts


class InMemoryTodoRepository(TodoRepository):
    def __init__(self) -> None:
        self.rows: dict[str, Todo] = {}

    async def add(self, todo: Todo) -> None:
        self.rows[todo.id] = copy.deepcopy(todo)

    async def update(self, todo: Todo) -> bool:
        if await self.get(todo.user_id, todo.id) is None:
            return False
        self.rows[todo.id] = replace(todo, deleted_at=None)
        return True

    async def set_deleted(self, todo: Todo) -> None:
        self.rows[todo.id].deleted_at = todo.deleted_at

    async def get(self, user_id: str, todo_id: str) -> Todo | None:
        todo = await self.get_including_deleted(user_id, todo_id)
        return todo if todo and todo.deleted_at is None else None

    async def get_including_deleted(self, user_id: str, todo_id: str) -> Todo | None:
        todo = self.rows.get(todo_id)
        return copy.deepcopy(todo) if todo and todo.user_id == user_id else None

    def _live(self, user_id: str) -> list[Todo]:
        return [copy.deepcopy(t) for t in self.rows.values() if t.user_id == user_id and t.deleted_at is None]

    def _open(self, user_id: str) -> list[Todo]:
        return sorted((t for t in self._live(user_id) if t.completed_at is None), key=open_sort_key)

    async def list_open(self, user_id: str, after: OpenKey | None, limit: int) -> list[Todo]:
        rows = self._open(user_id)
        if after is not None:
            position = (after.due_date is None, after.due_date or date.max, after.created_at, after.id)
            rows = [t for t in rows if open_sort_key(t) > position]
        return rows[:limit]

    async def list_done(self, user_id: str, after: DoneKey | None, limit: int) -> list[Todo]:
        rows = sorted(
            (t for t in self._live(user_id) if t.completed_at is not None),
            key=lambda t: (t.completed_at, t.id),
            reverse=True,
        )
        if after is not None:
            rows = [t for t in rows if (t.completed_at, t.id) < (after.completed_at, after.id)]
        return rows[:limit]

    async def count_open(self, user_id: str) -> int:
        return len(self._open(user_id))

    async def list_open_due_by(self, user_id: str, today: date, limit: int) -> list[Todo]:
        return [t for t in self._open(user_id) if t.due_date is None or t.due_date <= today][:limit]

    async def count_open_due_by(self, user_id: str, today: date) -> int:
        return len(await self.list_open_due_by(user_id, today, 10**9))


# ledger --------------------------------------------------------------------------------------------


class InMemoryCategoryRepository(CategoryRepository):
    def __init__(self) -> None:
        self.rows: dict[str, Category] = {}

    def _taken(self, c: Category) -> bool:
        return any(
            (r.user_id, r.kind, r.name) == (c.user_id, c.kind, c.name) and r.id != c.id for r in self.rows.values()
        )

    async def list_all(self, user_id: str) -> list[Category]:
        return [copy.deepcopy(c) for c in self.rows.values() if c.user_id == user_id]

    async def get(self, user_id: str, category_id: str) -> Category | None:
        return next((c for c in await self.list_all(user_id) if c.id == category_id), None)

    async def add_missing(self, categories: list[Category]) -> None:
        for category in categories:
            if category.id not in self.rows:
                await self.add(category)

    async def add(self, category: Category) -> bool:
        if self._taken(category):
            return False
        self.rows[category.id] = copy.deepcopy(category)
        return True

    async def update(self, category: Category) -> bool:
        return await self.add(category)


class InMemoryTransactionRepository(TransactionRepository):
    def __init__(self) -> None:
        self.rows: dict[str, Transaction] = {}

    async def add(self, transaction: Transaction) -> None:
        self.rows[transaction.id] = copy.deepcopy(transaction)

    async def update(self, transaction: Transaction) -> bool:
        if await self.get(transaction.user_id, transaction.id) is None:
            return False
        self.rows[transaction.id] = replace(transaction, deleted_at=None)
        return True

    async def set_deleted(self, transaction: Transaction) -> None:
        self.rows[transaction.id].deleted_at = transaction.deleted_at

    async def get(self, user_id: str, transaction_id: str) -> Transaction | None:
        found = await self.get_including_deleted(user_id, transaction_id)
        return found if found and found.deleted_at is None else None

    async def get_including_deleted(self, user_id: str, transaction_id: str) -> Transaction | None:
        found = self.rows.get(transaction_id)
        return copy.deepcopy(found) if found and found.user_id == user_id else None

    async def list_between(self, user_id: str, start: date, end: date) -> list[Transaction]:
        return [
            copy.deepcopy(t)
            for t in self.rows.values()
            if t.user_id == user_id and t.deleted_at is None and start <= t.date <= end
        ]


class InMemorySubscriptionRepository(SubscriptionRepository):
    def __init__(self, transactions: InMemoryTransactionRepository) -> None:
        self.rows: dict[str, Subscription] = {}
        self._transactions = transactions

    async def add(self, subscription: Subscription) -> None:
        self.rows[subscription.id] = copy.deepcopy(subscription)

    async def update(self, subscription: Subscription) -> bool:
        stored = self.rows.get(subscription.id)
        if stored is None or stored.user_id != subscription.user_id or stored.version != subscription.version:
            return False
        subscription.version += 1
        self.rows[subscription.id] = copy.deepcopy(subscription)
        return True

    async def record(self, subscription: Subscription, transaction: Transaction) -> bool:
        if not await self.update(subscription):
            return False
        key = (transaction.subscription_id, transaction.due_date)
        if all((t.subscription_id, t.due_date) != key for t in self._transactions.rows.values()):
            await self._transactions.add(transaction)
        return True

    async def get(self, user_id: str, subscription_id: str) -> Subscription | None:
        found = await self.get_including_deleted(user_id, subscription_id)
        return found if found and found.deleted_at is None else None

    async def get_including_deleted(self, user_id: str, subscription_id: str) -> Subscription | None:
        found = self.rows.get(subscription_id)
        return copy.deepcopy(found) if found and found.user_id == user_id else None

    async def list_all(self, user_id: str) -> list[Subscription]:
        return [copy.deepcopy(s) for s in self.rows.values() if s.user_id == user_id and s.deleted_at is None]

    async def list_due(self, until: date) -> list[Subscription]:
        return [
            copy.deepcopy(s)
            for s in self.rows.values()
            if s.deleted_at is None and s.next_due_date is not None and s.next_due_date <= until
        ]
