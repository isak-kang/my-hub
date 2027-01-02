"""Dates in the user's time zone and how they read in Korean (backend spec 2, "날짜와 시각")."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

WEEKDAYS = ("월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일")
MINUTES_PER_DAY = 24 * 60


def local_now(now: datetime, time_zone: str) -> datetime:
    return now.astimezone(ZoneInfo(time_zone))


def week_start(day: date) -> date:
    """Weeks start on Monday."""
    return day - timedelta(days=day.weekday())


def month_start(day: date) -> date:
    return day.replace(day=1)


def next_month_start(day: date) -> date:
    return month_start(month_start(day) + timedelta(days=31))


def month_day(day: date, today: date) -> str:
    """ "1월 5일", with the year when it is not this year: "2026년 12월 20일"."""
    text = f"{day.month}월 {day.day}일"
    return text if day.year == today.year else f"{day.year}년 {text}"


def with_weekday(day: date, today: date) -> str:
    return f"{month_day(day, today)} {WEEKDAYS[day.weekday()]}"


def parse_minutes(value: str) -> int:
    """``HH:MM`` -> minutes since midnight. ``24:00`` -> 1440 (end of day)."""
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


def format_minutes(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def local_to_utc(day: date, minutes: int, time_zone: str) -> datetime:
    """A wall-clock time on ``day`` in the user's zone as a UTC instant. 1440 is the next midnight."""
    wall_clock = datetime.combine(day, time(0)) + timedelta(minutes=minutes)
    return wall_clock.replace(tzinfo=ZoneInfo(time_zone)).astimezone(UTC)
