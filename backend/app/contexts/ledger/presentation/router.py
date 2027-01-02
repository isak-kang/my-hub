"""Ledger endpoints (API-30 to API-58). Thin: parse, call the service, wrap in ApiResponse."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.contexts.ledger.application.service import LedgerService
from app.contexts.ledger.dependencies import get_current_user, get_ledger_service
from app.contexts.ledger.domain.calendar import Month
from app.contexts.ledger.domain.common import Kind
from app.contexts.ledger.presentation.schemas import (
    CategoriesResponse,
    CategoryCreateRequest,
    CategoryResponse,
    CategoryUpdateRequest,
    LedgerDeletedResponse,
    LedgerSummaryResponse,
    MonthResponse,
    SubscriptionDefaultsResponse,
    SubscriptionFormResponse,
    SubscriptionListResponse,
    SubscriptionRequest,
    SubscriptionResponse,
    TransactionDefaultsResponse,
    TransactionFormResponse,
    TransactionRequest,
    TransactionResponse,
)
from app.shared.auth import CurrentUser
from app.shared.response.api_response import ApiResponse

router = APIRouter(prefix="/ledger", tags=["ledger"])

ServiceDep = Annotated[LedgerService, Depends(get_ledger_service)]
UserDep = Annotated[CurrentUser, Depends(get_current_user)]
MonthQuery = Annotated[
    str | None,
    Query(pattern=r"^(20\d\d|2100)-(0[1-9]|1[0-2])$", description="YYYY-MM. Defaults to the user's current month"),
]


def _month(value: str | None) -> Month | None:
    return Month.parse(value) if value else None


# month ---------------------------------------------------------------------------------------


@router.get("/summary", response_model=ApiResponse[LedgerSummaryResponse])
async def ledger_summary(user: UserDep, service: ServiceDep) -> ApiResponse[LedgerSummaryResponse]:
    """API-30. The dashboard's money area."""
    return ApiResponse.success(LedgerSummaryResponse.model_validate(await service.summary(user)))


@router.get("/month", response_model=ApiResponse[MonthResponse])
async def ledger_month(
    user: UserDep, service: ServiceDep, month: MonthQuery = None, category_id: str | None = None
) -> ApiResponse[MonthResponse]:
    """API-31. ``category_id`` narrows the days only; the totals stay those of the whole month."""
    return ApiResponse.success(MonthResponse.model_validate(await service.month(user, _month(month), category_id)))


# transactions --------------------------------------------------------------------------------


@router.get("/transactions/defaults", response_model=ApiResponse[TransactionDefaultsResponse])
async def transaction_defaults(
    user: UserDep, service: ServiceDep, month: MonthQuery = None
) -> ApiResponse[TransactionDefaultsResponse]:
    """API-32. Prefill for the new-record screen."""
    found = await service.transaction_defaults(user, _month(month))
    return ApiResponse.success(TransactionDefaultsResponse.model_validate(found))


