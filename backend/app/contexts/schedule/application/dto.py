"""Data handed to presentation. Everything the screen shows is decided here or in the domain (decision 0005)."""

from dataclasses import dataclass
from datetime import date, datetime

from app.contexts.schedule.domain.todo import DueOption, DuePreset


@dataclass(frozen=True)
class EventDTO:
    id: str
    title: str
    date: date
    all_day: bool
    start_time: str | None
    end_time: str | None
    memo: str | None
    is_ongoing: bool


@dataclass(frozen=True)
class DayDTO:
    date: date
    is_today: bool
    events: list[EventDTO]


@dataclass(frozen=True)
class EventsViewDTO:
    view: str
    today: date
    start_date: date
    end_date: date
    prev_date: date
    next_date: date
    new_event_date: date
    refresh_at: datetime
    days: list[DayDTO]


@dataclass(frozen=True)
class CalendarDayDTO:
    date: date
    in_month: bool
    is_today: bool
    event_count: int


@dataclass(frozen=True)
class CalendarDTO:
    today: date
    start_date: date
    prev_date: date
    next_date: date
    new_event_date: date
    refresh_at: datetime
    weeks: list[list[CalendarDayDTO]]


@dataclass(frozen=True)
class EventDefaultsDTO:
    date: date
    all_day: bool
    start_time: str
    end_time: str


@dataclass(frozen=True)
class DeletedDTO:
    id: str
    restorable_until: datetime


@dataclass(frozen=True)
class TodoDTO:
    id: str
    title: str
    due_date: date | None
    due_status: str
    due_label: str | None
    is_done: bool
    completed_at: datetime | None
    done_label: str | None
    memo: str | None
    due_preset: DuePreset
    due_options: list[DueOption]


@dataclass(frozen=True)
class TodoListDTO:
    status: str
    open_count: int
    items: list[TodoDTO]
    next_cursor: str | None


@dataclass(frozen=True)
class TodaySummaryDTO:
    today: date
    events: list[EventDTO]
    event_count: int
    todos: list[TodoDTO]
    todo_count: int
    todo_more_count: int
    refresh_at: datetime


@dataclass(frozen=True)
class TodoInput:
    title: str
    due_preset: DuePreset
    due_date: date | None
    memo: str | None
