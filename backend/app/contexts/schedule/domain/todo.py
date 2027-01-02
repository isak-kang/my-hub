"""Todo: something to do, maybe by a date (backend spec 4, "할 일")."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Self
from uuid import uuid4

from app.contexts.schedule.domain.calendar import month_day, with_weekday
from app.contexts.schedule.domain.common import check_restorable, valid_memo, valid_title
from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode

SUMMARY_LIMIT = 5


class DueStatus(str, Enum):
    OVERDUE = "overdue"
    TODAY = "today"
    UPCOMING = "upcoming"
    NONE = "none"


class DuePreset(str, Enum):
    NONE = "none"
    TODAY = "today"
    TOMORROW = "tomorrow"
    DATE = "date"
    KEEP = "keep"
    """Edit only: the user did not touch the due date, keep what is stored."""


@dataclass(frozen=True)
class DueOption:
    preset: DuePreset
    label: str
    date: date | None
    description: str


@dataclass
class Todo:
    id: str
    user_id: str
    title: str
    due_date: date | None
    memo: str | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @classmethod
    def create(
        cls,
        user_id: str,
        title: str,
        preset: DuePreset,
        due_date: date | None,
        memo: str | None,
        today: date,
        now: datetime,
    ) -> Self:
        return cls(
            id=str(uuid4()),
            user_id=user_id,
            title=valid_title(title),
            due_date=resolve_due(preset, due_date, today, current=None),
            memo=valid_memo(memo),
            completed_at=None,
            created_at=now,
            updated_at=now,
        )

    def edit(
        self, title: str, preset: DuePreset, due_date: date | None, memo: str | None, today: date, now: datetime
    ) -> None:
        new_title = valid_title(title)
        new_due = resolve_due(preset, due_date, today, current=self.due_date)
        new_memo = valid_memo(memo)
        self.title, self.due_date, self.memo = new_title, new_due, new_memo
        self.updated_at = now

    @property
    def is_done(self) -> bool:
        return self.completed_at is not None

    def complete(self, now: datetime) -> None:
        """Idempotent: completing again keeps the first completion time."""
        if self.completed_at is None:
            self.completed_at = now
            self.updated_at = now

    def reopen(self, now: datetime) -> None:
        if self.completed_at is not None:
            self.completed_at = None
            self.updated_at = now

    def delete(self, now: datetime) -> None:
        if self.deleted_at is None:
            self.deleted_at = now

    def restore(self, now: datetime) -> None:
        if self.deleted_at is None:
            return
        check_restorable(self.deleted_at, now)
        self.deleted_at = None

    def due_status(self, today: date) -> DueStatus:
        if self.is_done or self.due_date is None:
            return DueStatus.NONE
        if self.due_date < today:
            return DueStatus.OVERDUE
        if self.due_date == today:
            return DueStatus.TODAY
        return DueStatus.UPCOMING

    def due_label(self, today: date) -> str | None:
        if self.is_done or self.due_date is None:
            return None
        return due_label(self.due_date, today)

    def counts_for_today(self, today: date) -> bool:
        """In the dashboard's today area: open and overdue, due today or without a due date."""
        return not self.is_done and (self.due_date is None or self.due_date <= today)


def due_label(due: date, today: date) -> str:
    if due == today:
        return "오늘까지"
    if due == today - timedelta(days=1):
        return "어제까지"
    if due == today + timedelta(days=1):
        return "내일까지"
    return f"{month_day(due, today)}까지"


def done_label(completed_on: date, today: date) -> str:
    """``completed_on`` is the completion day in the user's zone."""
    if completed_on == today:
        return "오늘 끝냄"
    if completed_on == today - timedelta(days=1):
        return "어제 끝냄"
    return f"{month_day(completed_on, today)} 끝냄"


def resolve_due(preset: DuePreset, due_date: date | None, today: date, *, current: date | None) -> date | None:
    """The due date to store. "Today" and "tomorrow" are the user's today at the moment of saving."""
    if preset is DuePreset.NONE:
        return None
    if preset is DuePreset.TODAY:
        return today
    if preset is DuePreset.TOMORROW:
        return today + timedelta(days=1)
    if preset is DuePreset.DATE:
        if due_date is None:
            raise ScheduleError(ScheduleErrorCode.DUE_DATE_REQUIRED)
        return due_date
    return current  # KEEP (on create, current is None: same as NONE)


def preset_for(due: date | None, today: date) -> DuePreset:
    """Which choice the edit screen starts on."""
    if due is None:
        return DuePreset.NONE
    if due == today:
        return DuePreset.TODAY
    if due == today + timedelta(days=1):
        return DuePreset.TOMORROW
    return DuePreset.DATE


def due_options(today: date) -> list[DueOption]:
    tomorrow = today + timedelta(days=1)
    return [
        DueOption(DuePreset.NONE, "없음", None, "마감일 없이 저장해요"),
        DueOption(DuePreset.TODAY, "오늘", today, f"{with_weekday(today, today)}까지"),
        DueOption(DuePreset.TOMORROW, "내일", tomorrow, f"{with_weekday(tomorrow, today)}까지"),
        DueOption(DuePreset.DATE, "날짜 고르기", None, "달력에서 날짜를 골라요"),
    ]


def open_sort_key(todo: Todo) -> tuple[bool, date, datetime, str]:
    """Overdue -> today -> upcoming -> no due date; earlier due first, then creation order.

    Equal to ``(due_date ASC NULLS LAST, created_at, id)``, which does not depend on "today",
    so a cursor stays valid across midnight.
    """
    return (todo.due_date is None, todo.due_date or date.max, todo.created_at, todo.id)
