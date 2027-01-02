"""Monthly totals (FR-LED-05, FR-LED-08). Pure functions over one month's transactions."""

from dataclasses import dataclass
from datetime import date

from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.transaction import Transaction


@dataclass(frozen=True)
class Totals:
    income: int
    expense: int

    @property
    def net(self) -> int:
        return self.income - self.expense


def totals(transactions: list[Transaction]) -> Totals:
    return Totals(
        income=sum(t.amount for t in transactions if t.kind is Kind.INCOME),
        expense=sum(t.amount for t in transactions if t.kind is Kind.EXPENSE),
    )


def cumulative_net(transactions: list[Transaction]) -> dict[date, int]:
    """Income minus expense from the 1st through each day that has a transaction."""
    result: dict[date, int] = {}
    running = 0
    for transaction in sorted(transactions, key=lambda t: t.date):
        running += transaction.signed_amount
        result[transaction.date] = running
    return result


@dataclass(frozen=True)
class CategoryExpense:
    category_id: str
    amount: int
    percent: int


def expense_by_category(transactions: list[Transaction]) -> list[CategoryExpense]:
    """Largest first. ``percent`` is the rounded share of the month's expenses."""
    amounts: dict[str, int] = {}
    for t in transactions:
        if t.kind is Kind.EXPENSE:
            amounts[t.category_id] = amounts.get(t.category_id, 0) + t.amount
    total = sum(amounts.values())
    return [
        CategoryExpense(category_id, amount, (amount * 200 + total) // (total * 2))
        for category_id, amount in sorted(amounts.items(), key=lambda item: (-item[1], item[0]))
    ]


def newest_first(transactions: list[Transaction]) -> list[Transaction]:
    return sorted(transactions, key=lambda t: (t.date, t.created_at, t.id), reverse=True)
