"""Schedule use cases: today summary, events, todos (docs/backend/api.md API-10 to API-28)."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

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
    TodoInput,
    TodoListDTO,
)
from app.contexts.schedule.domain.calendar import (
    MINUTES_PER_DAY,
    format_minutes,
    local_now,
    local_to_utc,
    month_start,
    next_month_start,
    week_start,
)
from app.contexts.schedule.domain.common import restorable_until
from app.contexts.schedule.domain.cursor import (
    DoneKey,
    OpenKey,
    clamp_limit,
    decode_done_cursor,
    decode_open_cursor,
    encode_cursor,
)
from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode
from app.contexts.schedule.domain.event import Event, EventDraft, sort_events
from app.contexts.schedule.domain.ports import Clock
from app.contexts.schedule.domain.repository import EventRepository, TodoRepository
from app.contexts.schedule.domain.todo import SUMMARY_LIMIT, DueOption, Todo, done_label, due_options, preset_for
from app.shared.auth import CurrentUser

DAY_VIEW = "day"
WEEK_VIEW = "week"
OPEN = "open"
DONE = "done"


@dataclass(frozen=True)
class Moment:
    """ "Now" for one user: the UTC instant, their today and the minute of their day."""

    now: datetime
    time_zone: str
    today: date
    minutes: int

    @classmethod
    def of(cls, now: datetime, time_zone: str) -> "Moment":
        local = local_now(now, time_zone)
        return cls(now=now, time_zone=time_zone, today=local.date(), minutes=local.hour * 60 + local.minute)

    def next_midnight(self) -> datetime:
        return local_to_utc(self.today, MINUTES_PER_DAY, self.time_zone)

    def refresh_at(self, todays_events: list[Event]) -> datetime:
        """The nearest start/end of today's events still ahead, or the next midnight."""
        candidates = [self.next_midnight()]
        for event in todays_events:
            for minutes in (event.start_minutes, event.end_minutes):
                if minutes is not None and not event.all_day:
                    instant = local_to_utc(event.date, minutes, self.time_zone)
                    if instant > self.now:
                        candidates.append(instant)
        return min(candidates)


