"""Repository ports. Implementations live in infrastructure/ and are injected by dependencies.py."""

from abc import ABC, abstractmethod
from datetime import datetime

from app.contexts.identity.domain.login import LoginState
from app.contexts.identity.domain.user import User


class UserRepository(ABC):
    @abstractmethod
    async def get(self, user_id: str) -> User | None: ...

    @abstractmethod
    async def get_by_google_sub(self, google_sub: str) -> User | None: ...

    @abstractmethod
    async def add(self, user: User) -> None: ...

    @abstractmethod
    async def update(self, user: User) -> None: ...


class LoginStateRepository(ABC):
    @abstractmethod
    async def add(self, login_state: LoginState) -> None: ...

    @abstractmethod
    async def take(self, state: str) -> LoginState | None:
        """Return the login and delete it, so a state works once."""

    @abstractmethod
    async def delete_expired(self, now: datetime) -> None: ...
