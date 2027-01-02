"""Subscription: a payment that repeats monthly or yearly and records itself (backend spec 5, "정기 결제")."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Self
from uuid import uuid4

from app.contexts.ledger.domain.calendar import Month, clamped_date
from app.contexts.ledger.domain.category import Category
from app.contexts.ledger.domain.common import Kind, check_restorable, valid_amount
from app.contexts.ledger.domain.errors import LedgerError, LedgerErrorCode
from app.contexts.ledger.domain.transaction import Transaction, category_for

NAME_MAX = 50


class Cycle(StrEnum):
    MONTHLY = "monthly"
    YEARLY = "yearly"


@dataclass(frozen=True)
class Schedule:
    cycle: Cycle
    billing_month: int | None
    billing_day: int

    @classmethod
    def checked(cls, cycle: Cycle, billing_month: int | None, billing_day: int) -> Self:
        if not 1 <= billing_day <= 31:
            raise LedgerError(LedgerErrorCode.BILLING_DAY_INVALID)
        if cycle is Cycle.MONTHLY:
            return cls(cycle, None, billing_day)
        if billing_month is None or not 1 <= billing_month <= 12:
            raise LedgerError(LedgerErrorCode.BILLING_MONTH_INVALID)
        return cls(cycle, billing_month, billing_day)

    def _in_period(self, day: date) -> date:
        """The occurrence in ``day``'s month (monthly) or year (yearly)."""
        return clamped_date(day.year, self.billing_month or day.month, self.billing_day)

    def after(self, due: date) -> date:
        """The occurrence one period later, from the original billing day: Jan 31, Feb 28, Mar 31."""
        if self.cycle is Cycle.MONTHLY:
            return self._in_period(Month.of(due).shift(1).first)
        return self._in_period(date(due.year + 1, 1, 1))

    def on_or_after(self, day: date) -> date:
        due = self._in_period(day)
        return due if due >= day else self.after(due)

    def same_period(self, a: date, b: date) -> bool:
        return a.year == b.year and (self.cycle is Cycle.YEARLY or a.month == b.month)


@dataclass(frozen=True)
class SubscriptionDraft:
    name: str
    amount: int
    cycle: Cycle
    billing_month: int | None
    billing_day: int


@dataclass
class Subscription:
    id: str
    user_id: str
    category_id: str
    name: str
    amount: int
    cycle: Cycle
    billing_month: int | None
    billing_day: int
    next_due_date: date | None
    """The earliest occurrence not recorded yet. None while paused."""
    last_recorded_on: date | None
    last_recorded_cycle: Cycle | None
    """The cycle that occurrence belonged to. Tells a monthly record apart from this year's yearly one."""
    is_paused: bool
    version: int
    """Goes up by one on every save; a save based on an older version is refused."""
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @classmethod
    def create(
        cls, user_id: str, draft: SubscriptionDraft, category: Category | None, today: date, now: datetime
    ) -> Self:
        name, amount, schedule, category_id = _checked(draft, category)
        return cls(
            id=str(uuid4()),
            user_id=user_id,
            category_id=category_id,
            name=name,
            amount=amount,
            cycle=schedule.cycle,
            billing_month=schedule.billing_month,
            billing_day=schedule.billing_day,
            next_due_date=schedule.on_or_after(today),
            last_recorded_on=None,
            last_recorded_cycle=None,
            is_paused=False,
            version=1,
            created_at=now,
            updated_at=now,
        )

    @property
    def schedule(self) -> Schedule:
        return Schedule(self.cycle, self.billing_month, self.billing_day)

    def edit(self, draft: SubscriptionDraft, category: Category | None, today: date, now: datetime) -> None:
        name, amount, schedule, category_id = _checked(draft, category)
        previous = self.schedule
        self.name, self.amount, self.category_id = name, amount, category_id
        self.cycle, self.billing_month, self.billing_day = schedule.cycle, schedule.billing_month, schedule.billing_day
        self.updated_at = now
        if schedule != previous and not self.is_paused:
            self.next_due_date = self._next_from(today)

    def pause(self, now: datetime) -> None:
        self.is_paused, self.next_due_date, self.updated_at = True, None, now

    def resume(self, today: date, now: datetime) -> None:
        """Occurrences that fell inside the pause are not recorded."""
        if self.is_paused:
            self.is_paused, self.updated_at = False, now
            self.next_due_date = self._next_from(today)

    def delete(self, now: datetime) -> None:
        if self.deleted_at is None:
            self.deleted_at = now

    def restore(self, now: datetime) -> None:
        if self.deleted_at is not None:
            check_restorable(self.deleted_at, now)
            self.deleted_at = None

    def is_due(self, today: date) -> bool:
        return self.deleted_at is None and self.next_due_date is not None and self.next_due_date <= today

    def record_next(self, now: datetime) -> Transaction:
        """The expense for ``next_due_date``; moves on to the following occurrence."""
        due = self.next_due_date
        if due is None:
            raise ValueError("a paused subscription has nothing to record")
        self.last_recorded_on, self.last_recorded_cycle = due, self.cycle
        self.next_due_date = self.schedule.after(due)
        return Transaction(
            id=str(uuid4()),
            user_id=self.user_id,
            category_id=self.category_id,
            kind=Kind.EXPENSE,
            amount=self.amount,
            date=due,
            memo=self.name,
            created_at=now,
            updated_at=now,
            subscription_id=self.id,
            due_date=due,
        )

    def _next_from(self, today: date) -> date:
        """The first occurrence from today on, skipping a month or year that is already recorded."""
        schedule, last = self.schedule, self.last_recorded_on
        due = schedule.on_or_after(today if last is None else max(today, last + timedelta(days=1)))
        # A monthly plan turned yearly is a new payment, so its monthly records do not use up the year.
        new_plan = self.last_recorded_cycle is Cycle.MONTHLY and self.cycle is Cycle.YEARLY
        if last is not None and not new_plan and schedule.same_period(due, last):
            due = schedule.after(due)
        return due


def _checked(draft: SubscriptionDraft, category: Category | None) -> tuple[str, int, Schedule, str]:
    name = draft.name.strip()
    if not name:
        raise LedgerError(LedgerErrorCode.SUBSCRIPTION_NAME_REQUIRED)
    if len(name) > NAME_MAX:
        raise LedgerError(LedgerErrorCode.SUBSCRIPTION_NAME_TOO_LONG)
    return (
        name,
        valid_amount(draft.amount),
        Schedule.checked(draft.cycle, draft.billing_month, draft.billing_day),
        category_for(Kind.EXPENSE, category),
    )


def sort_subscriptions(subscriptions: list[Subscription]) -> list[Subscription]:
    """Next due first; paused ones last, by name."""
    return sorted(subscriptions, key=lambda s: (s.next_due_date is None, s.next_due_date or date.max, s.name, s.id))
