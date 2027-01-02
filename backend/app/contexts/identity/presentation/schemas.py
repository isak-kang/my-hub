"""Response bodies. Field names and meanings: docs/backend/api.md (API-03, API-05)."""

from typing import Self

from pydantic import BaseModel

from app.contexts.identity.application.dto import LoginErrorDTO, UserDTO


class MeResponse(BaseModel):
    id: str
    email: str
    name: str
    picture_url: str | None
    time_zone: str

    @classmethod
    def from_dto(cls, dto: UserDTO) -> Self:
        return cls(id=dto.id, email=dto.email, name=dto.name, picture_url=dto.picture_url, time_zone=dto.time_zone)


class LoginErrorResponse(BaseModel):
    code: str
    message: str

    @classmethod
    def from_dto(cls, dto: LoginErrorDTO) -> Self:
        return cls(code=dto.code, message=dto.message)
