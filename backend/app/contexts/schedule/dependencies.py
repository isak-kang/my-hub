"""Dependency wiring: the only module in this context that picks port implementations."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.contexts.schedule.application.service import ScheduleService
from app.contexts.schedule.domain.repository import ScheduleRepository
from app.contexts.schedule.infrastructure.in_memory_repository import InMemoryScheduleRepository


@lru_cache
def get_schedule_repository() -> ScheduleRepository:
    """One store per process, so every request sees the same data. Return a real repository here later."""
    return InMemoryScheduleRepository()


def get_schedule_service(
    repository: Annotated[ScheduleRepository, Depends(get_schedule_repository)],
) -> ScheduleService:
    return ScheduleService(repository)
