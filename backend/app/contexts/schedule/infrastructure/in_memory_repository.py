"""Default repository: keeps data in memory, so the context runs and tests without a database."""

from copy import deepcopy

from app.contexts.schedule.domain.repository import ScheduleRepository
from app.contexts.schedule.domain.schedule import Schedule


class InMemoryScheduleRepository(ScheduleRepository):
    """Stores copies, like a real database: a change to a loaded object counts only after save()."""

    def __init__(self) -> None:
        self._items: dict[str, Schedule] = {}

    async def get(self, schedule_id: str) -> Schedule | None:
        return deepcopy(self._items.get(schedule_id))

    async def save(self, schedule: Schedule) -> None:
        self._items[schedule.id] = deepcopy(schedule)

    async def list_all(self) -> list[Schedule]:
        return deepcopy(list(self._items.values()))
