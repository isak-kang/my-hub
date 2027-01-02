"""What the use cases return: immutable snapshots, so callers never hold the aggregate itself."""

from dataclasses import dataclass
from typing import Self

from app.contexts.schedule.domain.schedule import Schedule


@dataclass(frozen=True)
class ScheduleDTO:
    id: str
    name: str

    @classmethod
    def from_domain(cls, schedule: Schedule) -> Self:
        return cls(id=schedule.id, name=schedule.name)
