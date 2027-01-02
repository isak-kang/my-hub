"""PostgreSQL repositories (SQLAlchemy Core, async). See the ports for the ``user_id`` rule (NFR-01)."""

from collections.abc import Mapping
from datetime import date
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.contexts.ledger.domain.category import Category
from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.repository import CategoryRepository, SubscriptionRepository, TransactionRepository
from app.contexts.ledger.domain.subscription import Cycle, Subscription
from app.contexts.ledger.domain.transaction import Transaction
from app.contexts.ledger.infrastructure.tables import categories, subscriptions, transactions


def _values(table: sa.Table, aggregate: object) -> dict[str, Any]:
    return {column: getattr(aggregate, column) for column in table.c.keys()}


def _changes(table: sa.Table, aggregate: object) -> dict[str, Any]:
    fixed = ("id", "user_id", "created_at")
    return {column: value for column, value in _values(table, aggregate).items() if column not in fixed}


def _category(row: Mapping[str, Any]) -> Category:
    return Category(**{**row, "kind": Kind(row["kind"])})


def _transaction(row: Mapping[str, Any]) -> Transaction:
    return Transaction(**{**row, "kind": Kind(row["kind"])})


def _subscription(row: Mapping[str, Any]) -> Subscription:
    last_cycle = row["last_recorded_cycle"]
    return Subscription(
        **{**row, "cycle": Cycle(row["cycle"]), "last_recorded_cycle": Cycle(last_cycle) if last_cycle else None}
    )


class _SqlRepository:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def _rows(self, query: sa.Select[Any]) -> list[Mapping[str, Any]]:
        async with self._engine.connect() as conn:
            return [dict(row) for row in (await conn.execute(query)).mappings()]

    async def _one(self, table: sa.Table, user_id: str, row_id: str, *extra: Any) -> Mapping[str, Any] | None:
        rows = await self._rows(sa.select(table).where(table.c.user_id == user_id, table.c.id == row_id, *extra))
        return rows[0] if rows else None


class SqlCategoryRepository(_SqlRepository, CategoryRepository):
    async def list_all(self, user_id: str) -> list[Category]:
        return [_category(r) for r in await self._rows(sa.select(categories).where(categories.c.user_id == user_id))]

    async def get(self, user_id: str, category_id: str) -> Category | None:
        row = await self._one(categories, user_id, category_id)
        return _category(row) if row else None

    async def add_missing(self, items: list[Category]) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(
                insert(categories).values([_values(categories, c) for c in items]).on_conflict_do_nothing()
            )

    async def add(self, category: Category) -> bool:
        return await self._write(categories.insert().values(**_values(categories, category)))

    async def update(self, category: Category) -> bool:
        return await self._write(
            categories.update()
            .where(categories.c.id == category.id, categories.c.user_id == category.user_id)
            .values(**_changes(categories, category))
        )

    async def _write(self, statement: sa.Insert | sa.Update) -> bool:
        try:
            async with self._engine.begin() as conn:
                await conn.execute(statement)
        except IntegrityError as exc:
            if "uq_categories_user_id_kind_name" in str(exc.orig):
                return False
            raise
        return True


class SqlTransactionRepository(_SqlRepository, TransactionRepository):
    async def add(self, transaction: Transaction) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(transactions.insert().values(**_values(transactions, transaction)))

    async def update(self, transaction: Transaction) -> bool:
        changes = _changes(transactions, transaction)
        changes.pop("deleted_at")
        return await self._save(transaction, changes, transactions.c.deleted_at.is_(None))

    async def set_deleted(self, transaction: Transaction) -> None:
        await self._save(transaction, {"deleted_at": transaction.deleted_at})

    async def _save(self, transaction: Transaction, changes: dict[str, Any], *extra: Any) -> bool:
        async with self._engine.begin() as conn:
            result = await conn.execute(
                transactions.update()
                .where(transactions.c.id == transaction.id, transactions.c.user_id == transaction.user_id, *extra)
                .values(**changes)
            )
        return result.rowcount == 1

    async def get(self, user_id: str, transaction_id: str) -> Transaction | None:
        row = await self._one(transactions, user_id, transaction_id, transactions.c.deleted_at.is_(None))
        return _transaction(row) if row else None

    async def get_including_deleted(self, user_id: str, transaction_id: str) -> Transaction | None:
        row = await self._one(transactions, user_id, transaction_id)
        return _transaction(row) if row else None

    async def list_between(self, user_id: str, start: date, end: date) -> list[Transaction]:
        query = sa.select(transactions).where(
            transactions.c.user_id == user_id,
            transactions.c.deleted_at.is_(None),
            transactions.c.date >= start,
            transactions.c.date <= end,
        )
        return [_transaction(row) for row in await self._rows(query)]


class SqlSubscriptionRepository(_SqlRepository, SubscriptionRepository):
    async def add(self, subscription: Subscription) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(subscriptions.insert().values(**_values(subscriptions, subscription)))

    @staticmethod
    async def _save(conn: AsyncConnection, subscription: Subscription) -> bool:
        result = await conn.execute(
            subscriptions.update()
            .where(
                subscriptions.c.id == subscription.id,
                subscriptions.c.user_id == subscription.user_id,
                subscriptions.c.version == subscription.version,
            )
            .values(**{**_changes(subscriptions, subscription), "version": subscription.version + 1})
        )
        return result.rowcount == 1

    async def update(self, subscription: Subscription) -> bool:
        async with self._engine.begin() as conn:
            saved = await self._save(conn, subscription)
        if saved:
            subscription.version += 1
        return saved

    async def record(self, subscription: Subscription, transaction: Transaction) -> bool:
        async with self._engine.begin() as conn:
            saved = await self._save(conn, subscription)
            if saved:
                await conn.execute(
                    insert(transactions)
                    .values(**_values(transactions, transaction))
                    .on_conflict_do_nothing(index_elements=["subscription_id", "due_date"])
                )
        if saved:
            subscription.version += 1
        return saved

    async def get(self, user_id: str, subscription_id: str) -> Subscription | None:
        row = await self._one(subscriptions, user_id, subscription_id, subscriptions.c.deleted_at.is_(None))
        return _subscription(row) if row else None

    async def get_including_deleted(self, user_id: str, subscription_id: str) -> Subscription | None:
        row = await self._one(subscriptions, user_id, subscription_id)
        return _subscription(row) if row else None

    async def list_all(self, user_id: str) -> list[Subscription]:
        query = sa.select(subscriptions).where(subscriptions.c.user_id == user_id, subscriptions.c.deleted_at.is_(None))
        return [_subscription(row) for row in await self._rows(query)]

    async def list_due(self, until: date) -> list[Subscription]:
        query = sa.select(subscriptions).where(
            subscriptions.c.deleted_at.is_(None), subscriptions.c.next_due_date <= until
        )
        return [_subscription(row) for row in await self._rows(query)]
