"""Event: something on one day, all day or between two times (backend spec 4, "일정")."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Self
from uuid import uuid4

from app.contexts.schedule.domain.calendar import parse_minutes
from app.contexts.schedule.domain.common import check_restorable, valid_memo, valid_title
from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode


@dataclass(frozen=True)
class EventDraft:
    """What the user typed. Checked by ``Event.create`` / ``Event.edit``."""

    title: str
    date: date
    all_day: bool
    start_time: str | None
    end_time: str | None
    memo: str | None


@dataclass
class Event:
    id: str
    user_id: str
    title: str
    date: date
    all_day: bool
    start_time: str | None
    end_time: str | None
    memo: str | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @classmethod
    def create(cls, user_id: str, draft: EventDraft, now: datetime) -> Self:
        event = cls(
            id=str(uuid4()),
            user_id=user_id,
            title="",
            date=draft.date,
            all_day=draft.all_day,
            start_time=None,
            end_time=None,
            memo=None,
            created_at=now,
            updated_at=now,
        )
        event.edit(draft, now)
        return event

    def edit(self, draft: EventDraft, now: datetime) -> None:
        title = valid_title(draft.title)
        start, end = _valid_times(draft)
        memo = valid_memo(draft.memo)
        self.title, self.date, self.all_day = title, draft.date, draft.all_day
        self.start_time, self.end_time, self.memo = start, end, memo
        self.updated_at = now

    def delete(self, now: datetime) -> None:
        if self.deleted_at is None:
            self.deleted_at = now

    def restore(self, now: datetime) -> None:
        if self.deleted_at is None:
            return
        check_restorable(self.deleted_at, now)
        self.deleted_at = None

    @property
    def start_minutes(self) -> int | None:
        return None if self.start_time is None else parse_minutes(self.start_time)

    @property
    def end_minutes(self) -> int | None:
        return None if self.end_time is None else parse_minutes(self.end_time)

    def is_ongoing(self, today: date, now_minutes: int) -> bool:
        if self.all_day or self.date != today or self.start_minutes is None or self.end_minutes is None:
            return False
        return self.start_minutes <= now_minutes < self.end_minutes

    def sort_key(self) -> tuple[bool, int, datetime, str]:
        """All-day first, then start time, then creation order."""
        return (not self.all_day, self.start_minutes or 0, self.created_at, self.id)


def _valid_times(draft: EventDraft) -> tuple[str | None, str | None]:
    if draft.all_day:
        return None, None
    if not draft.start_time or not draft.end_time:
        raise ScheduleError(ScheduleErrorCode.TIME_REQUIRED)
    if parse_minutes(draft.end_time) <= parse_minutes(draft.start_time):
        raise ScheduleError(ScheduleErrorCode.END_BEFORE_START)
    return draft.start_time, draft.end_time


def sort_events(events: list[Event]) -> list[Event]:
    return sorted(events, key=Event.sort_key)
