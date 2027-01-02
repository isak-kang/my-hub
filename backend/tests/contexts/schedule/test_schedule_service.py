import pytest

from app.contexts.schedule.application.service import ScheduleService
from app.contexts.schedule.domain.errors import ScheduleError
from app.contexts.schedule.infrastructure.in_memory_repository import InMemoryScheduleRepository


@pytest.fixture
def service() -> ScheduleService:
    return ScheduleService(InMemoryScheduleRepository())


@pytest.mark.unit
@pytest.mark.anyio
async def test_get_returns_what_create_saved(service: ScheduleService) -> None:
    created = await service.create_schedule("First")

    assert await service.get_schedule(created.id) == created


@pytest.mark.unit
@pytest.mark.anyio
async def test_get_unknown_id_raises_not_found(service: ScheduleService) -> None:
    with pytest.raises(ScheduleError) as error:
        await service.get_schedule("missing")

    assert (error.value.status_code, error.value.code) == (404, "SCHEDULE_001")


@pytest.mark.unit
@pytest.mark.anyio
async def test_list_returns_saved_items_in_order(service: ScheduleService) -> None:
    await service.create_schedule("A")
    await service.create_schedule("B")

    assert [item.name for item in await service.list_schedules()] == ["A", "B"]
