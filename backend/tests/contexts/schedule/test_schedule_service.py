from datetime import UTC, date, datetime, timedelta

import pytest

from app.contexts.schedule.application.dto import TodoInput
from app.contexts.schedule.application.service import ScheduleService
from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode
from app.contexts.schedule.domain.event import Event, EventDraft
from app.contexts.schedule.domain.todo import DuePreset, Todo
from app.shared.auth import CurrentUser
from tests.fakes import FixedClock, InMemoryEventRepository, InMemoryTodoRepository

pytestmark = [pytest.mark.unit, pytest.mark.anyio]

USER = CurrentUser("u1", "Asia/Seoul")
OTHER = CurrentUser("u2", "Asia/Seoul")
TODAY = date(2027, 1, 2)


class Setup:
    def __init__(self, now: datetime = datetime(2027, 1, 2, 1, 30, tzinfo=UTC)) -> None:  # 10:30 Seoul
        self.clock = FixedClock(now)
        self.events = InMemoryEventRepository()
        self.todos = InMemoryTodoRepository()
        self.service = ScheduleService(self.events, self.todos, self.clock)

    async def event(self, title: str, day: date = TODAY, start: str | None = "10:00", end: str | None = "11:00"):  # noqa: ANN201
        draft = EventDraft(title, day, start is None, start, end, None)
        return await self.service.create_event(USER, draft)

    async def todo(self, title: str, preset: DuePreset = DuePreset.NONE, due: date | None = None):  # noqa: ANN201
        created = await self.service.create_todo(USER, TodoInput(title, preset, due, None))
        self.clock.current += timedelta(seconds=1)
        return created


async def test_today_summary_lists_todays_events_and_todos_due_by_today() -> None:
    s = Setup()
    await s.event("치과")
    await s.event("종일", start=None, end=None)
    await s.event("내일 일정", day=TODAY + timedelta(days=1))
    await s.todo("다가오는", DuePreset.DATE, date(2027, 1, 5))
    for i in range(6):
        await s.todo(f"없음{i}")
    await s.todo("지난", DuePreset.DATE, date(2027, 1, 1))
    await s.todo("오늘", DuePreset.TODAY)

    summary = await s.service.today_summary(USER)

    assert summary.today == TODAY
    assert [e.title for e in summary.events] == ["종일", "치과"]
    assert summary.events[1].is_ongoing
    assert summary.event_count == 2
    assert [t.title for t in summary.todos] == ["지난", "오늘", "없음0", "없음1", "없음2"]
    assert (summary.todo_count, summary.todo_more_count) == (8, 3)
    assert summary.refresh_at == datetime(2027, 1, 2, 2, 0, tzinfo=UTC)  # 11:00 Seoul, when 치과 ends


async def test_refresh_at_is_next_midnight_without_upcoming_events() -> None:
    s = Setup()

    summary = await s.service.today_summary(USER)

    assert summary.refresh_at == datetime(2027, 1, 2, 15, 0, tzinfo=UTC)


async def test_week_view_covers_monday_to_sunday_with_empty_days() -> None:
    s = Setup()
    await s.event("월요일", day=date(2026, 12, 28))
    await s.event("다음 주", day=date(2027, 1, 4))

    week = await s.service.events_view(USER, date(2026, 12, 30), "week")

    assert (week.start_date, week.end_date) == (date(2026, 12, 28), date(2027, 1, 3))
    assert (week.prev_date, week.next_date) == (date(2026, 12, 21), date(2027, 1, 4))
    assert len(week.days) == 7
    assert [d.date for d in week.days if d.is_today] == [TODAY]
    assert [e.title for e in week.days[0].events] == ["월요일"]
    assert week.new_event_date == TODAY

    other_week = await s.service.events_view(USER, date(2027, 1, 6), "week")
    assert other_week.new_event_date == date(2027, 1, 4)
    assert other_week.days[0].events[0].title == "다음 주"


