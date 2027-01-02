"""Transaction: one expense or income on one day (backend spec 5, "기록")."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Self
from uuid import uuid4

from app.contexts.ledger.domain.category import Category
from app.contexts.ledger.domain.common import Kind, check_restorable, valid_amount, valid_date, valid_memo
from app.contexts.ledger.domain.errors import LedgerError, LedgerErrorCode


@dataclass(frozen=True)
class TransactionDraft:
    kind: Kind
    amount: int
    date: date
    memo: str | None


@dataclass
class Transaction:
    id: str
    user_id: str
    category_id: str
    kind: Kind
    amount: int
    date: date
    memo: str | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    # Set only on automatic records: which occurrence this is. Editing never changes it (FR-SUB-04).
    subscription_id: str | None = None
    due_date: date | None = None

    @classmethod
    def create(cls, user_id: str, draft: TransactionDraft, category: Category | None, now: datetime) -> Self:
        transaction = cls(str(uuid4()), user_id, "", draft.kind, 0, draft.date, None, now, now)
        transaction.edit(draft, category, now)
        return transaction

    def edit(self, draft: TransactionDraft, category: Category | None, now: datetime) -> None:
        amount, category_id = valid_amount(draft.amount), category_for(draft.kind, category)
        day, memo = valid_date(draft.date), valid_memo(draft.memo)
        self.kind, self.amount, self.category_id = draft.kind, amount, category_id
        self.date, self.memo, self.updated_at = day, memo, now

    def delete(self, now: datetime) -> None:
        if self.deleted_at is None:
            self.deleted_at = now

    def restore(self, now: datetime) -> None:
        if self.deleted_at is not None:
            check_restorable(self.deleted_at, now)
            self.deleted_at = None

    @property
    def signed_amount(self) -> int:
        return self.amount if self.kind is Kind.INCOME else -self.amount


def category_for(kind: Kind, category: Category | None) -> str:
    """``category`` is the user's own category, or None when the id was missing or not theirs."""
    if category is None or category.kind is not kind:
        raise LedgerError(LedgerErrorCode.CATEGORY_REQUIRED)
    return category.id
