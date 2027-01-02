"""Months and days in the user's time zone."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Self
from zoneinfo import ZoneInfo


def local_today(now: datetime, time_zone: str) -> date:
    return now.astimezone(ZoneInfo(time_zone)).date()


def next_midnight(today: date, time_zone: str) -> datetime:
    return datetime.combine(today + timedelta(days=1), time(0), tzinfo=ZoneInfo(time_zone)).astimezone(UTC)


def clamped_date(year: int, month: int, day: int) -> date:
    """``day`` of that month, or the month's last day when it is shorter (FR-SUB-09)."""
    return date(year, month, min(day, monthrange(year, month)[1]))


def days_left_label(day: date, today: date) -> str:
    days = (day - today).days
    if days < 0:
        return "곧 기록돼요"
    return {0: "오늘", 1: "내일"}.get(days, f"{days}일 뒤")


@dataclass(frozen=True, order=True)
class Month:
    year: int
    month: int

    @classmethod
    def of(cls, day: date) -> Self:
        return cls(day.year, day.month)

    @classmethod
    def parse(cls, value: str) -> Self:
        year, month = value.split("-")
        return cls(int(year), int(month))

    def shift(self, months: int) -> "Month":
        index = self.year * 12 + self.month - 1 + months
        return Month(index // 12, index % 12 + 1)

    @property
    def first(self) -> date:
        return date(self.year, self.month, 1)

    @property
    def last(self) -> date:
        return clamped_date(self.year, self.month, 31)

    def __str__(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"
