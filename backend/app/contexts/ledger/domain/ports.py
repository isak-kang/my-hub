from abc import ABC, abstractmethod
from datetime import datetime


class Clock(ABC):
    @abstractmethod
    def now(self) -> datetime:
        """The current time, timezone-aware UTC."""


class UserTimeZones(ABC):
    """Lets the recording job know each user's "today" without a request."""

    @abstractmethod
    async def get(self, user_id: str) -> str | None: ...