class ScheduleService:
    def __init__(self, events: EventRepository, todos: TodoRepository, clock: Clock) -> None:
        self._events = events
        self._todos = todos
        self._clock = clock

    def _moment(self, user: CurrentUser) -> Moment:
        return Moment.of(self._clock.now(), user.time_zone)

    # today summary ---------------------------------------------------------------------------

    async def today_summary(self, user: CurrentUser) -> TodaySummaryDTO:
        m = self._moment(user)
        events = sort_events(await self._events.list_between(user.user_id, m.today, m.today))
        todos = await self._todos.list_open_due_by(user.user_id, m.today, SUMMARY_LIMIT)
        todo_count = await self._todos.count_open_due_by(user.user_id, m.today)
        return TodaySummaryDTO(
            today=m.today,
            events=[self._event_dto(e, m) for e in events],
            event_count=len(events),
            todos=[self._todo_dto(t, m) for t in todos],
            todo_count=todo_count,
            todo_more_count=max(0, todo_count - SUMMARY_LIMIT),
            refresh_at=m.refresh_at(events),
        )

    # events ----------------------------------------------------------------------------------

    async def events_view(self, user: CurrentUser, day: date | None, view: str) -> EventsViewDTO:
        m = self._moment(user)
        anchor = day or m.today
        if view == WEEK_VIEW:
            start, end = week_start(anchor), week_start(anchor) + timedelta(days=6)
            prev_date, next_date = start - timedelta(days=7), start + timedelta(days=7)
            new_event_date = m.today if start <= m.today <= end else start
        else:
            start = end = anchor
            prev_date, next_date = anchor - timedelta(days=1), anchor + timedelta(days=1)
            new_event_date = anchor
        events = await self._events.list_between(user.user_id, start, end)
        by_day: dict[date, list[Event]] = {}
        for event in events:
            by_day.setdefault(event.date, []).append(event)
        days = [
            DayDTO(
                date=d,
                is_today=d == m.today,
                events=[self._event_dto(e, m) for e in sort_events(by_day.get(d, []))],
            )
            for d in (start + timedelta(days=i) for i in range((end - start).days + 1))
        ]
        todays = by_day.get(m.today) if start <= m.today <= end else None
        if todays is None:
            todays = await self._events.list_between(user.user_id, m.today, m.today)
        return EventsViewDTO(
            view=view,
            today=m.today,
            start_date=start,
            end_date=end,
            prev_date=prev_date,
            next_date=next_date,
            new_event_date=new_event_date,
            refresh_at=m.refresh_at(todays),
            days=days,
        )

    async def calendar(self, user: CurrentUser, day: date | None) -> CalendarDTO:
        """The month containing ``day`` as Monday-to-Sunday weeks, filled up with days of the months around it."""
        m = self._moment(user)
        first = month_start(day or m.today)
        following = next_month_start(first)
        start = week_start(first)
        length = (week_start(following - timedelta(days=1)) + timedelta(days=7) - start).days
        days = [start + timedelta(days=i) for i in range(length)]
        counts = await self._events.count_by_date(user.user_id, days[0], days[-1])
        cells = [
            CalendarDayDTO(date=d, in_month=first <= d < following, is_today=d == m.today, event_count=counts.get(d, 0))
            for d in days
        ]
        return CalendarDTO(
            today=m.today,
            start_date=first,
            prev_date=month_start(first - timedelta(days=1)),
            next_date=following,
            new_event_date=m.today if first <= m.today < following else first,
            refresh_at=m.next_midnight(),
            weeks=[cells[i : i + 7] for i in range(0, length, 7)],
        )

    def event_defaults(self, user: CurrentUser, day: date | None) -> EventDefaultsDTO:
        """Today: the next full hour for one hour (23:00-24:00 late at night). Other days: 09:00-10:00."""
        m = self._moment(user)
        target = day or m.today
        if target == m.today:
            hour = min(m.minutes // 60 + 1, 23)
            start, end = hour * 60, hour * 60 + 60
        else:
            start, end = 9 * 60, 10 * 60
        return EventDefaultsDTO(
            date=target, all_day=False, start_time=format_minutes(start), end_time=format_minutes(end)
        )

    async def create_event(self, user: CurrentUser, draft: EventDraft) -> EventDTO:
        m = self._moment(user)
        event = Event.create(user.user_id, draft, m.now)
        await self._events.add(event)
        return self._event_dto(event, m)

    async def get_event(self, user: CurrentUser, event_id: str) -> EventDTO:
        return self._event_dto(await self._event(user, event_id), self._moment(user))

    async def update_event(self, user: CurrentUser, event_id: str, draft: EventDraft) -> EventDTO:
        m = self._moment(user)
        event = await self._event(user, event_id)
        event.edit(draft, m.now)
        await self._save_event(event)
        return self._event_dto(event, m)

    async def delete_event(self, user: CurrentUser, event_id: str) -> DeletedDTO:
        m = self._moment(user)
        event = await self._event(user, event_id)
        event.delete(m.now)
        await self._events.set_deleted(event)
        assert event.deleted_at is not None
        return DeletedDTO(id=event.id, restorable_until=restorable_until(event.deleted_at))

    async def restore_event(self, user: CurrentUser, event_id: str) -> EventDTO:
        m = self._moment(user)
        event = await self._events.get_including_deleted(user.user_id, event_id)
        if event is None:
            raise ScheduleError(ScheduleErrorCode.EVENT_NOT_FOUND)
        if event.deleted_at is not None:
            event.restore(m.now)
            await self._events.set_deleted(event)
        return self._event_dto(event, m)

    async def _event(self, user: CurrentUser, event_id: str) -> Event:
        event = await self._events.get(user.user_id, event_id)
        if event is None:
            raise ScheduleError(ScheduleErrorCode.EVENT_NOT_FOUND)
        return event

    async def _save_event(self, event: Event) -> None:
        if not await self._events.update(event):
            raise ScheduleError(ScheduleErrorCode.EVENT_NOT_FOUND)

    @staticmethod
    def _event_dto(event: Event, m: Moment) -> EventDTO:
        return EventDTO(
            id=event.id,
            title=event.title,
            date=event.date,
            all_day=event.all_day,
            start_time=event.start_time,
            end_time=event.end_time,
            memo=event.memo,
            is_ongoing=event.is_ongoing(m.today, m.minutes),
        )

    # todos -----------------------------------------------------------------------------------

    async def list_todos(self, user: CurrentUser, status: str, cursor: str | None, limit: int | None) -> TodoListDTO:
        m = self._moment(user)
        size = clamp_limit(limit)
        # One extra row tells whether there is a next page.
        next_key: OpenKey | DoneKey | None = None
        if status == DONE:
            done = await self._todos.list_done(user.user_id, decode_done_cursor(cursor) if cursor else None, size + 1)
            page = done[:size]
            if len(done) > size and page[-1].completed_at is not None:
                next_key = DoneKey(page[-1].completed_at, page[-1].id)
        else:
            open_ = await self._todos.list_open(user.user_id, decode_open_cursor(cursor) if cursor else None, size + 1)
            page = open_[:size]
            if len(open_) > size:
                last = page[-1]
                next_key = OpenKey(last.due_date, last.created_at, last.id)
        return TodoListDTO(
            status=DONE if status == DONE else OPEN,
            open_count=await self._todos.count_open(user.user_id),
            items=[self._todo_dto(t, m) for t in page],
            next_cursor=encode_cursor(next_key) if next_key else None,
        )

    async def create_todo(self, user: CurrentUser, data: TodoInput) -> TodoDTO:
        m = self._moment(user)
        todo = Todo.create(user.user_id, data.title, data.due_preset, data.due_date, data.memo, m.today, m.now)
        await self._todos.add(todo)
        return self._todo_dto(todo, m)

    async def get_todo(self, user: CurrentUser, todo_id: str) -> TodoDTO:
        return self._todo_dto(await self._todo(user, todo_id), self._moment(user))

    async def update_todo(self, user: CurrentUser, todo_id: str, data: TodoInput) -> TodoDTO:
        m = self._moment(user)
        todo = await self._todo(user, todo_id)
        todo.edit(data.title, data.due_preset, data.due_date, data.memo, m.today, m.now)
        await self._save_todo(todo)
        return self._todo_dto(todo, m)

    async def delete_todo(self, user: CurrentUser, todo_id: str) -> DeletedDTO:
        m = self._moment(user)
        todo = await self._todo(user, todo_id)
        todo.delete(m.now)
        await self._todos.set_deleted(todo)
        assert todo.deleted_at is not None
        return DeletedDTO(id=todo.id, restorable_until=restorable_until(todo.deleted_at))

    async def restore_todo(self, user: CurrentUser, todo_id: str) -> TodoDTO:
        m = self._moment(user)
        todo = await self._todos.get_including_deleted(user.user_id, todo_id)
        if todo is None:
            raise ScheduleError(ScheduleErrorCode.TODO_NOT_FOUND)
        if todo.deleted_at is not None:
            todo.restore(m.now)
            await self._todos.set_deleted(todo)
        return self._todo_dto(todo, m)

    async def complete_todo(self, user: CurrentUser, todo_id: str) -> TodoDTO:
        m = self._moment(user)
        todo = await self._todo(user, todo_id)
        if not todo.is_done:
            todo.complete(m.now)
            await self._save_todo(todo)
        return self._todo_dto(todo, m)

    async def reopen_todo(self, user: CurrentUser, todo_id: str) -> TodoDTO:
        m = self._moment(user)
        todo = await self._todo(user, todo_id)
        if todo.is_done:
            todo.reopen(m.now)
            await self._save_todo(todo)
        return self._todo_dto(todo, m)

    def due_options(self, user: CurrentUser) -> list[DueOption]:
        return due_options(self._moment(user).today)

    async def _todo(self, user: CurrentUser, todo_id: str) -> Todo:
        todo = await self._todos.get(user.user_id, todo_id)
        if todo is None:
            raise ScheduleError(ScheduleErrorCode.TODO_NOT_FOUND)
        return todo

    async def _save_todo(self, todo: Todo) -> None:
        if not await self._todos.update(todo):
            raise ScheduleError(ScheduleErrorCode.TODO_NOT_FOUND)

    @staticmethod
    def _todo_dto(todo: Todo, m: Moment) -> TodoDTO:
        finished = None
        if todo.completed_at is not None:
            finished = done_label(local_now(todo.completed_at, m.time_zone).date(), m.today)
        return TodoDTO(
            id=todo.id,
            title=todo.title,
            due_date=todo.due_date,
            due_status=todo.due_status(m.today).value,
            due_label=todo.due_label(m.today),
            is_done=todo.is_done,
            completed_at=todo.completed_at.astimezone(UTC) if todo.completed_at else None,
            done_label=finished,
            memo=todo.memo,
            due_preset=preset_for(todo.due_date, m.today),
            due_options=due_options(m.today),
        )