@router.post("/transactions", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[TransactionResponse])
async def create_transaction(
    body: TransactionRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[TransactionResponse]:
    """API-33."""
    created = await service.create_transaction(user, body.to_input())
    return ApiResponse.success(TransactionResponse.model_validate(created), status=status.HTTP_201_CREATED)


@router.get("/transactions/{transaction_id}", response_model=ApiResponse[TransactionFormResponse])
async def get_transaction(
    transaction_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[TransactionFormResponse]:
    """API-34. Everything the edit screen needs."""
    return ApiResponse.success(
        TransactionFormResponse.model_validate(await service.get_transaction(user, transaction_id))
    )


@router.put("/transactions/{transaction_id}", response_model=ApiResponse[TransactionResponse])
async def update_transaction(
    transaction_id: str, body: TransactionRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[TransactionResponse]:
    """API-35. The whole body, like create."""
    updated = await service.update_transaction(user, transaction_id, body.to_input())
    return ApiResponse.success(TransactionResponse.model_validate(updated))


@router.delete("/transactions/{transaction_id}", response_model=ApiResponse[LedgerDeletedResponse])
async def delete_transaction(
    transaction_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[LedgerDeletedResponse]:
    """API-36. Soft delete; restorable for 10 minutes."""
    deleted = await service.delete_transaction(user, transaction_id)
    return ApiResponse.success(LedgerDeletedResponse.model_validate(deleted))


@router.post("/transactions/{transaction_id}/restore", response_model=ApiResponse[TransactionResponse])
async def restore_transaction(
    transaction_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[TransactionResponse]:
    """API-37. 409 LEDGER_007 after 10 minutes."""
    restored = await service.restore_transaction(user, transaction_id)
    return ApiResponse.success(TransactionResponse.model_validate(restored))


# categories ----------------------------------------------------------------------------------


@router.get("/categories", response_model=ApiResponse[CategoriesResponse])
async def list_categories(user: UserDep, service: ServiceDep) -> ApiResponse[CategoriesResponse]:
    """API-40. Expenses first. The first call creates the default categories."""
    found = [CategoryResponse.model_validate(c) for c in await service.list_categories(user)]
    return ApiResponse.success(CategoriesResponse(categories=found))


@router.post("/categories", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[CategoryResponse])
async def create_category(
    body: CategoryCreateRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[CategoryResponse]:
    """API-41."""
    created = await service.create_category(user, Kind(body.kind), body.name)
    return ApiResponse.success(CategoryResponse.model_validate(created), status=status.HTTP_201_CREATED)


@router.put("/categories/{category_id}", response_model=ApiResponse[CategoryResponse])
async def rename_category(
    category_id: str, body: CategoryUpdateRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[CategoryResponse]:
    """API-42. Only the name; a category never moves between expense and income."""
    return ApiResponse.success(
        CategoryResponse.model_validate(await service.rename_category(user, category_id, body.name))
    )


# subscriptions -------------------------------------------------------------------------------


@router.get("/subscriptions", response_model=ApiResponse[SubscriptionListResponse])
async def list_subscriptions(user: UserDep, service: ServiceDep) -> ApiResponse[SubscriptionListResponse]:
    """API-50. Next due first, paused ones last."""
    return ApiResponse.success(SubscriptionListResponse.model_validate(await service.list_subscriptions(user)))


@router.get("/subscriptions/defaults", response_model=ApiResponse[SubscriptionDefaultsResponse])
async def subscription_defaults(user: UserDep, service: ServiceDep) -> ApiResponse[SubscriptionDefaultsResponse]:
    """API-51. Prefill for the new-subscription screen."""
    return ApiResponse.success(SubscriptionDefaultsResponse.model_validate(await service.subscription_defaults(user)))


@router.post("/subscriptions", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[SubscriptionResponse])
async def create_subscription(
    body: SubscriptionRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[SubscriptionResponse]:
    """API-52. Due today means it is recorded right away."""
    created = await service.create_subscription(user, body.to_input())
    return ApiResponse.success(SubscriptionResponse.model_validate(created), status=status.HTTP_201_CREATED)


@router.get("/subscriptions/{subscription_id}", response_model=ApiResponse[SubscriptionFormResponse])
async def get_subscription(
    subscription_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[SubscriptionFormResponse]:
    """API-53. Everything the edit screen needs."""
    return ApiResponse.success(
        SubscriptionFormResponse.model_validate(await service.get_subscription(user, subscription_id))
    )


@router.put("/subscriptions/{subscription_id}", response_model=ApiResponse[SubscriptionResponse])
async def update_subscription(
    subscription_id: str, body: SubscriptionRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[SubscriptionResponse]:
    """API-54. Records already made stay as they are."""
    updated = await service.update_subscription(user, subscription_id, body.to_input())
    return ApiResponse.success(SubscriptionResponse.model_validate(updated))


@router.delete("/subscriptions/{subscription_id}", response_model=ApiResponse[LedgerDeletedResponse])
async def delete_subscription(
    subscription_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[LedgerDeletedResponse]:
    """API-55. Soft delete; restorable for 10 minutes."""
    deleted = await service.delete_subscription(user, subscription_id)
    return ApiResponse.success(LedgerDeletedResponse.model_validate(deleted))


@router.post("/subscriptions/{subscription_id}/restore", response_model=ApiResponse[SubscriptionResponse])
async def restore_subscription(
    subscription_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[SubscriptionResponse]:
    """API-56. 409 LEDGER_007 after 10 minutes."""
    restored = await service.restore_subscription(user, subscription_id)
    return ApiResponse.success(SubscriptionResponse.model_validate(restored))


@router.post("/subscriptions/{subscription_id}/pause", response_model=ApiResponse[SubscriptionResponse])
async def pause_subscription(
    subscription_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[SubscriptionResponse]:
    """API-57. Idempotent."""
    return ApiResponse.success(
        SubscriptionResponse.model_validate(await service.pause_subscription(user, subscription_id))
    )


@router.post("/subscriptions/{subscription_id}/resume", response_model=ApiResponse[SubscriptionResponse])
async def resume_subscription(
    subscription_id: str, user: UserDep, service: ServiceDep
) -> ApiResponse[SubscriptionResponse]:
    """API-58. Idempotent."""
    return ApiResponse.success(
        SubscriptionResponse.model_validate(await service.resume_subscription(user, subscription_id))
    )
