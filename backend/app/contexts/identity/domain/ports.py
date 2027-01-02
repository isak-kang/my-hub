"""Ports to the outside: the clock and Google. Implementations are picked in dependencies.py."""

from abc import ABC, abstractmethod
from datetime import datetime

from app.contexts.identity.domain.user import GoogleProfile


class Clock(ABC):
    @abstractmethod
    def now(self) -> datetime:
        """The current time, timezone-aware UTC."""


class GoogleAuthorization(ABC):
    @abstractmethod
    def authorization_url(self, *, state: str, nonce: str, code_verifier: str) -> str:
        """Google's sign-in page for this login, always showing the account chooser."""

    @abstractmethod
    async def fetch_profile(self, *, code: str, code_verifier: str, nonce: str) -> GoogleProfile:
        """Exchange the code and verify the ID token. Raises ``IdentityError(GOOGLE_UNAVAILABLE)`` on failure."""
