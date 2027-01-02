from datetime import UTC, date, datetime

import pytest

from app.contexts.ledger.domain.calendar import Month, days_left_label, local_today, next_midnight
from app.contexts.ledger.domain.category import Category, default_categories
from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.errors import LedgerError
from app.contexts.ledger.domain.monthly import cumulative_net, expense_by_category, newest_first, totals
from app.contexts.ledger.domain.subscription import Cycle, Schedule, Subscription, SubscriptionDraft
from app.contexts.ledger.domain.transaction import Transaction, TransactionDraft

pytestmark = pytest.mark.unit

NOW = datetime(2027, 1, 5, 3, 0, tzinfo=UTC)
TODAY = date(2027, 1, 5)
FOOD = Category.create("u1", Kind.EXPENSE, "식비", 0, NOW)
BUS = Category.create("u1", Kind.EXPENSE, "교통", 1, NOW)
PAY = Category.create("u1", Kind.INCOME, "급여", 0, NOW)


def _transaction(category: Category, amount: int, day: int) -> Transaction:
    return Transaction.create("u1", TransactionDraft(category.kind, amount, date(2027, 1, day), None), category, NOW)


def _draft(**changes: object) -> SubscriptionDraft:
    values: dict[str, object] = {
        "name": "음악",
        "amount": 10_900,
        "cycle": Cycle.MONTHLY,
        "billing_month": None,
        "billing_day": 5,
    }
    return SubscriptionDraft(**(values | changes))  # type: ignore[arg-type]


def _code(error: pytest.ExceptionInfo[LedgerError]) -> str:
    return error.value.code


def test_month_end_days_are_clamped_and_come_back() -> None:
    schedule = Schedule.checked(Cycle.MONTHLY, None, 31)

    assert schedule.on_or_after(date(2027, 2, 1)) == date(2027, 2, 28)
    assert schedule.after(date(2027, 2, 28)) == date(2027, 3, 31)
    assert schedule.after(date(2027, 12, 31)) == date(2028, 1, 31)


def test_leap_day_every_year() -> None:
    schedule = Schedule.checked(Cycle.YEARLY, 2, 29)

    assert schedule.on_or_after(date(2027, 1, 1)) == date(2027, 2, 28)
    assert schedule.after(date(2027, 2, 28)) == date(2028, 2, 29)
    assert schedule.on_or_after(date(2027, 3, 1)) == date(2028, 2, 29)


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"name": " "}, "LEDGER_013"),
        ({"name": "가" * 51}, "LEDGER_014"),
        ({"amount": 0}, "LEDGER_002"),
        ({"billing_day": 0}, "LEDGER_015"),
        ({"billing_day": 32}, "LEDGER_015"),
        ({"cycle": Cycle.YEARLY}, "LEDGER_016"),
        ({"cycle": Cycle.YEARLY, "billing_month": 13}, "LEDGER_016"),
    ],
)
def test_subscription_input_rules(changes: dict[str, object], code: str) -> None:
    with pytest.raises(LedgerError) as error:
        Subscription.create("u1", _draft(**changes), FOOD, TODAY, NOW)
    assert _code(error) == code


def test_subscription_needs_an_expense_category() -> None:
    for category in (None, PAY):
        with pytest.raises(LedgerError) as error:
            Subscription.create("u1", _draft(), category, TODAY, NOW)
        assert _code(error) == "LEDGER_004"


def test_moving_the_billing_day_does_not_charge_the_same_month_twice() -> None:
    subscription = Subscription.create("u1", _draft(), FOOD, TODAY, NOW)
    recorded = subscription.record_next(NOW)
    subscription.edit(_draft(billing_day=20), FOOD, TODAY, NOW)

    assert (recorded.date, recorded.due_date, recorded.memo) == (TODAY, TODAY, "음악")
    assert subscription.next_due_date == date(2027, 2, 20)


def test_monthly_turned_yearly_is_a_new_payment() -> None:
    subscription = Subscription.create("u1", _draft(), FOOD, TODAY, NOW)
    subscription.record_next(NOW)
    subscription.edit(_draft(cycle=Cycle.YEARLY, billing_month=1, billing_day=10), FOOD, TODAY, NOW)

    assert subscription.next_due_date == date(2027, 1, 10)


