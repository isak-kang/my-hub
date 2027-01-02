"""Category: what a transaction was for. Belongs to expenses or to income, for good."""

from dataclasses import dataclass
from datetime import datetime
from typing import Self
from uuid import NAMESPACE_URL, uuid4, uuid5

from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.domain.errors import LedgerError, LedgerErrorCode

NAME_MAX = 20
DEFAULT_NAMES: dict[Kind, tuple[str, ...]] = {
    Kind.EXPENSE: (
        "식비",
        "카페·간식",
        "교통",
        "쇼핑",
        "주거·통신",
        "생활",
        "의료·건강",
        "문화·여가",
        "구독",
        "기타",
    ),
    Kind.INCOME: ("급여", "용돈", "기타"),
}


def valid_name(name: str) -> str:
    stripped = name.strip()
    if not stripped:
        raise LedgerError(LedgerErrorCode.CATEGORY_NAME_REQUIRED)
    if len(stripped) > NAME_MAX:
        raise LedgerError(LedgerErrorCode.CATEGORY_NAME_TOO_LONG)
    return stripped


@dataclass
class Category:
    id: str
    user_id: str
    kind: Kind
    name: str
    position: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(cls, user_id: str, kind: Kind, name: str, position: int, now: datetime) -> Self:
        return cls(str(uuid4()), user_id, kind, valid_name(name), position, now, now)

    def rename(self, name: str, now: datetime) -> None:
        self.name = valid_name(name)
        self.updated_at = now

    def sort_key(self) -> tuple[bool, int, datetime, str]:
        return (self.kind is Kind.INCOME, self.position, self.created_at, self.id)


def default_categories(user_id: str, now: datetime) -> list[Category]:
    """Ids come from the user and name, so two first requests at once create the same rows, not two sets."""
    return [
        Category(
            str(uuid5(NAMESPACE_URL, f"my-hub/category/{user_id}/{kind}/{name}")), user_id, kind, name, i, now, now
        )
        for kind, names in DEFAULT_NAMES.items()
        for i, name in enumerate(names)
    ]
