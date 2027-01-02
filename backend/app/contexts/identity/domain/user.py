"""User: a person who signed in with Google. Anyone with a Google account can sign up (FR-AUTH-07)."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Self
from uuid import uuid4

from app.shared.auth import DEFAULT_TIME_ZONE


class UserStatus(str, Enum):
    ACTIVE = "active"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class GoogleProfile:
    """What Google's verified ID token says about the person."""

    sub: str
    email: str
    email_verified: bool
    name: str
    picture_url: str | None


@dataclass
class User:
    id: str
    google_sub: str
    email: str
    name: str
    picture_url: str | None
    time_zone: str
    status: UserStatus
    created_at: datetime
    last_login_at: datetime

    @classmethod
    def sign_up(cls, profile: GoogleProfile, now: datetime) -> Self:
        return cls(
            id=str(uuid4()),
            google_sub=profile.sub,
            email=profile.email,
            name=_display_name(profile),
            picture_url=profile.picture_url,
            time_zone=DEFAULT_TIME_ZONE,
            status=UserStatus.ACTIVE,
            created_at=now,
            last_login_at=now,
        )

    @property
    def is_blocked(self) -> bool:
        return self.status is UserStatus.BLOCKED

    def record_login(self, profile: GoogleProfile, now: datetime) -> None:
        """Display fields follow Google on every login."""
        self.email = profile.email
        self.name = _display_name(profile)
        self.picture_url = profile.picture_url
        self.last_login_at = now


def _display_name(profile: GoogleProfile) -> str:
    name = profile.name.strip()
    return name or profile.email.split("@", 1)[0]
