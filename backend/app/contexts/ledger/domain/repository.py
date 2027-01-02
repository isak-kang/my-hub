"""Repository ports. Every method takes ``user_id`` (or an aggregate carrying it) and filters by it (NFR-01),
except ``SubscriptionRepository.list_due``, which only the recording job uses (decision 0012).

Reads skip soft-deleted rows, except the ``*_including_deleted`` methods used by restore.
"""

from abc import ABC, abstractmethod
from datetime import date

from app.contexts.ledger.domain.category import Category
from app.contexts.ledger.domain.subscription import Subscription
from app.contexts.ledger.domain.transaction import Transaction


class CategoryRepository(ABC):
    @abstractmethod
    async def list_all(self, user_id: str) -> list[Category]:
        """Any order."""

    @abstractmethod
    async def get(self, user_id: str, category_id: str) -> Category | None: ...

    @abstractmethod
    async def add_missing(self, categories: list[Category]) -> None:
        """Adds each one unless its id or its (user, kind, name) already exists."""

    @abstractmethod
    async def add(self, category: Category) -> bool:
        """False when the user already has that name for that kind."""

    @abstractmethod
    async def update(self, category: Category) -> bool:
        """False when the user already has that name for that kind."""


class TransactionRepository(ABC):
    @abstractmethod
    async def add(self, transaction: Transaction) -> None: ...

    @abstractmethod
    async def update(self, transaction: Transaction) -> bool:
        """Saves everything but ``deleted_at``. False, changing nothing, when it was deleted meanwhile."""

    @abstractmethod
    async def set_deleted(self, transaction: Transaction) -> None:
        """Saves ``deleted_at`` only, so a delete or restore never undoes an edit."""

    @abstractmethod
    async def get(self, user_id: str, transaction_id: str) -> Transaction | None: ...

    @abstractmethod
    async def get_including_deleted(self, user_id: str, transaction_id: str) -> Transaction | None: ...

    @abstractmethod
    async def list_between(self, user_id: str, start: date, end: date) -> list[Transaction]:
        """Transactions with ``start <= date <= end``, any order."""


class SubscriptionRepository(ABC):
    @abstractmethod
    async def add(self, subscription: Subscription) -> None: ...

    @abstractmethod
    async def update(self, subscription: Subscription) -> bool:
        """Saves and raises ``version``. False, changing nothing, when the stored version is not the loaded one."""

    @abstractmethod
    async def record(self, subscription: Subscription, transaction: Transaction) -> bool:
        """``update`` and adding the expense in one DB transaction. An occurrence already recorded is not added."""

    @abstractmethod
    async def get(self, user_id: str, subscription_id: str) -> Subscription | None: ...

    @abstractmethod
    async def get_including_deleted(self, user_id: str, subscription_id: str) -> Subscription | None: ...

    @abstractmethod
    async def list_all(self, user_id: str) -> list[Subscription]:
        """Any order."""

    @abstractmethod
    async def list_due(self, until: date) -> list[Subscription]:
        """Every user's subscriptions with ``next_due_date <= until``. For the recording job only."""
