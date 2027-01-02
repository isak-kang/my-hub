import pytest

from app.contexts.schedule.domain.errors import ScheduleError
from app.contexts.schedule.domain.schedule import Schedule


@pytest.mark.unit
def test_create_assigns_an_id_and_trims_the_name() -> None:
    schedule = Schedule.create("  First  ")

    assert schedule.id
    assert schedule.name == "First"


@pytest.mark.unit
def test_create_rejects_a_blank_name() -> None:
    with pytest.raises(ScheduleError) as error:
        Schedule.create("   ")

    assert error.value.code == "SCHEDULE_002"


@pytest.mark.unit
def test_rename_keeps_the_name_valid() -> None:
    schedule = Schedule.create("Draft")

    with pytest.raises(ScheduleError):
        schedule.rename(" ")

    assert schedule.name == "Draft"
