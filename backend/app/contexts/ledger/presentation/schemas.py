"""Request and response bodies (docs/backend/api.md). Schemas check types and formats only;
amounts, lengths and billing days are domain rules with their own error codes (backend spec 2)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.contexts.ledger.application.dto import SubscriptionInput, TransactionInput
from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.subscription import Cycle

KindValue = Literal["expense", "income"]
CycleValue = Literal["monthly", "yearly"]


# requests ------------------------------------------------------------------------------------


class TransactionRequest(BaseModel):
    kind: KindValue
    amount: int
    category_id: str | None = None
    date: date
    memo: str | None = None

    def to_input(self) -> TransactionInput:
        return TransactionInput(Kind(self.kind), self.amount, self.category_id, self.date, self.memo)


class CategoryCreateRequest(BaseModel):
    kind: KindValue
    name: str


class CategoryUpdateRequest(BaseModel):
    name: str


class SubscriptionRequest(BaseModel):
    name: str
    amount: int
    category_id: str | None = None
    cycle: CycleValue
    billing_month: int | None = None
    billing_day: int

    def to_input(self) -> SubscriptionInput:
        return SubscriptionInput(
            self.name, self.amount, self.category_id, Cycle(self.cycle), self.billing_month, self.billing_day
        )


# responses: same fields as the DTOs ------------------------------------------------------------


class _FromDto(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CategoryResponse(_FromDto):
    id: str
    kind: KindValue
    name: str


class CategoriesResponse(BaseModel):
    categories: list[CategoryResponse]


class LedgerDeletedResponse(_FromDto):
    id: str
    restorable_until: datetime


class TransactionResponse(_FromDto):
    id: str
    kind: KindValue
    amount: int
    category_id: str
    category_name: str
    date: date
    memo: str | None
    is_automatic: bool


class TransactionFormResponse(_FromDto):
    transaction: TransactionResponse
    categories: list[CategoryResponse]


class TransactionDefaultsResponse(_FromDto):
    kind: KindValue
    date: date
    categories: list[CategoryResponse]


class CategoryExpenseResponse(_FromDto):
    category_id: str
    category_name: str
    amount: int
    percent: int


class LedgerDayResponse(_FromDto):
    date: date
    is_today: bool
    cumulative_net: int | None
    transactions: list[TransactionResponse]


class MonthResponse(_FromDto):
    month: str
    is_current: bool
    prev_month: str
    next_month: str
    income: int
    expense: int
    net: int
    category_expenses: list[CategoryExpenseResponse]
    category_id: str | None
    categories: list[CategoryResponse]
    days: list[LedgerDayResponse]
    refresh_at: datetime


class SubscriptionResponse(_FromDto):
    id: str
    name: str
    amount: int
    category_id: str
    category_name: str
    cycle: CycleValue
    billing_month: int | None
    billing_day: int
    is_paused: bool
    next_due_date: date | None
    due_label: str | None


class SubscriptionFormResponse(_FromDto):
    subscription: SubscriptionResponse
    categories: list[CategoryResponse]


class SubscriptionDefaultsResponse(_FromDto):
    cycle: CycleValue
    billing_month: int
    billing_day: int
    categories: list[CategoryResponse]


class SubscriptionListResponse(_FromDto):
    subscriptions: list[SubscriptionResponse]
    refresh_at: datetime


class LedgerSummaryResponse(_FromDto):
    today: date
    month: str
    income: int
    expense: int
    net: int
    upcoming: list[SubscriptionResponse]
    refresh_at: datetime
