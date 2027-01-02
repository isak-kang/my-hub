"""Repository ports. Every method takes ``user_id`` and always filters by it (NFR-01).

Reads skip soft-deleted rows, except the ``*_including_deleted`` methods used by restore.
"""

from abc import ABC, abstractmethod
from datetime import date

from app.contexts.schedule.domain.cursor import DoneKey, OpenKey
from app.contexts.schedule.domain.event import Event
from app.contexts.schedule.domain.todo import Todo


class EventRepository(ABC):
    @abstractmethod
    async def add(self, event: Event) -> None: ...

    @abstractmethod
    async def update(self, event: Event) -> bool:
        """Saves everything but ``deleted_at``. False, changing nothing, when it was deleted meanwhile."""

    @abstractmethod
    async def set_deleted(self, event: Event) -> None:
        """Saves ``deleted_at`` only, so a delete or restore never undoes an edit."""

    @abstractmethod
    async def get(self, user_id: str, event_id: str) -> Event | None: ...

    @abstractmethod
    async def get_including_deleted(self, user_id: str, event_id: str) -> Event | None: ...

    @abstractmethod
    async def list_between(self, user_id: str, start: date, end: date) -> list[Event]:
        """Events with ``start <= date <= end``, any order."""

    @abstractmethod
    async def count_by_date(self, user_id: str, start: date, end: date) -> dict[date, int]:
        """How many events each day has. Days without events may be missing."""


class TodoRepository(ABC):
    @abstractmethod
    async def add(self, todo: Todo) -> None: ...

    @abstractmethod
    async def update(self, todo: Todo) -> bool:
        """Saves everything but ``deleted_at``. False, changing nothing, when it was deleted meanwhile."""

    @abstractmethod
    async def set_deleted(self, todo: Todo) -> None:
        """Saves ``deleted_at`` only, so a delete or restore never undoes an edit."""

    @abstractmethod
    async def get(self, user_id: str, todo_id: str) -> Todo | None: ...

    @abstractmethod
    async def get_including_deleted(self, user_id: str, todo_id: str) -> Todo | None: ...

    @abstractmethod
    async def list_open(self, user_id: str, after: OpenKey | None, limit: int) -> list[Todo]:
        """Open todos in ``(due_date ASC NULLS LAST, created_at, id)`` order, strictly after ``after``."""

    @abstractmethod
    async def list_done(self, user_id: str, after: DoneKey | None, limit: int) -> list[Todo]:
        """Done todos in ``(completed_at DESC, id DESC)`` order, strictly after ``after``."""

    @abstractmethod
    async def count_open(self, user_id: str) -> int: ...

    @abstractmethod
    async def list_open_due_by(self, user_id: str, today: date, limit: int) -> list[Todo]:
        """Open todos due on or before ``today`` or without a due date, in the open-list order."""

    @abstractmethod
    async def count_open_due_by(self, user_id: str, today: date) -> int: ...
