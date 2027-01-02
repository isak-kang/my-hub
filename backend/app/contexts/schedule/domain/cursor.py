"""Keyset cursors for the todo lists. Opaque to the FE; only this module reads them."""

import base64
import binascii
import json
from dataclasses import dataclass
from datetime import date, datetime

from app.contexts.schedule.domain.errors import ScheduleError, ScheduleErrorCode

DEFAULT_LIMIT = 30
MAX_LIMIT = 100


def clamp_limit(limit: int | None) -> int:
    if limit is None:
        return DEFAULT_LIMIT
    return max(1, min(limit, MAX_LIMIT))


@dataclass(frozen=True)
class OpenKey:
    """Position in the open list: (due_date ASC NULLS LAST, created_at, id)."""

    due_date: date | None
    created_at: datetime
    id: str


@dataclass(frozen=True)
class DoneKey:
    """Position in the done list: (completed_at DESC, id DESC)."""

    completed_at: datetime
    id: str


def encode_cursor(key: OpenKey | DoneKey) -> str:
    if isinstance(key, OpenKey):
        payload = {
            "s": "open",
            "d": key.due_date.isoformat() if key.due_date else None,
            "c": key.created_at.isoformat(),
            "i": key.id,
        }
    else:
        payload = {"s": "done", "c": key.completed_at.isoformat(), "i": key.id}
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_open_cursor(cursor: str) -> OpenKey:
    payload = _decode(cursor, "open")
    try:
        due = payload["d"]
        return OpenKey(
            due_date=date.fromisoformat(due) if due is not None else None,
            created_at=_aware(payload["c"]),
            id=str(payload["i"]),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise _invalid() from exc


def decode_done_cursor(cursor: str) -> DoneKey:
    payload = _decode(cursor, "done")
    try:
        return DoneKey(completed_at=_aware(payload["c"]), id=str(payload["i"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise _invalid() from exc


def _decode(cursor: str, status: str) -> dict[str, object]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        payload = json.loads(raw)
    except (binascii.Error, ValueError, UnicodeDecodeError) as exc:
        raise _invalid() from exc
    if not isinstance(payload, dict) or payload.get("s") != status:
        raise _invalid()
    return payload


def _aware(value: object) -> datetime:
    parsed = datetime.fromisoformat(str(value))
    if parsed.tzinfo is None:
        raise ValueError("cursor time without zone")
    return parsed


def _invalid() -> ScheduleError:
    return ScheduleError(ScheduleErrorCode.INVALID_CURSOR)
