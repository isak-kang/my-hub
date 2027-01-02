"""Data handed to presentation. Everything the screen shows is decided here or in the domain (decision 0005)."""

from dataclasses import dataclass
from datetime import date, datetime

from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.subscription import Cycle


@dataclass(frozen=True)
class TransactionInput:
    kind: Kind
    amount: int
    category_id: str | None
    date: date
    memo: str | None


@dataclass(frozen=True)
class SubscriptionInput:
    name: str
    amount: int
    category_id: str | None
    cycle: Cycle
    billing_month: int | None
    billing_day: int


@dataclass(frozen=True)
class CategoryDTO:
    id: str
    kind: Kind
    name: str


@dataclass(frozen=True)
class DeletedDTO:
    id: str
    restorable_until: datetime


@dataclass(frozen=True)
class TransactionDTO:
    id: str
    kind: Kind
    amount: int
    category_id: str
    category_name: str
    date: date
    memo: str | None
    is_automatic: bool


@dataclass(frozen=True)
class TransactionFormDTO:
    transaction: TransactionDTO
    categories: list[CategoryDTO]


@dataclass(frozen=True)
class TransactionDefaultsDTO:
    kind: Kind
    date: date
    categories: list[CategoryDTO]


@dataclass(frozen=True)
class CategoryExpenseDTO:
    category_id: str
    category_name: str
    amount: int
    percent: int


@dataclass(frozen=True)
class DayDTO:
    date: date
    is_today: bool
    cumulative_net: int | None
    transactions: list[TransactionDTO]


@dataclass(frozen=True)
class MonthDTO:
    month: str
    is_current: bool
    prev_month: str
    next_month: str
    income: int
    expense: int
    net: int
    category_expenses: list[CategoryExpenseDTO]
    category_id: str | None
    categories: list[CategoryDTO]
    days: list[DayDTO]
    refresh_at: datetime


@dataclass(frozen=True)
class SubscriptionDTO:
    id: str
    name: str
    amount: int
    category_id: str
    category_name: str
    cycle: Cycle
    billing_month: int | None
    billing_day: int
    is_paused: bool
    next_due_date: date | None
    due_label: str | None


@dataclass(frozen=True)
class SubscriptionFormDTO:
    subscription: SubscriptionDTO
    categories: list[CategoryDTO]


@dataclass(frozen=True)
class SubscriptionDefaultsDTO:
    cycle: Cycle
    billing_month: int
    billing_day: int
    categories: list[CategoryDTO]


@dataclass(frozen=True)
class SubscriptionListDTO:
    subscriptions: list[SubscriptionDTO]
    refresh_at: datetime


@dataclass(frozen=True)
class SummaryDTO:
    today: date
    month: str
    income: int
    expense: int
    net: int
    upcoming: list[SubscriptionDTO]
    refresh_at: datetime
