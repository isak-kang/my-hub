from datetime import UTC, date, datetime, timedelta

import pytest

from app.contexts.ledger.application.dto import SubscriptionInput, TransactionInput
from app.contexts.ledger.application.recording import SubscriptionRecorder
from app.contexts.ledger.application.service import LedgerService
from app.contexts.ledger.domain.calendar import Month
from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.errors import LedgerError, LedgerErrorCode
from app.contexts.ledger.domain.subscription import Cycle, Subscription
from app.contexts.ledger.domain.transaction import Transaction
from app.contexts.ledger.infrastructure.user_time_zones import PlatformUserTimeZones
from app.shared.auth import CurrentUser
from tests.fakes import (
    FakeUserAccessReader,
    FixedClock,
    InMemoryCategoryRepository,
    InMemorySubscriptionRepository,
    InMemoryTransactionRepository,
)

pytestmark = [pytest.mark.unit, pytest.mark.anyio]

USER = CurrentUser("u1")


class World:
    def __init__(self) -> None:
        self.clock = FixedClock(datetime(2027, 1, 5, 3, 0, tzinfo=UTC))
        self.categories = InMemoryCategoryRepository()
        self.transactions = InMemoryTransactionRepository()
        self.subscriptions = InMemorySubscriptionRepository(self.transactions)
        self.service = LedgerService(self.categories, self.transactions, self.subscriptions, self.clock)
        self.users = FakeUserAccessReader()
        self.users.put("u1")
        self.recorder = SubscriptionRecorder(self.subscriptions, PlatformUserTimeZones(self.users), self.clock)

    async def category(self, name: str = "식비") -> str:
        return next(c.id for c in await self.service.list_categories(USER) if c.name == name)

    async def subscribe(self, day: int, **changes: object) -> str:
        return (await self.service.create_subscription(USER, await self.input(day, **changes))).id

    async def input(self, day: int, **changes: object) -> SubscriptionInput:
        values: dict[str, object] = {
            "name": "음악",
            "amount": 10_900,
            "category_id": await self.category("구독"),
            "cycle": Cycle.MONTHLY,
            "billing_month": None,
            "billing_day": day,
        }
        return SubscriptionInput(**(values | changes))  # type: ignore[arg-type]

    def recorded(self) -> list[tuple[date, int]]:
        return sorted((t.date, t.amount) for t in self.transactions.rows.values())


@pytest.fixture
def world() -> World:
    return World()


async def test_due_today_is_recorded_at_once_and_only_once(world: World) -> None:
    subscription_id = await world.subscribe(5)
    await world.recorder.run()
    await world.recorder.run()

    found = (await world.service.get_subscription(USER, subscription_id)).subscription
    assert world.recorded() == [(date(2027, 1, 5), 10_900)]
    assert (found.next_due_date, found.due_label) == (date(2027, 2, 5), "31일 뒤")


async def test_missed_occurrences_are_all_recorded_after_downtime(world: World) -> None:
    await world.subscribe(31)
    world.clock.current = datetime(2027, 4, 10, tzinfo=UTC)
    await world.recorder.run()

    assert [day for day, _ in world.recorded()] == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)]


async def test_due_date_starts_at_the_users_midnight(world: World) -> None:
    await world.subscribe(6)
    world.clock.current = datetime(2027, 1, 5, 14, 59, tzinfo=UTC)
    await world.recorder.run()
    assert world.recorded() == []

    world.clock.current = datetime(2027, 1, 5, 15, 0, tzinfo=UTC)
    await world.recorder.run()
    assert world.recorded() == [(date(2027, 1, 6), 10_900)]


async def test_a_deleted_record_does_not_come_back(world: World) -> None:
    await world.subscribe(5)
    (record,) = world.transactions.rows.values()
    await world.service.delete_transaction(USER, record.id)
    stored = next(iter(world.subscriptions.rows.values()))
    stored.next_due_date = date(2027, 1, 5)
    await world.recorder.run()

    assert len(world.transactions.rows) == 1
    assert (await world.service.month(USER, None, None)).days == []


async def test_missed_occurrences_use_the_old_amount_when_edited(world: World) -> None:
    subscription_id = await world.subscribe(10)
    world.clock.current = datetime(2027, 2, 15, tzinfo=UTC)
    await world.service.update_subscription(USER, subscription_id, await world.input(20, amount=12_000))
    world.clock.current = datetime(2027, 3, 20, tzinfo=UTC)
    await world.recorder.run()

    assert world.recorded() == [
        (date(2027, 1, 10), 10_900),
        (date(2027, 2, 10), 10_900),
        (date(2027, 3, 20), 12_000),
    ]


async def test_pause_skips_and_resume_continues(world: World) -> None:
    subscription_id = await world.subscribe(10)
    paused = await world.service.pause_subscription(USER, subscription_id)
    assert paused.is_paused and paused.next_due_date is None and paused.due_label is None

    world.clock.current = datetime(2027, 3, 10, tzinfo=UTC)
    await world.recorder.run()
    assert world.recorded() == []
    resumed = await world.service.resume_subscription(USER, subscription_id)

    assert world.recorded() == [(date(2027, 3, 10), 10_900)]
    assert resumed.next_due_date == date(2027, 4, 10)


