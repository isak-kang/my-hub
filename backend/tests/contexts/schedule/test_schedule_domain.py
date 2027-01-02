from datetime import UTC, date, datetime, timedelta

import pytest

from app.contexts.schedule.domain.calendar import local_now, local_to_utc, month_day, week_start, with_weekday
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
from app.contexts.schedule.domain.todo import (
    DuePreset,
    DueStatus,
    Todo,
    done_label,
    due_label,
    due_options,
    open_sort_key,
    preset_for,
    resolve_due,
)

pytestmark = pytest.mark.unit

TODAY = date(2027, 1, 2)  # a Saturday
NOW = datetime(2027, 1, 2, 1, 30, tzinfo=UTC)  # 10:30 in Seoul


def draft(**kwargs: object) -> EventDraft:
    values: dict[str, object] = {
        "title": "치과 정기검진",
        "date": TODAY,
        "all_day": False,
        "start_time": "10:00",
        "end_time": "11:00",
        "memo": None,
    }
    return EventDraft(**(values | kwargs))  # type: ignore[arg-type]


def todo(due: date | None, created_minute: int = 0, **kwargs: object) -> Todo:
    return Todo(
        id=f"t{created_minute:03d}",
        user_id="u1",
        title="할 일",
        due_date=due,
        memo=None,
        completed_at=None,
        created_at=NOW + timedelta(minutes=created_minute),
        updated_at=NOW,
        **kwargs,  # type: ignore[arg-type]
    )


def code_of(exc: pytest.ExceptionInfo[ScheduleError]) -> str:
    return exc.value.code


# calendar ----------------------------------------------------------------------------------------


def test_today_is_decided_in_the_users_zone() -> None:
    # 00:30 in Seoul on Jan 2 is still Jan 1 in UTC.
    assert local_now(datetime(2027, 1, 1, 15, 30, tzinfo=UTC), "Asia/Seoul").date() == date(2027, 1, 2)
    assert local_now(datetime(2027, 1, 1, 14, 59, tzinfo=UTC), "Asia/Seoul").date() == date(2027, 1, 1)


def test_week_starts_on_monday_and_dates_read_in_korean() -> None:
    assert week_start(TODAY) == date(2026, 12, 28)
    assert week_start(date(2026, 12, 28)) == date(2026, 12, 28)
    assert with_weekday(TODAY, TODAY) == "1월 2일 토요일"
    assert month_day(date(2026, 12, 20), TODAY) == "2026년 12월 20일"


def test_local_wall_clock_to_utc_including_midnight() -> None:
    assert local_to_utc(TODAY, 10 * 60, "Asia/Seoul") == datetime(2027, 1, 2, 1, 0, tzinfo=UTC)
    assert local_to_utc(TODAY, 24 * 60, "Asia/Seoul") == datetime(2027, 1, 2, 15, 0, tzinfo=UTC)


# events ------------------------------------------------------------------------------------------


def test_event_validation() -> None:
    cases = [
        (draft(title="   "), ScheduleErrorCode.TITLE_REQUIRED),
        (draft(title="가" * 101), ScheduleErrorCode.TITLE_TOO_LONG),
        (draft(start_time=None), ScheduleErrorCode.TIME_REQUIRED),
        (draft(end_time="10:00"), ScheduleErrorCode.END_BEFORE_START),
        (draft(start_time="11:00", end_time="10:00"), ScheduleErrorCode.END_BEFORE_START),
        (draft(memo="가" * 1001), ScheduleErrorCode.MEMO_TOO_LONG),
    ]
    for bad, expected in cases:
        with pytest.raises(ScheduleError) as exc:
            Event.create("u1", bad, NOW)
        assert code_of(exc) == expected.value[1]


def test_event_trims_title_drops_empty_memo_and_ignores_times_when_all_day() -> None:
    event = Event.create("u1", draft(title="  치과  ", memo="  ", all_day=True), NOW)

    assert event.title == "치과"
    assert event.memo is None
    assert (event.start_time, event.end_time) == (None, None)


def test_event_may_end_at_midnight() -> None:
    event = Event.create("u1", draft(start_time="23:00", end_time="24:00"), NOW)

    assert event.is_ongoing(TODAY, 23 * 60 + 59)


def test_ongoing_is_start_inclusive_end_exclusive_and_today_only() -> None:
    event = Event.create("u1", draft(), NOW)
    all_day = Event.create("u1", draft(all_day=True), NOW)

    assert not event.is_ongoing(TODAY, 9 * 60 + 59)
    assert event.is_ongoing(TODAY, 10 * 60)
    assert not event.is_ongoing(TODAY, 11 * 60)
    assert not event.is_ongoing(TODAY + timedelta(days=1), 10 * 60 + 30)
    assert not all_day.is_ongoing(TODAY, 10 * 60 + 30)


def test_events_sort_all_day_first_then_start_then_created() -> None:
    late = Event.create("u1", draft(title="늦게", start_time="15:00", end_time="16:00"), NOW)
    early_second = Event.create("u1", draft(title="둘째"), NOW + timedelta(seconds=1))
    early_first = Event.create("u1", draft(title="첫째"), NOW)
    all_day = Event.create("u1", draft(title="종일", all_day=True), NOW + timedelta(hours=1))

    assert [e.title for e in sort_events([late, early_second, all_day, early_first])] == [
        "종일",
        "첫째",
        "둘째",
        "늦게",
    ]


