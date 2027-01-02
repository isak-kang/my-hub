"""Rules events and todos share: title, memo, soft delete and the 10-minute restore."""

from datetime import datetime, timedelta

from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode

TITLE_MAX = 100
MEMO_MAX = 1000
RESTORE_WINDOW = timedelta(minutes=10)


def valid_title(title: str) -> str:
    stripped = title.strip()
    if not stripped:
        raise ScheduleError(ScheduleErrorCode.TITLE_REQUIRED)
    if len(stripped) > TITLE_MAX:
        raise ScheduleError(ScheduleErrorCode.TITLE_TOO_LONG)
    return stripped


def valid_memo(memo: str | None) -> str | None:
    """An empty memo is stored as ``None``."""
    if memo is None or not memo.strip():
        return None
    if len(memo) > MEMO_MAX:
        raise ScheduleError(ScheduleErrorCode.MEMO_TOO_LONG)
    return memo


def restorable_until(deleted_at: datetime) -> datetime:
    return deleted_at + RESTORE_WINDOW


def check_restorable(deleted_at: datetime, now: datetime) -> None:
    if now > restorable_until(deleted_at):
        raise ScheduleError(ScheduleErrorCode.RESTORE_EXPIRED)
