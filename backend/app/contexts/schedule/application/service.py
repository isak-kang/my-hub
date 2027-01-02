"""Use cases. They depend on the repository port only; dependencies.py injects the implementation."""

from app.contexts.schedule.application.dto import ScheduleDTO
from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode
from app.contexts.schedule.domain.repository import ScheduleRepository
from app.contexts.schedule.domain.schedule import Schedule


class ScheduleService:
    def __init__(self, repository: ScheduleRepository) -> None:
        self._repository = repository

    async def create_schedule(self, name: str) -> ScheduleDTO:
        schedule = Schedule.create(name)
        await self._repository.save(schedule)
        return ScheduleDTO.from_domain(schedule)

    async def get_schedule(self, schedule_id: str) -> ScheduleDTO:
        schedule = await self._repository.get(schedule_id)
        if schedule is None:
            raise ScheduleError(ScheduleErrorCode.NOT_FOUND)
        return ScheduleDTO.from_domain(schedule)

    async def list_schedules(self) -> list[ScheduleDTO]:
        schedules = await self._repository.list_all()
        return [ScheduleDTO.from_domain(item) for item in schedules]
