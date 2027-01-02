"""Error codes: (HTTP status, code unique in this context, message shown to the user). docs/backend/error-codes.md"""

from enum import Enum

from app.shared.exceptions.domain_error import DomainError


class ScheduleErrorCode(Enum):
    EVENT_NOT_FOUND = (404, "SCHEDULE_001", "일정을 찾을 수 없어요.")
    TITLE_REQUIRED = (400, "SCHEDULE_002", "제목을 입력해 주세요.")
    TITLE_TOO_LONG = (400, "SCHEDULE_003", "제목은 100자까지 쓸 수 있어요.")
    TIME_REQUIRED = (400, "SCHEDULE_004", "시작 시간과 끝 시간을 골라 주세요.")
    END_BEFORE_START = (400, "SCHEDULE_005", "끝 시간은 시작 시간보다 늦어야 해요. 시간을 다시 골라 주세요.")
    MEMO_TOO_LONG = (400, "SCHEDULE_006", "메모는 1,000자까지 쓸 수 있어요.")
    TODO_NOT_FOUND = (404, "SCHEDULE_007", "할 일을 찾을 수 없어요.")
    DUE_DATE_REQUIRED = (400, "SCHEDULE_008", "마감일을 골라 주세요.")
    RESTORE_EXPIRED = (409, "SCHEDULE_009", "되돌릴 수 있는 시간이 지났어요.")
    INVALID_CURSOR = (400, "SCHEDULE_010", "목록을 다시 불러와 주세요.")


class ScheduleError(DomainError):
    """Raise with one of the codes above; the shared handler turns it into the ApiResponse error envelope."""
