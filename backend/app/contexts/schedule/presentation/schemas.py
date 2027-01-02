"""Request and response bodies. They check the shape of the request; business rules stay in the domain."""

from typing import Self

from pydantic import BaseModel, Field

from app.contexts.schedule.application.dto import ScheduleDTO


class CreateScheduleRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ScheduleResponse(BaseModel):
    id: str
    name: str

    @classmethod
    def from_dto(cls, dto: ScheduleDTO) -> Self:
        return cls(id=dto.id, name=dto.name)