def test_restore_within_ten_minutes_only() -> None:
    event = Event.create("u1", draft(), NOW)
    event.delete(NOW)
    event.restore(NOW + timedelta(minutes=10))
    assert event.deleted_at is None

    event.delete(NOW)
    with pytest.raises(ScheduleError) as exc:
        event.restore(NOW + timedelta(minutes=10, seconds=1))
    assert code_of(exc) == "SCHEDULE_009"


# todos -------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("due", "status", "label"),
    [
        (date(2026, 12, 31), DueStatus.OVERDUE, "2026년 12월 31일까지"),
        (date(2027, 1, 1), DueStatus.OVERDUE, "어제까지"),
        (TODAY, DueStatus.TODAY, "오늘까지"),
        (date(2027, 1, 3), DueStatus.UPCOMING, "내일까지"),
        (date(2027, 1, 5), DueStatus.UPCOMING, "1월 5일까지"),
        (date(2026, 12, 20), DueStatus.OVERDUE, "2026년 12월 20일까지"),
        (None, DueStatus.NONE, None),
    ],
)
def test_due_status_and_label(due: date | None, status: DueStatus, label: str | None) -> None:
    item = todo(due)

    assert item.due_status(TODAY) is status
    assert item.due_label(TODAY) == label


def test_done_todos_have_no_due_status_and_a_done_label() -> None:
    item = todo(date(2027, 1, 1))
    item.complete(NOW)

    assert item.due_status(TODAY) is DueStatus.NONE and item.due_label(TODAY) is None
    assert done_label(TODAY, TODAY) == "오늘 끝냄"
    assert done_label(date(2027, 1, 1), TODAY) == "어제 끝냄"
    assert done_label(date(2026, 12, 30), TODAY) == "2026년 12월 30일 끝냄"
    assert due_label(date(2027, 1, 20), TODAY) == "1월 20일까지"


def test_complete_is_idempotent_and_keeps_the_first_time() -> None:
    item = todo(None)
    item.complete(NOW)
    item.complete(NOW + timedelta(hours=1))
    assert item.completed_at == NOW

    item.reopen(NOW)
    item.reopen(NOW)
    assert item.completed_at is None


def test_resolve_due_presets() -> None:
    assert resolve_due(DuePreset.NONE, TODAY, TODAY, current=TODAY) is None
    assert resolve_due(DuePreset.TODAY, None, TODAY, current=None) == TODAY
    assert resolve_due(DuePreset.TOMORROW, None, TODAY, current=None) == date(2027, 1, 3)
    assert resolve_due(DuePreset.DATE, date(2027, 2, 1), TODAY, current=None) == date(2027, 2, 1)
    assert resolve_due(DuePreset.KEEP, None, TODAY, current=date(2027, 1, 1)) == date(2027, 1, 1)
    with pytest.raises(ScheduleError) as exc:
        resolve_due(DuePreset.DATE, None, TODAY, current=None)
    assert code_of(exc) == "SCHEDULE_008"


def test_preset_for_the_edit_screen_and_due_options() -> None:
    assert preset_for(None, TODAY) is DuePreset.NONE
    assert preset_for(TODAY, TODAY) is DuePreset.TODAY
    assert preset_for(date(2027, 1, 3), TODAY) is DuePreset.TOMORROW
    assert preset_for(date(2027, 1, 1), TODAY) is DuePreset.DATE

    options = due_options(TODAY)
    assert [o.preset for o in options] == [DuePreset.NONE, DuePreset.TODAY, DuePreset.TOMORROW, DuePreset.DATE]
    assert options[1].description == "1월 2일 토요일까지"
    assert options[2].description == "1월 3일 일요일까지"


def test_open_order_is_overdue_today_upcoming_then_no_due_date() -> None:
    items = [
        todo(None, 1),
        todo(date(2027, 1, 5), 2),
        todo(TODAY, 3),
        todo(date(2027, 1, 1), 4),
        todo(date(2026, 12, 31), 5),
        todo(TODAY, 0),
    ]

    ordered = sorted(items, key=open_sort_key)

    assert [t.id for t in ordered] == ["t005", "t004", "t000", "t003", "t002", "t001"]


# cursors -----------------------------------------------------------------------------------------


def test_cursor_round_trip_and_rejection() -> None:
    open_key = OpenKey(None, NOW, "t1")
    dated = OpenKey(TODAY, NOW, "t2")
    done_key = DoneKey(NOW, "t3")

    assert decode_open_cursor(encode_cursor(open_key)) == open_key
    assert decode_open_cursor(encode_cursor(dated)) == dated
    assert decode_done_cursor(encode_cursor(done_key)) == done_key
    for bad in ["garbage!!", encode_cursor(done_key), "eyJzIjoib3BlbiJ9"]:
        with pytest.raises(ScheduleError) as exc:
            decode_open_cursor(bad)
        assert code_of(exc) == "SCHEDULE_010"
    with pytest.raises(ScheduleError):
        decode_done_cursor(encode_cursor(open_key))


def test_limit_is_clamped() -> None:
    assert (clamp_limit(None), clamp_limit(500), clamp_limit(0), clamp_limit(10)) == (30, 100, 1, 10)
