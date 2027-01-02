"""Error codes: (HTTP status, code unique in this context, default message)."""

from enum import Enum

from app.shared.exceptions.domain_error import DomainError


class ScheduleErrorCode(Enum):
    NOT_FOUND = (404, "SCHEDULE_001", "Schedule not found.")
    INVALID_NAME = (400, "SCHEDULE_002", "Schedule name must not be blank.")


class ScheduleError(DomainError):
    """Raise with one of the codes above; the shared handler turns it into the ApiResponse error envelope."""
