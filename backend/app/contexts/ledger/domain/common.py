"""Rules the ledger aggregates share: amount, memo, soft delete and the 10-minute restore."""

from datetime import date, datetime, timedelta
from enum import StrEnum

from app.contexts.ledger.domain.errors import LedgerError, LedgerErrorCode

AMOUNT_MAX = 10_000_000_000
MEMO_MAX = 1000
MIN_DATE = date(2000, 1, 1)
MAX_DATE = date(2100, 12, 31)
RESTORE_WINDOW = timedelta(minutes=10)


class Kind(StrEnum):
    EXPENSE = "expense"
    INCOME = "income"


def valid_amount(amount: int) -> int:
    """Whole won, always positive; ``Kind`` carries the direction (NFR-06)."""
    if amount < 1:
        raise LedgerError(LedgerErrorCode.AMOUNT_REQUIRED)
    if amount > AMOUNT_MAX:
        raise LedgerError(LedgerErrorCode.AMOUNT_TOO_LARGE)
    return amount


def valid_memo(memo: str | None) -> str | None:
    if memo is None or not memo.strip():
        return None
    if len(memo) > MEMO_MAX:
        raise LedgerError(LedgerErrorCode.MEMO_TOO_LONG)
    return memo


def valid_date(day: date) -> date:
    if not MIN_DATE <= day <= MAX_DATE:
        raise LedgerError(LedgerErrorCode.DATE_OUT_OF_RANGE)
    return day


def restorable_until(deleted_at: datetime) -> datetime:
    return deleted_at + RESTORE_WINDOW


def check_restorable(deleted_at: datetime, now: datetime) -> None:
    if now > restorable_until(deleted_at):
        raise LedgerError(LedgerErrorCode.RESTORE_EXPIRED)