async def test_day_view_defaults_to_today() -> None:
    s = Setup()
    await s.event("치과")

    day = await s.service.events_view(USER, None, "day")

    assert (day.start_date, day.prev_date, day.next_date) == (TODAY, date(2027, 1, 1), date(2027, 1, 3))
    assert day.new_event_date == TODAY and len(day.days) == 1


@pytest.mark.parametrize(
    ("now", "day", "expected"),
    [
        (datetime(2027, 1, 2, 1, 30, tzinfo=UTC), None, ("11:00", "12:00")),  # 10:30 Seoul
        (datetime(2027, 1, 2, 13, 10, tzinfo=UTC), None, ("23:00", "24:00")),  # 22:10 Seoul
        (datetime(2027, 1, 2, 14, 30, tzinfo=UTC), None, ("23:00", "24:00")),  # 23:30 Seoul
        (datetime(2027, 1, 2, 1, 30, tzinfo=UTC), date(2027, 1, 9), ("09:00", "10:00")),
    ],
)
async def test_new_event_defaults(now: datetime, day: date | None, expected: tuple[str, str]) -> None:
    s = Setup(now)

    defaults = s.service.event_defaults(USER, day)

    assert (defaults.start_time, defaults.end_time) == expected
    assert defaults.date == (day or TODAY)


async def test_keep_preset_does_not_move_the_due_date_across_midnight() -> None:
    s = Setup(datetime(2027, 1, 2, 14, 59, tzinfo=UTC))  # 23:59 Seoul
    created = await s.todo("여권 사진", DuePreset.TODAY)
    s.clock.current = datetime(2027, 1, 2, 15, 1, tzinfo=UTC)  # 00:01 Seoul, next day

    kept = await s.service.update_todo(USER, created.id, TodoInput("여권 사진 찍기", DuePreset.KEEP, None, None))
    moved = await s.service.update_todo(USER, created.id, TodoInput("여권 사진 찍기", DuePreset.TODAY, None, None))

    assert kept.due_date == TODAY and kept.due_label == "어제까지"
    assert moved.due_date == date(2027, 1, 3)


async def test_paging_survives_completing_and_deleting_in_between() -> None:
    s = Setup()
    created = [await s.todo(f"할 일 {i}") for i in range(7)]

    first = await s.service.list_todos(USER, "open", None, 3)
    await s.service.complete_todo(USER, created[1].id)  # on page 1
    await s.service.delete_todo(USER, created[4].id)  # on page 2
    second = await s.service.list_todos(USER, "open", first.next_cursor, 3)

    seen = [t.title for t in first.items + second.items]
    assert seen == ["할 일 0", "할 일 1", "할 일 2", "할 일 3", "할 일 5", "할 일 6"]  # nothing twice, nothing skipped
    assert second.next_cursor is None
    assert (first.open_count, second.open_count) == (7, 5)


async def test_done_list_is_most_recent_first_with_pages() -> None:
    s = Setup()
    created = [await s.todo(f"끝 {i}") for i in range(3)]
    for item in created:
        await s.service.complete_todo(USER, item.id)
        s.clock.current += timedelta(minutes=1)

    first = await s.service.list_todos(USER, "done", None, 2)
    second = await s.service.list_todos(USER, "done", first.next_cursor, 2)

    assert [t.title for t in first.items + second.items] == ["끝 2", "끝 1", "끝 0"]
    assert first.items[0].done_label == "오늘 끝냄" and first.items[0].is_done
    assert second.next_cursor is None


async def test_invalid_cursor_is_schedule_010() -> None:
    s = Setup()

    with pytest.raises(ScheduleError) as exc:
        await s.service.list_todos(USER, "open", "nope", None)

    assert exc.value.code == "SCHEDULE_010"


