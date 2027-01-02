"""Request and response bodies (docs/backend/api.md). Schemas check types and formats only;
lengths, required fields and time order are domain rules with their own error codes (backend spec 2)."""

from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field

from app.contexts.schedule.application.dto import (
    CalendarDayDTO,
    CalendarDTO,
    DayDTO,
    DeletedDTO,
    EventDefaultsDTO,
    EventDTO,
    EventsViewDTO,
    TodaySummaryDTO,
    TodoDTO,
    TodoListDTO,
)
from app.contexts.schedule.domain.event import EventDraft
from app.contexts.schedule.domain.todo import DueOption, DuePreset

StartTime = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", examples=["10:00"])]
EndTime = Annotated[str, Field(pattern=r"^(([01]\d|2[0-3]):[0-5]\d|24:00)$", examples=["11:00"])]
DueStatusValue = Literal["overdue", "today", "upcoming", "none"]


# requests ------------------------------------------------------------------------------------


class EventRequest(BaseModel):
    title: str
    date: date
    all_day: bool = False
    start_time: StartTime | None = None
    end_time: EndTime | None = None
    memo: str | None = None

    def to_draft(self) -> EventDraft:
        return EventDraft(
            title=self.title,
            date=self.date,
            all_day=self.all_day,
            start_time=self.start_time,
            end_time=self.end_time,
            memo=self.memo,
        )


class TodoCreateRequest(BaseModel):
    title: str
    due_preset: Literal["none", "today", "tomorrow", "date", "keep"] = "none"
    due_date: date | None = None
    memo: str | None = None

    def preset(self) -> DuePreset:
        return DuePreset(self.due_preset)


class TodoUpdateRequest(TodoCreateRequest):
    due_preset: Literal["none", "today", "tomorrow", "date", "keep"] = "keep"


# responses -----------------------------------------------------------------------------------


class EventItem(BaseModel):
    id: str
    title: str
    date: date
    all_day: bool
    start_time: str | None
    end_time: str | None
    is_ongoing: bool

    @classmethod
    def from_dto(cls, dto: EventDTO) -> Self:
        return cls(
            id=dto.id,
            title=dto.title,
            date=dto.date,
            all_day=dto.all_day,
            start_time=dto.start_time,
            end_time=dto.end_time,
            is_ongoing=dto.is_ongoing,
        )


class EventDetail(EventItem):
    memo: str | None

    @classmethod
    def from_dto(cls, dto: EventDTO) -> Self:
        return cls(**EventItem.from_dto(dto).model_dump(), memo=dto.memo)


class DayResponse(BaseModel):
    date: date
    is_today: bool
    events: list[EventItem]

    @classmethod
    def from_dto(cls, dto: DayDTO) -> Self:
        return cls(date=dto.date, is_today=dto.is_today, events=[EventItem.from_dto(e) for e in dto.events])


class EventsViewResponse(BaseModel):
    view: Literal["day", "week"]
    today: date
    start_date: date
    end_date: date
    prev_date: date
    next_date: date
    new_event_date: date
    refresh_at: datetime
    days: list[DayResponse]

    @classmethod
    def from_dto(cls, dto: EventsViewDTO) -> Self:
        return cls(
            view=dto.view,  # type: ignore[arg-type]
            today=dto.today,
            start_date=dto.start_date,
            end_date=dto.end_date,
            prev_date=dto.prev_date,
            next_date=dto.next_date,
            new_event_date=dto.new_event_date,
            refresh_at=dto.refresh_at,
            days=[DayResponse.from_dto(d) for d in dto.days],
        )


class CalendarDayResponse(BaseModel):
    date: date
    in_month: bool
    is_today: bool
    event_count: int

    @classmethod
    def from_dto(cls, dto: CalendarDayDTO) -> Self:
        return cls(date=dto.date, in_month=dto.in_month, is_today=dto.is_today, event_count=dto.event_count)


