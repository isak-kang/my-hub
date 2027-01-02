"""PostgreSQL repositories (SQLAlchemy Core, async). Every query filters by ``user_id`` (NFR-01)."""

from collections.abc import Mapping
from datetime import date
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from app.contexts.schedule.domain.cursor import DoneKey, OpenKey
from app.contexts.schedule.domain.event import Event
from app.contexts.schedule.domain.repository import EventRepository, TodoRepository
from app.contexts.schedule.domain.todo import Todo
from app.contexts.schedule.infrastructure.tables import events, todos


def _event(row: Mapping[str, Any]) -> Event:
    return Event(**{column: row[column] for column in events.c.keys()})


def _todo(row: Mapping[str, Any]) -> Todo:
    return Todo(**{column: row[column] for column in todos.c.keys()})


def _event_values(event: Event) -> dict[str, Any]:
    return {column: getattr(event, column) for column in events.c.keys()}


def _todo_values(todo: Todo) -> dict[str, Any]:
    return {column: getattr(todo, column) for column in todos.c.keys()}


class SqlEventRepository(EventRepository):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def add(self, event: Event) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(events.insert().values(**_event_values(event)))

    async def update(self, event: Event) -> bool:
        fixed = ("id", "user_id", "created_at", "deleted_at")
        changes = {column: value for column, value in _event_values(event).items() if column not in fixed}
        return await self._save(event, changes, events.c.deleted_at.is_(None))

    async def set_deleted(self, event: Event) -> None:
        await self._save(event, {"deleted_at": event.deleted_at})

    async def _save(self, event: Event, changes: dict[str, Any], *extra: sa.ColumnElement[bool]) -> bool:
        async with self._engine.begin() as conn:
            result = await conn.execute(
                events.update()
                .where(events.c.id == event.id, events.c.user_id == event.user_id, *extra)
                .values(**changes)
            )
        return result.rowcount == 1

    async def _one(self, user_id: str, event_id: str, *, include_deleted: bool) -> Event | None:
        query = sa.select(events).where(events.c.user_id == user_id, events.c.id == event_id)
        if not include_deleted:
            query = query.where(events.c.deleted_at.is_(None))
        async with self._engine.connect() as conn:
            row = (await conn.execute(query)).mappings().first()
        return _event(row) if row else None

    async def get(self, user_id: str, event_id: str) -> Event | None:
        return await self._one(user_id, event_id, include_deleted=False)

    async def get_including_deleted(self, user_id: str, event_id: str) -> Event | None:
        return await self._one(user_id, event_id, include_deleted=True)

    async def list_between(self, user_id: str, start: date, end: date) -> list[Event]:
        query = sa.select(events).where(
            events.c.user_id == user_id,
            events.c.deleted_at.is_(None),
            events.c.date >= start,
            events.c.date <= end,
        )
        async with self._engine.connect() as conn:
            rows = (await conn.execute(query)).mappings().all()
        return [_event(row) for row in rows]

    async def count_by_date(self, user_id: str, start: date, end: date) -> dict[date, int]:
        query = (
            sa.select(events.c.date, sa.func.count())
            .where(
                events.c.user_id == user_id,
                events.c.deleted_at.is_(None),
                events.c.date >= start,
                events.c.date <= end,
            )
            .group_by(events.c.date)
        )
        async with self._engine.connect() as conn:
            return {day: count for day, count in (await conn.execute(query)).all()}


