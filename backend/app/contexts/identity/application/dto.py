"""Data handed to presentation. Presentation never sees domain objects."""

from dataclasses import dataclass
from typing import Self

from app.contexts.identity.domain.user import User


@dataclass(frozen=True)
class UserDTO:
    id: str
    email: str
    name: str
    picture_url: str | None
    time_zone: str

    @classmethod
    def from_domain(cls, user: User) -> Self:
        return cls(
            id=user.id,
            email=user.email,
            name=user.name,
            picture_url=user.picture_url,
            time_zone=user.time_zone,
        )


@dataclass(frozen=True)
class LoginStart:
    redirect_url: str
    browser_token: str
    """Goes into the short ``myhub_login`` cookie; only its hash is stored."""


@dataclass(frozen=True)
class LoginSuccess:
    session_token: str
    next_path: str


@dataclass(frozen=True)
class LoginErrorDTO:
    code: str
    message: str