async def test_complete_twice_keeps_completed_at() -> None:
    s = Setup()
    item = await s.todo("빨래")

    first = await s.service.complete_todo(USER, item.id)
    s.clock.current += timedelta(hours=1)
    second = await s.service.complete_todo(USER, item.id)
    reopened = await s.service.reopen_todo(USER, item.id)
    reopened_again = await s.service.reopen_todo(USER, item.id)

    assert first.completed_at == second.completed_at
    assert not reopened.is_done and not reopened_again.is_done


async def test_delete_and_restore_within_ten_minutes() -> None:
    s = Setup()
    event = await s.event("치과")
    item = await s.todo("빨래")

    deleted = await s.service.delete_event(USER, event.id)
    assert deleted.restorable_until == s.clock.now() + timedelta(minutes=10)
    with pytest.raises(ScheduleError):
        await s.service.get_event(USER, event.id)
    assert (await s.service.restore_event(USER, event.id)).title == "치과"
    assert (await s.service.restore_event(USER, event.id)).title == "치과"  # not deleted: still 200

    await s.service.delete_todo(USER, item.id)
    s.clock.current += timedelta(minutes=11)
    with pytest.raises(ScheduleError) as exc:
        await s.service.restore_todo(USER, item.id)
    assert exc.value.code == "SCHEDULE_009"


async def test_other_users_data_is_not_found() -> None:
    s = Setup()
    event = await s.event("치과")
    item = await s.todo("빨래")

    for call in (
        s.service.get_event(OTHER, event.id),
        s.service.delete_event(OTHER, event.id),
        s.service.restore_event(OTHER, event.id),
        s.service.get_todo(OTHER, item.id),
        s.service.complete_todo(OTHER, item.id),
        s.service.restore_todo(OTHER, item.id),
    ):
        with pytest.raises(ScheduleError) as exc:
            await call
        assert exc.value.status_code == 404
    assert (await s.service.list_todos(OTHER, "open", None, None)).items == []
    assert (await s.service.today_summary(OTHER)).events == []


async def test_todo_detail_has_edit_screen_fields() -> None:
    s = Setup()
    item = await s.todo("서류", DuePreset.TOMORROW)

    detail = await s.service.get_todo(USER, item.id)

    assert detail.due_preset is DuePreset.TOMORROW
    assert detail.due_label == "내일까지"
    assert [o.preset for o in detail.due_options][1] is DuePreset.TODAY
    assert [o.label for o in s.service.due_options(USER)] == ["없음", "오늘", "내일", "날짜 고르기"]


@pytest.mark.parametrize("action", ["edit", "complete"])
async def test_a_late_change_does_not_bring_back_a_deleted_todo(action: str, monkeypatch: pytest.MonkeyPatch) -> None:
    s = Setup()
    todo = await s.todo("우유")
    save = s.todos.update

    async def deleted_first(row: Todo) -> bool:
        await s.service.delete_todo(USER, row.id)
        return await save(row)

    monkeypatch.setattr(s.todos, "update", deleted_first)
    with pytest.raises(ScheduleError) as error:
        if action == "edit":
            await s.service.update_todo(USER, todo.id, TodoInput("두유", DuePreset.NONE, None, None))
        else:
            await s.service.complete_todo(USER, todo.id)
    assert error.value.code == ScheduleErrorCode.TODO_NOT_FOUND.value[1]
    assert (await s.service.list_todos(USER, "open", None, None)).items == []
    assert (await s.service.restore_todo(USER, todo.id)).title == "우유"


async def test_a_late_edit_does_not_bring_back_a_deleted_event(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Setup()
    event = await s.event("치과")
    save = s.events.update

    async def deleted_first(row: Event) -> bool:
        await s.service.delete_event(USER, row.id)
        return await save(row)

    monkeypatch.setattr(s.events, "update", deleted_first)
    with pytest.raises(ScheduleError) as error:
        await s.service.update_event(USER, event.id, EventDraft("안과", TODAY, True, None, None, None))
    assert error.value.code == ScheduleErrorCode.EVENT_NOT_FOUND.value[1]
    assert (await s.service.today_summary(USER)).events == []
