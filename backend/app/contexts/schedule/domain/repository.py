"""Repository port: the storage operations the use cases need. Implementations live in infrastructure/."""

from abc import ABC, abstractmethod

from app.contexts.schedule.domain.schedule import Schedule


class ScheduleRepository(ABC):
    @abstractmethod
    async def get(self, schedule_id: str) -> Schedule | None:
        """Return the schedule with this id, or None."""

    @abstractmethod
    async def save(self, schedule: Schedule) -> None:
        """Insert or replace the schedule."""

    @abstractmethod
    async def list_all(self) -> list[Schedule]:
        """Return every schedule, oldest first."""