def test_monthly_turned_yearly_keeps_its_first_date_through_later_changes() -> None:
    subscription = Subscription.create("u1", _draft(), FOOD, TODAY, NOW)
    subscription.record_next(NOW)
    yearly = {"cycle": Cycle.YEARLY, "billing_month": 3}
    subscription.edit(_draft(**yearly), FOOD, TODAY, NOW)
    subscription.edit(_draft(**yearly, billing_day=10), FOOD, TODAY, NOW)
    assert subscription.next_due_date == date(2027, 3, 10)

    subscription.pause(NOW)
    subscription.resume(TODAY, NOW)
    assert subscription.next_due_date == date(2027, 3, 10)

    subscription.record_next(NOW)
    subscription.edit(_draft(**yearly, billing_day=20), FOOD, date(2027, 3, 10), NOW)
    assert subscription.next_due_date == date(2028, 3, 20)


def test_back_to_monthly_does_not_charge_the_same_month_twice() -> None:
    subscription = Subscription.create("u1", _draft(), FOOD, TODAY, NOW)
    subscription.record_next(NOW)
    subscription.edit(_draft(cycle=Cycle.YEARLY, billing_month=3), FOOD, TODAY, NOW)
    subscription.edit(_draft(billing_day=20), FOOD, TODAY, NOW)

    assert subscription.next_due_date == date(2027, 2, 20)


def test_renaming_keeps_the_next_due_date_and_pausing_drops_it() -> None:
    subscription = Subscription.create("u1", _draft(billing_day=20), FOOD, TODAY, NOW)
    subscription.edit(_draft(billing_day=20, name="음악 가족"), FOOD, date(2027, 1, 25), NOW)
    assert subscription.next_due_date == date(2027, 1, 20)

    subscription.pause(NOW)
    subscription.edit(_draft(billing_day=7), FOOD, TODAY, NOW)
    assert subscription.next_due_date is None and not subscription.is_due(TODAY)
    with pytest.raises(ValueError):
        subscription.record_next(NOW)

    subscription.resume(date(2027, 3, 8), NOW)
    assert subscription.next_due_date == date(2027, 4, 7)


def test_totals_cumulative_and_shares() -> None:
    rows = [_transaction(PAY, 1000, 3), _transaction(FOOD, 200, 1), _transaction(BUS, 100, 3), _transaction(FOOD, 1, 9)]

    total = totals(rows)
    assert (total.income, total.expense, total.net) == (1000, 301, 699)
    assert cumulative_net(rows) == {date(2027, 1, 1): -200, date(2027, 1, 3): 700, date(2027, 1, 9): 699}
    assert [(e.category_id, e.amount, e.percent) for e in expense_by_category(rows)] == [
        (FOOD.id, 201, 67),
        (BUS.id, 100, 33),
    ]
    assert [t.date.day for t in newest_first(rows)] == [9, 3, 3, 1]
    assert expense_by_category([rows[0]]) == []


def test_months_and_days_in_the_users_zone() -> None:
    late = datetime(2027, 1, 31, 15, 30, tzinfo=UTC)

    assert local_today(late, "Asia/Seoul") == date(2027, 2, 1)
    assert next_midnight(date(2027, 2, 1), "Asia/Seoul") == datetime(2027, 2, 1, 15, 0, tzinfo=UTC)
    assert (str(Month(2027, 1).shift(-1)), str(Month(2027, 12).shift(1))) == ("2026-12", "2028-01")
    assert Month.parse("2028-02").last == date(2028, 2, 29)
    labels = [days_left_label(date(2027, 1, d), TODAY) for d in (4, 5, 6, 8)]
    assert labels == ["곧 기록돼요", "오늘", "내일", "3일 뒤"]


def test_default_categories_have_stable_ids() -> None:
    first, second = default_categories("u1", NOW), default_categories("u1", NOW)

    assert [c.id for c in first] == [c.id for c in second]
    assert len({c.id for c in first}) == len(first) == 13
    assert {c.id for c in first}.isdisjoint(c.id for c in default_categories("u2", NOW))
