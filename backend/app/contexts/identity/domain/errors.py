"""Error codes: (HTTP status, code unique in this context, message shown to the user). docs/backend/error-codes.md"""

from enum import Enum

from app.shared.exceptions.domain_error import DomainError


class IdentityErrorCode(Enum):
    USER_BLOCKED = (403, "IDENTITY_001", "이용이 제한된 계정이에요.")
    LOGIN_FAILED = (400, "IDENTITY_002", "로그인하지 못했어요. 다시 시도해 주세요.")
    LOGIN_EXPIRED = (400, "IDENTITY_003", "로그인 시간이 지났어요. 다시 시도해 주세요.")
    GOOGLE_UNAVAILABLE = (502, "IDENTITY_004", "구글에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.")
    EMAIL_NOT_VERIFIED = (403, "IDENTITY_005", "구글에서 확인된 이메일로만 로그인할 수 있어요.")

    @property
    def code(self) -> str:
        return self.value[1]

    @property
    def message(self) -> str:
        return self.value[2]

    @classmethod
    def from_code(cls, code: str) -> "IdentityErrorCode":
        """Unknown codes read as LOGIN_FAILED, so a made-up URL can't show a made-up message."""
        for member in cls:
            if member.code == code:
                return member
        return cls.LOGIN_FAILED


class IdentityError(DomainError):
    """Raise with one of the codes above; the shared handler turns it into the ApiResponse error envelope."""

    def __init__(self, error_code: IdentityErrorCode, message: str | None = None) -> None:
        super().__init__(error_code, message)
        self.error_code = error_code
