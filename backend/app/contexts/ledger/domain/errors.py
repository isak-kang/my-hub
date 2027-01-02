"""Error codes: (HTTP status, code unique in this context, message shown to the user). docs/backend/error-codes.md"""

from enum import Enum

from app.shared.exceptions.domain_error import DomainError


class LedgerErrorCode(Enum):
    TRANSACTION_NOT_FOUND = (404, "LEDGER_001", "기록을 찾을 수 없어요.")
    AMOUNT_REQUIRED = (400, "LEDGER_002", "금액을 1원 이상 입력해 주세요.")
    AMOUNT_TOO_LARGE = (400, "LEDGER_003", "금액은 100억 원까지 쓸 수 있어요.")
    CATEGORY_REQUIRED = (400, "LEDGER_004", "분류를 골라 주세요.")
    MEMO_TOO_LONG = (400, "LEDGER_005", "메모는 1,000자까지 쓸 수 있어요.")
    DATE_OUT_OF_RANGE = (400, "LEDGER_006", "날짜는 2000년부터 2100년까지 쓸 수 있어요.")
    RESTORE_EXPIRED = (409, "LEDGER_007", "되돌릴 수 있는 시간이 지났어요.")
    CATEGORY_NOT_FOUND = (404, "LEDGER_008", "분류를 찾을 수 없어요.")
    CATEGORY_NAME_REQUIRED = (400, "LEDGER_009", "분류 이름을 입력해 주세요.")
    CATEGORY_NAME_TOO_LONG = (400, "LEDGER_010", "분류 이름은 20자까지 쓸 수 있어요.")
    CATEGORY_NAME_TAKEN = (409, "LEDGER_011", "이미 있는 분류 이름이에요.")
    SUBSCRIPTION_NOT_FOUND = (404, "LEDGER_012", "정기 결제를 찾을 수 없어요.")
    SUBSCRIPTION_NAME_REQUIRED = (400, "LEDGER_013", "이름을 입력해 주세요.")
    SUBSCRIPTION_NAME_TOO_LONG = (400, "LEDGER_014", "이름은 50자까지 쓸 수 있어요.")
    BILLING_DAY_INVALID = (400, "LEDGER_015", "납부일은 1일부터 31일까지 고를 수 있어요.")
    BILLING_MONTH_INVALID = (400, "LEDGER_016", "납부하는 달을 골라 주세요.")
    SUBSCRIPTION_CHANGED = (409, "LEDGER_017", "방금 다른 곳에서 바뀌었어요. 다시 시도해 주세요.")


class LedgerError(DomainError):
    """Raise with one of the codes above; the shared handler turns it into the ApiResponse error envelope."""