class SqlTodoRepository(TodoRepository):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def add(self, todo: Todo) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(todos.insert().values(**_todo_values(todo)))

    async def update(self, todo: Todo) -> bool:
        fixed = ("id", "user_id", "created_at", "deleted_at")
        changes = {column: value for column, value in _todo_values(todo).items() if column not in fixed}
        return await self._save(todo, changes, todos.c.deleted_at.is_(None))

    async def set_deleted(self, todo: Todo) -> None:
        await self._save(todo, {"deleted_at": todo.deleted_at})

    async def _save(self, todo: Todo, changes: dict[str, Any], *extra: sa.ColumnElement[bool]) -> bool:
        async with self._engine.begin() as conn:
            result = await conn.execute(
                todos.update().where(todos.c.id == todo.id, todos.c.user_id == todo.user_id, *extra).values(**changes)
            )
        return result.rowcount == 1

    async def _one(self, user_id: str, todo_id: str, *, include_deleted: bool) -> Todo | None:
        query = sa.select(todos).where(todos.c.user_id == user_id, todos.c.id == todo_id)
        if not include_deleted:
            query = query.where(todos.c.deleted_at.is_(None))
        async with self._engine.connect() as conn:
            row = (await conn.execute(query)).mappings().first()
        return _todo(row) if row else None

    async def get(self, user_id: str, todo_id: str) -> Todo | None:
        return await self._one(user_id, todo_id, include_deleted=False)

    async def get_including_deleted(self, user_id: str, todo_id: str) -> Todo | None:
        return await self._one(user_id, todo_id, include_deleted=True)

    @staticmethod
    def _open_filter(user_id: str) -> list[sa.ColumnElement[bool]]:
        return [todos.c.user_id == user_id, todos.c.deleted_at.is_(None), todos.c.completed_at.is_(None)]

    @staticmethod
    def _open_order() -> list[sa.ColumnElement[Any]]:
        return [todos.c.due_date.asc().nulls_last(), todos.c.created_at.asc(), todos.c.id.asc()]

    async def _rows(self, query: sa.Select[Any]) -> list[Todo]:
        async with self._engine.connect() as conn:
            rows = (await conn.execute(query)).mappings().all()
        return [_todo(row) for row in rows]

    async def list_open(self, user_id: str, after: OpenKey | None, limit: int) -> list[Todo]:
        query = sa.select(todos).where(*self._open_filter(user_id))
        if after is not None:
            same_due_later = sa.tuple_(todos.c.created_at, todos.c.id) > sa.tuple_(
                sa.literal(after.created_at), sa.literal(after.id)
            )
            if after.due_date is None:
                query = query.where(todos.c.due_date.is_(None), same_due_later)
            else:
                query = query.where(
                    sa.or_(
                        todos.c.due_date > after.due_date,
                        sa.and_(todos.c.due_date == after.due_date, same_due_later),
                        todos.c.due_date.is_(None),
                    )
                )
        return await self._rows(query.order_by(*self._open_order()).limit(limit))

    async def list_done(self, user_id: str, after: DoneKey | None, limit: int) -> list[Todo]:
        query = sa.select(todos).where(
            todos.c.user_id == user_id, todos.c.deleted_at.is_(None), todos.c.completed_at.is_not(None)
        )
        if after is not None:
            query = query.where(
                sa.tuple_(todos.c.completed_at, todos.c.id)
                < sa.tuple_(sa.literal(after.completed_at), sa.literal(after.id))
            )
        return await self._rows(query.order_by(todos.c.completed_at.desc(), todos.c.id.desc()).limit(limit))

    async def _count(self, *conditions: sa.ColumnElement[bool]) -> int:
        async with self._engine.connect() as conn:
            return int(
                (await conn.execute(sa.select(sa.func.count()).select_from(todos).where(*conditions))).scalar_one()
            )

    async def count_open(self, user_id: str) -> int:
        return await self._count(*self._open_filter(user_id))

    @staticmethod
    def _due_by(today: date) -> sa.ColumnElement[bool]:
        return sa.or_(todos.c.due_date.is_(None), todos.c.due_date <= today)

    async def list_open_due_by(self, user_id: str, today: date, limit: int) -> list[Todo]:
        query = sa.select(todos).where(*self._open_filter(user_id), self._due_by(today))
        return await self._rows(query.order_by(*self._open_order()).limit(limit))

    async def count_open_due_by(self, user_id: str, today: date) -> int:
        return await self._count(*self._open_filter(user_id), self._due_by(today))