class CalendarResponse(BaseModel):
    today: date
    start_date: date
    prev_date: date
    next_date: date
    new_event_date: date
    refresh_at: datetime
    weeks: list[list[CalendarDayResponse]]

    @classmethod
    def from_dto(cls, dto: CalendarDTO) -> Self:
        return cls(
            today=dto.today,
            start_date=dto.start_date,
            prev_date=dto.prev_date,
            next_date=dto.next_date,
            new_event_date=dto.new_event_date,
            refresh_at=dto.refresh_at,
            weeks=[[CalendarDayResponse.from_dto(d) for d in week] for week in dto.weeks],
        )


class EventDefaultsResponse(BaseModel):
    date: date
    all_day: bool
    start_time: str
    end_time: str

    @classmethod
    def from_dto(cls, dto: EventDefaultsDTO) -> Self:
        return cls(date=dto.date, all_day=dto.all_day, start_time=dto.start_time, end_time=dto.end_time)


class DeletedResponse(BaseModel):
    id: str
    restorable_until: datetime

    @classmethod
    def from_dto(cls, dto: DeletedDTO) -> Self:
        return cls(id=dto.id, restorable_until=dto.restorable_until)


class DueOptionResponse(BaseModel):
    preset: Literal["none", "today", "tomorrow", "date"]
    label: str
    date: date | None
    description: str

    @classmethod
    def from_domain(cls, option: DueOption) -> Self:
        return cls(
            preset=option.preset.value,  # type: ignore[arg-type]
            label=option.label,
            date=option.date,
            description=option.description,
        )


class DueOptionsResponse(BaseModel):
    options: list[DueOptionResponse]


class TodoItem(BaseModel):
    id: str
    title: str
    due_date: date | None
    due_status: DueStatusValue
    due_label: str | None
    is_done: bool
    completed_at: datetime | None
    done_label: str | None

    @classmethod
    def from_dto(cls, dto: TodoDTO) -> Self:
        return cls(
            id=dto.id,
            title=dto.title,
            due_date=dto.due_date,
            due_status=dto.due_status,  # type: ignore[arg-type]
            due_label=dto.due_label,
            is_done=dto.is_done,
            completed_at=dto.completed_at,
            done_label=dto.done_label,
        )


class TodoDetail(TodoItem):
    memo: str | None
    due_preset: Literal["none", "today", "tomorrow", "date"]
    due_options: list[DueOptionResponse]

    @classmethod
    def from_dto(cls, dto: TodoDTO) -> Self:
        return cls(
            **TodoItem.from_dto(dto).model_dump(),
            memo=dto.memo,
            due_preset=dto.due_preset.value,  # type: ignore[arg-type]
            due_options=[DueOptionResponse.from_domain(o) for o in dto.due_options],
        )


class TodoListResponse(BaseModel):
    status: Literal["open", "done"]
    open_count: int
    items: list[TodoItem]
    next_cursor: str | None

    @classmethod
    def from_dto(cls, dto: TodoListDTO) -> Self:
        return cls(
            status=dto.status,  # type: ignore[arg-type]
            open_count=dto.open_count,
            items=[TodoItem.from_dto(t) for t in dto.items],
            next_cursor=dto.next_cursor,
        )


class TodaySummaryResponse(BaseModel):
    today: date
    events: list[EventItem]
    event_count: int
    todos: list[TodoItem]
    todo_count: int
    todo_more_count: int
    refresh_at: datetime

    @classmethod
    def from_dto(cls, dto: TodaySummaryDTO) -> Self:
        return cls(
            today=dto.today,
            events=[EventItem.from_dto(e) for e in dto.events],
            event_count=dto.event_count,
            todos=[TodoItem.from_dto(t) for t in dto.todos],
            todo_count=dto.todo_count,
            todo_more_count=dto.todo_more_count,
            refresh_at=dto.refresh_at,
        )