async def test_deleted_subscription_stops_and_can_be_restored(world: World) -> None:
    subscription_id = await world.subscribe(10)
    await world.service.delete_subscription(USER, subscription_id)
    assert (await world.service.list_subscriptions(USER)).subscriptions == []
    world.clock.current += timedelta(minutes=10)
    assert (await world.service.restore_subscription(USER, subscription_id)).next_due_date == date(2027, 1, 10)

    await world.service.delete_subscription(USER, subscription_id)
    world.clock.current += timedelta(days=30)
    await world.recorder.run()
    with pytest.raises(LedgerError) as error:
        await world.service.restore_subscription(USER, subscription_id)
    assert error.value.code == LedgerErrorCode.RESTORE_EXPIRED.value[1]
    assert world.recorded() == []


async def test_editing_while_the_job_runs_starts_over(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    subscription_id = await world.subscribe(10)
    save = world.subscriptions.update
    raced = False

    async def update(subscription: Subscription) -> bool:
        nonlocal raced
        if not raced:
            raced = True
            world.subscriptions.rows[subscription.id].version += 1
        return await save(subscription)

    monkeypatch.setattr(world.subscriptions, "update", update)
    updated = await world.service.update_subscription(USER, subscription_id, await world.input(12))
    assert raced and updated.next_due_date == date(2027, 1, 12)


async def test_gives_up_when_it_keeps_losing(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    subscription_id = await world.subscribe(10)

    async def refuse(*_: object) -> bool:
        return False

    monkeypatch.setattr(world.subscriptions, "update", refuse)
    with pytest.raises(LedgerError) as error:
        await world.service.pause_subscription(USER, subscription_id)
    assert error.value.code == LedgerErrorCode.SUBSCRIPTION_CHANGED.value[1]


async def test_one_failure_does_not_stop_the_others(
    world: World, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    await world.subscribe(10, name="비밀 이름")
    await world.subscribe(10, amount=5_000)
    world.clock.current = datetime(2027, 1, 11, tzinfo=UTC)
    record = world.subscriptions.record

    async def flaky(subscription: Subscription, transaction: Transaction) -> bool:
        if subscription.name == "비밀 이름":
            raise RuntimeError("비밀 이름")
        return await record(subscription, transaction)

    monkeypatch.setattr(world.subscriptions, "record", flaky)
    await world.recorder.run()

    assert world.recorded() == [(date(2027, 1, 10), 5_000)]
    assert "RuntimeError" in caplog.text and "비밀" not in caplog.text


async def test_unknown_users_are_skipped(world: World) -> None:
    await world.subscribe(10)
    world.users.users.clear()
    world.clock.current = datetime(2027, 1, 11, tzinfo=UTC)
    await world.recorder.run()
    assert world.recorded() == []


async def test_filter_narrows_days_but_not_totals(world: World) -> None:
    food, bus, pay = [await world.category(n) for n in ("식비", "교통", "급여")]
    for kind, amount, category, day in (
        (Kind.INCOME, 1000, pay, 1),
        (Kind.EXPENSE, 300, food, 2),
        (Kind.EXPENSE, 100, bus, 5),
    ):
        await world.service.create_transaction(USER, TransactionInput(kind, amount, category, date(2027, 1, day), None))

    whole = await world.service.month(USER, None, None)
    filtered = await world.service.month(USER, Month(2027, 1), food)

    assert (whole.month, whole.is_current, whole.net, whole.refresh_at.hour) == ("2027-01", True, 600, 15)
    assert [(d.date.day, d.is_today, d.cumulative_net) for d in whole.days] == [
        (5, True, 600),
        (2, False, 700),
        (1, False, 1000),
    ]
    assert (filtered.income, filtered.expense) == (1000, 400)
    assert [(d.date.day, d.cumulative_net, len(d.transactions)) for d in filtered.days] == [(2, None, 1)]
    with pytest.raises(LedgerError) as error:
        await world.service.month(USER, None, "nope")
    assert error.value.code == LedgerErrorCode.CATEGORY_NOT_FOUND.value[1]


async def test_summary_shows_the_next_seven_days(world: World) -> None:
    for day in (12, 13, 6):
        await world.subscribe(day, name=f"{day}일")
    await world.subscribe(5, name="오늘 것")
    summary = await world.service.summary(USER)

    assert [(s.name, s.due_label) for s in summary.upcoming] == [("6일", "내일"), ("12일", "7일 뒤")]
    assert (summary.month, summary.expense, summary.net) == ("2027-01", 10_900, -10_900)


async def test_a_late_edit_does_not_bring_back_a_deleted_record(world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    data = TransactionInput(Kind.EXPENSE, 100, await world.category(), date(2027, 1, 5), None)
    record = await world.service.create_transaction(USER, data)
    save = world.transactions.update

    async def deleted_first(transaction: Transaction) -> bool:
        await world.service.delete_transaction(USER, transaction.id)
        return await save(transaction)

    monkeypatch.setattr(world.transactions, "update", deleted_first)
    with pytest.raises(LedgerError) as error:
        await world.service.update_transaction(USER, record.id, data)
    assert error.value.code == LedgerErrorCode.TRANSACTION_NOT_FOUND.value[1]
    assert (await world.service.summary(USER)).expense == 0


async def test_screens_refresh_soon_while_a_record_is_waiting(world: World) -> None:
    await world.subscribe(6)
    midnight = world.clock.current = datetime(2027, 1, 5, 15, 0, tzinfo=UTC)

    async def refresh_times() -> set[datetime]:
        return {
            (await world.service.summary(USER)).refresh_at,
            (await world.service.month(USER, None, None)).refresh_at,
            (await world.service.list_subscriptions(USER)).refresh_at,
        }

    assert await refresh_times() == {midnight + timedelta(minutes=1)}
    await world.recorder.run()
    assert await refresh_times() == {midnight + timedelta(days=1)}
