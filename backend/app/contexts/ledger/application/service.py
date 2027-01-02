"""Ledger use cases: month view, transactions, categories, subscriptions (docs/backend/api.md API-30 to API-58)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.contexts.ledger.application.dto import (
    CategoryDTO,
    CategoryExpenseDTO,
    DayDTO,
    DeletedDTO,
    MonthDTO,
    SubscriptionDefaultsDTO,
    SubscriptionDTO,
    SubscriptionFormDTO,
    SubscriptionInput,
    SubscriptionListDTO,
    SummaryDTO,
    TransactionDefaultsDTO,
    TransactionDTO,
    TransactionFormDTO,
    TransactionInput,
)
from app.contexts.ledger.application.recording import record_due
from app.contexts.ledger.domain.calendar import Month, days_left_label, local_today, next_midnight
from app.contexts.ledger.domain.category import Category, default_categories
from app.contexts.ledger.domain.common import Kind, restorable_until
from app.contexts.ledger.domain.errors import LedgerError, LedgerErrorCode
from app.contexts.ledger.domain.monthly import cumulative_net, expense_by_category, newest_first, totals
from app.contexts.ledger.domain.ports import Clock
from app.contexts.ledger.domain.repository import CategoryRepository, SubscriptionRepository, TransactionRepository
from app.contexts.ledger.domain.subscription import Cycle, Subscription, SubscriptionDraft, sort_subscriptions
from app.contexts.ledger.domain.transaction import Transaction, TransactionDraft
from app.shared.auth import CurrentUser

UPCOMING_DAYS = 7
SAVE_ATTEMPTS = 3
RECORDING_CHECK = timedelta(minutes=1)


@dataclass(frozen=True)
class Moment:
    now: datetime
    today: date
    midnight: datetime

    def refresh_at(self, subscriptions: list[Subscription]) -> datetime:
        """The next midnight, or soon when the job still has something to record today."""
        waiting = any(s.is_due(self.today) for s in subscriptions)
        return min(self.midnight, self.now + RECORDING_CHECK) if waiting else self.midnight


class LedgerService:
    def __init__(
        self,
        categories: CategoryRepository,
        transactions: TransactionRepository,
        subscriptions: SubscriptionRepository,
        clock: Clock,
    ) -> None:
        self._categories = categories
        self._transactions = transactions
        self._subscriptions = subscriptions
        self._clock = clock

    def _moment(self, user: CurrentUser) -> Moment:
        now = self._clock.now()
        today = local_today(now, user.time_zone)
        return Moment(now, today, next_midnight(today, user.time_zone))

    # month -----------------------------------------------------------------------------------

    async def summary(self, user: CurrentUser) -> SummaryDTO:
        m = self._moment(user)
        month = Month.of(m.today)
        # Before the totals: a record made in between may show early, but is never missed until midnight.
        subscriptions = await self._subscriptions.list_all(user.user_id)
        total = totals(await self._transactions.list_between(user.user_id, month.first, month.last))
        until = m.today + timedelta(days=UPCOMING_DAYS)
        names = {c.id: c.name for c in await self._user_categories(user)}
        upcoming = [
            self._subscription_dto(s, names, m.today)
            for s in sort_subscriptions(subscriptions)
            if s.next_due_date is not None and s.next_due_date <= until
        ]
        return SummaryDTO(
            m.today,
            str(month),
            total.income,
            total.expense,
            total.net,
            upcoming,
            refresh_at=m.refresh_at(subscriptions),
        )

    async def month(self, user: CurrentUser, month: Month | None, category_id: str | None) -> MonthDTO:
        """Totals always cover the whole month; ``category_id`` narrows only the list of days."""
        m = self._moment(user)
        current = Month.of(m.today)
        shown = month or current
        categories = await self._user_categories(user)
        names = {c.id: c.name for c in categories}
        if category_id is not None and category_id not in names:
            raise LedgerError(LedgerErrorCode.CATEGORY_NOT_FOUND)
        subscriptions = await self._subscriptions.list_all(user.user_id)
        everything = await self._transactions.list_between(user.user_id, shown.first, shown.last)
        total = totals(everything)
        cumulative = cumulative_net(everything) if category_id is None else {}
        by_day: dict[date, list[TransactionDTO]] = {}
        for t in newest_first(everything):
            if category_id in (None, t.category_id):
                by_day.setdefault(t.date, []).append(_transaction_dto(t, names))
        return MonthDTO(
            month=str(shown),
            is_current=shown == current,
            prev_month=str(shown.shift(-1)),
            next_month=str(shown.shift(1)),
            income=total.income,
            expense=total.expense,
            net=total.net,
            category_expenses=[
                CategoryExpenseDTO(e.category_id, names[e.category_id], e.amount, e.percent)
                for e in expense_by_category(everything)
            ],
            category_id=category_id,
            categories=_category_dtos(categories),
            days=[DayDTO(day, day == m.today, cumulative.get(day), items) for day, items in by_day.items()],
            refresh_at=m.refresh_at(subscriptions),
        )

    # transactions ----------------------------------------------------------------------------

    async def transaction_defaults(self, user: CurrentUser, month: Month | None) -> TransactionDefaultsDTO:
        """Today, or the 1st when the user is looking at another month."""
        today = self._moment(user).today
        day = today if month is None or month == Month.of(today) else month.first
        return TransactionDefaultsDTO(Kind.EXPENSE, day, _category_dtos(await self._user_categories(user)))

    async def create_transaction(self, user: CurrentUser, data: TransactionInput) -> TransactionDTO:
        category = await self._category(user, data.category_id)
        transaction = Transaction.create(user.user_id, _transaction_draft(data), category, self._clock.now())
        await self._transactions.add(transaction)
        return await self._with_names(user, transaction)

    async def get_transaction(self, user: CurrentUser, transaction_id: str) -> TransactionFormDTO:
        transaction = await self._transaction(user, transaction_id)
        categories = await self._user_categories(user)
        names = {c.id: c.name for c in categories}
        return TransactionFormDTO(_transaction_dto(transaction, names), _category_dtos(categories))

    async def update_transaction(
        self, user: CurrentUser, transaction_id: str, data: TransactionInput
    ) -> TransactionDTO:
        transaction = await self._transaction(user, transaction_id)
        category = await self._category(user, data.category_id)
        transaction.edit(_transaction_draft(data), category, self._clock.now())
        if not await self._transactions.update(transaction):
            raise LedgerError(LedgerErrorCode.TRANSACTION_NOT_FOUND)
        return await self._with_names(user, transaction)

    async def delete_transaction(self, user: CurrentUser, transaction_id: str) -> DeletedDTO:
        now = self._clock.now()
        transaction = await self._transaction(user, transaction_id)
        transaction.delete(now)
        await self._transactions.set_deleted(transaction)
        return DeletedDTO(transaction.id, restorable_until(now))

    async def restore_transaction(self, user: CurrentUser, transaction_id: str) -> TransactionDTO:
        transaction = await self._transactions.get_including_deleted(user.user_id, transaction_id)
        if transaction is None:
            raise LedgerError(LedgerErrorCode.TRANSACTION_NOT_FOUND)
        if transaction.deleted_at is not None:
            transaction.restore(self._clock.now())
            await self._transactions.set_deleted(transaction)
        return await self._with_names(user, transaction)

    async def _transaction(self, user: CurrentUser, transaction_id: str) -> Transaction:
        transaction = await self._transactions.get(user.user_id, transaction_id)
        if transaction is None:
            raise LedgerError(LedgerErrorCode.TRANSACTION_NOT_FOUND)
        return transaction

    async def _with_names(self, user: CurrentUser, transaction: Transaction) -> TransactionDTO:
        return _transaction_dto(transaction, {c.id: c.name for c in await self._user_categories(user)})

    # categories ------------------------------------------------------------------------------

    async def list_categories(self, user: CurrentUser) -> list[CategoryDTO]:
        return _category_dtos(await self._user_categories(user))

    async def create_category(self, user: CurrentUser, kind: Kind, name: str) -> CategoryDTO:
        same_kind = [c for c in await self._user_categories(user) if c.kind is kind]
        position = max((c.position for c in same_kind), default=-1) + 1
        category = Category.create(user.user_id, kind, name, position, self._clock.now())
        if not await self._categories.add(category):
            raise LedgerError(LedgerErrorCode.CATEGORY_NAME_TAKEN)
        return CategoryDTO(category.id, category.kind, category.name)

    async def rename_category(self, user: CurrentUser, category_id: str, name: str) -> CategoryDTO:
        category = await self._categories.get(user.user_id, category_id)
        if category is None:
            raise LedgerError(LedgerErrorCode.CATEGORY_NOT_FOUND)
        category.rename(name, self._clock.now())
        if not await self._categories.update(category):
            raise LedgerError(LedgerErrorCode.CATEGORY_NAME_TAKEN)
        return CategoryDTO(category.id, category.kind, category.name)

    async def _user_categories(self, user: CurrentUser) -> list[Category]:
        """Creates the default categories the first time."""
        found = await self._categories.list_all(user.user_id)
        if not found:
            await self._categories.add_missing(default_categories(user.user_id, self._clock.now()))
            found = await self._categories.list_all(user.user_id)
        return sorted(found, key=Category.sort_key)

    async def _category(self, user: CurrentUser, category_id: str | None) -> Category | None:
        return await self._categories.get(user.user_id, category_id) if category_id else None

    # subscriptions ---------------------------------------------------------------------------

    async def list_subscriptions(self, user: CurrentUser) -> SubscriptionListDTO:
        m = self._moment(user)
        names = {c.id: c.name for c in await self._user_categories(user)}
        found = sort_subscriptions(await self._subscriptions.list_all(user.user_id))
        return SubscriptionListDTO([self._subscription_dto(s, names, m.today) for s in found], m.refresh_at(found))

    async def subscription_defaults(self, user: CurrentUser) -> SubscriptionDefaultsDTO:
        today = self._moment(user).today
        expenses = [c for c in await self._user_categories(user) if c.kind is Kind.EXPENSE]
        return SubscriptionDefaultsDTO(Cycle.MONTHLY, today.month, today.day, _category_dtos(expenses))

    async def create_subscription(self, user: CurrentUser, data: SubscriptionInput) -> SubscriptionDTO:
        m = self._moment(user)
        category = await self._category(user, data.category_id)
        subscription = Subscription.create(user.user_id, _subscription_draft(data), category, m.today, m.now)
        await self._subscriptions.add(subscription)
        await record_due(self._subscriptions, subscription, m.today, m.now)
        return (await self.get_subscription(user, subscription.id)).subscription

    async def get_subscription(self, user: CurrentUser, subscription_id: str) -> SubscriptionFormDTO:
        subscription = await self._subscription(user, subscription_id)
        categories = await self._user_categories(user)
        names = {c.id: c.name for c in categories}
        return SubscriptionFormDTO(
            self._subscription_dto(subscription, names, self._moment(user).today),
            _category_dtos([c for c in categories if c.kind is Kind.EXPENSE]),
        )

    async def update_subscription(
        self, user: CurrentUser, subscription_id: str, data: SubscriptionInput
    ) -> SubscriptionDTO:
        m = self._moment(user)
        category = await self._category(user, data.category_id)
        draft = _subscription_draft(data)
        await self._change(user, subscription_id, m, lambda s: s.edit(draft, category, m.today, m.now))
        return (await self.get_subscription(user, subscription_id)).subscription

    async def pause_subscription(self, user: CurrentUser, subscription_id: str) -> SubscriptionDTO:
        m = self._moment(user)
        await self._change(user, subscription_id, m, lambda s: s.pause(m.now))
        return (await self.get_subscription(user, subscription_id)).subscription

    async def resume_subscription(self, user: CurrentUser, subscription_id: str) -> SubscriptionDTO:
        m = self._moment(user)
        await self._change(user, subscription_id, m, lambda s: s.resume(m.today, m.now))
        return (await self.get_subscription(user, subscription_id)).subscription

    async def delete_subscription(self, user: CurrentUser, subscription_id: str) -> DeletedDTO:
        m = self._moment(user)
        await self._change(user, subscription_id, m, lambda s: s.delete(m.now))
        return DeletedDTO(subscription_id, restorable_until(m.now))

    async def restore_subscription(self, user: CurrentUser, subscription_id: str) -> SubscriptionDTO:
        m = self._moment(user)
        await self._change(user, subscription_id, m, lambda s: s.restore(m.now), including_deleted=True)
        return (await self.get_subscription(user, subscription_id)).subscription

    async def _change(
        self,
        user: CurrentUser,
        subscription_id: str,
        m: Moment,
        change: Callable[[Subscription], None],
        *,
        including_deleted: bool = False,
    ) -> None:
        """Records what was due under the old values, changes, then records what the change made due.

        Starts over from a fresh read when the recording job or another device saved in between.
        """
        for _ in range(SAVE_ATTEMPTS):
            subscription = await self._subscription(user, subscription_id, including_deleted=including_deleted)
            if not await record_due(self._subscriptions, subscription, m.today, m.now):
                continue
            change(subscription)
            if await self._subscriptions.update(subscription):
                # If this loses a race, the other writer or the next job run records it.
                await record_due(self._subscriptions, subscription, m.today, m.now)
                return
        raise LedgerError(LedgerErrorCode.SUBSCRIPTION_CHANGED)

    async def _subscription(
        self, user: CurrentUser, subscription_id: str, *, including_deleted: bool = False
    ) -> Subscription:
        read = self._subscriptions.get_including_deleted if including_deleted else self._subscriptions.get
        subscription = await read(user.user_id, subscription_id)
        if subscription is None:
            raise LedgerError(LedgerErrorCode.SUBSCRIPTION_NOT_FOUND)
        return subscription

    @staticmethod
    def _subscription_dto(s: Subscription, names: dict[str, str], today: date) -> SubscriptionDTO:
        return SubscriptionDTO(
            id=s.id,
            name=s.name,
            amount=s.amount,
            category_id=s.category_id,
            category_name=names[s.category_id],
            cycle=s.cycle,
            billing_month=s.billing_month,
            billing_day=s.billing_day,
            is_paused=s.is_paused,
            next_due_date=s.next_due_date,
            due_label=days_left_label(s.next_due_date, today) if s.next_due_date else None,
        )


def _transaction_draft(data: TransactionInput) -> TransactionDraft:
    return TransactionDraft(data.kind, data.amount, data.date, data.memo)


def _subscription_draft(data: SubscriptionInput) -> SubscriptionDraft:
    return SubscriptionDraft(data.name, data.amount, data.cycle, data.billing_month, data.billing_day)


def _transaction_dto(t: Transaction, names: dict[str, str]) -> TransactionDTO:
    return TransactionDTO(
        id=t.id,
        kind=t.kind,
        amount=t.amount,
        category_id=t.category_id,
        category_name=names[t.category_id],
        date=t.date,
        memo=t.memo,
        is_automatic=t.subscription_id is not None,
    )


def _category_dtos(categories: list[Category]) -> list[CategoryDTO]:
    return [CategoryDTO(c.id, c.kind, c.name) for c in categories]
