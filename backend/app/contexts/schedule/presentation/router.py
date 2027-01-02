"""Schedule endpoints (API-10 to API-28). Thin: parse, call the service, wrap in ApiResponse."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.contexts.schedule.application.dto import TodoInput
from app.contexts.schedule.application.service import ScheduleService
from app.contexts.schedule.dependencies import get_current_user, get_schedule_service
from app.contexts.schedule.presentation.schemas import (
    CalendarResponse,
    DeletedResponse,
    DueOptionResponse,
    DueOptionsResponse,
    EventDefaultsResponse,
    EventDetail,
    EventRequest,
    EventsViewResponse,
    TodaySummaryResponse,
    TodoCreateRequest,
    TodoDetail,
    TodoListResponse,
    TodoUpdateRequest,
)
from app.shared.auth import CurrentUser
from app.shared.response.api_response import ApiResponse

router = APIRouter(prefix="/schedule", tags=["schedule"])

MIN_CALENDAR_DATE, MAX_CALENDAR_DATE = date(2000, 1, 1), date(2100, 12, 31)

ServiceDep = Annotated[ScheduleService, Depends(get_schedule_service)]
UserDep = Annotated[CurrentUser, Depends(get_current_user)]


def _todo_input(body: TodoCreateRequest) -> TodoInput:
    return TodoInput(title=body.title, due_preset=body.preset(), due_date=body.due_date, memo=body.memo)


# today ---------------------------------------------------------------------------------------


@router.get("/today", response_model=ApiResponse[TodaySummaryResponse])
async def today_summary(user: UserDep, service: ServiceDep) -> ApiResponse[TodaySummaryResponse]:
    """API-10. The dashboard's today area."""
    return ApiResponse.success(TodaySummaryResponse.from_dto(await service.today_summary(user)))


# events --------------------------------------------------------------------------------------


@router.get("/events", response_model=ApiResponse[EventsViewResponse])
async def list_events(
    user: UserDep,
    service: ServiceDep,
    date: Annotated[date | None, Query(description="Defaults to the user's today")] = None,
    view: Literal["day", "week"] = "day",
) -> ApiResponse[EventsViewResponse]:
    """API-11. One day, or the Monday-to-Sunday week containing ``date``."""
    return ApiResponse.success(EventsViewResponse.from_dto(await service.events_view(user, date, view)))


@router.get("/calendar", response_model=ApiResponse[CalendarResponse])
async def month_calendar(
    user: UserDep,
    service: ServiceDep,
    date: Annotated[
        date | None, Query(ge=MIN_CALENDAR_DATE, le=MAX_CALENDAR_DATE, description="Defaults to the user's today")
    ] = None,
) -> ApiResponse[CalendarResponse]:
    """API-18. The month containing ``date``, with the number of events on each day."""
    return ApiResponse.success(CalendarResponse.from_dto(await service.calendar(user, date)))


@router.get("/events/defaults", response_model=ApiResponse[EventDefaultsResponse])
async def event_defaults(
    user: UserDep, service: ServiceDep, date: date | None = None
) -> ApiResponse[EventDefaultsResponse]:
    """API-17. Prefill for the new-event screen."""
    return ApiResponse.success(EventDefaultsResponse.from_dto(service.event_defaults(user, date)))


@router.post("/events", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[EventDetail])
async def create_event(body: EventRequest, user: UserDep, service: ServiceDep) -> ApiResponse[EventDetail]:
    """API-12."""
    created = await service.create_event(user, body.to_draft())
    return ApiResponse.success(EventDetail.from_dto(created), status=status.HTTP_201_CREATED)


@router.get("/events/{event_id}", response_model=ApiResponse[EventDetail])
async def get_event(event_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[EventDetail]:
    """API-13."""
    return ApiResponse.success(EventDetail.from_dto(await service.get_event(user, event_id)))


@router.put("/events/{event_id}", response_model=ApiResponse[EventDetail])
async def update_event(
    event_id: str, body: EventRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[EventDetail]:
    """API-14. The whole body, like create."""
    return ApiResponse.success(EventDetail.from_dto(await service.update_event(user, event_id, body.to_draft())))


@router.delete("/events/{event_id}", response_model=ApiResponse[DeletedResponse])
async def delete_event(event_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[DeletedResponse]:
    """API-15. Soft delete; restorable for 10 minutes."""
    return ApiResponse.success(DeletedResponse.from_dto(await service.delete_event(user, event_id)))


@router.post("/events/{event_id}/restore", response_model=ApiResponse[EventDetail])
async def restore_event(event_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[EventDetail]:
    """API-16. 409 SCHEDULE_009 after 10 minutes."""
    return ApiResponse.success(EventDetail.from_dto(await service.restore_event(user, event_id)))


# todos ---------------------------------------------------------------------------------------


@router.get("/todos", response_model=ApiResponse[TodoListResponse])
async def list_todos(
    user: UserDep,
    service: ServiceDep,
    status: Literal["open", "done"] = "open",
    cursor: str | None = None,
    limit: Annotated[int, Query(ge=1, description="Default 30; above 100 is reduced to 100")] = 30,
) -> ApiResponse[TodoListResponse]:
    """API-20. Keyset pages: pass ``next_cursor`` back as ``cursor``."""
    return ApiResponse.success(TodoListResponse.from_dto(await service.list_todos(user, status, cursor, limit)))


@router.get("/todos/due-options", response_model=ApiResponse[DueOptionsResponse])
async def todo_due_options(user: UserDep, service: ServiceDep) -> ApiResponse[DueOptionsResponse]:
    """API-28. The due-date choices for the new-todo screen."""
    options = [DueOptionResponse.from_domain(o) for o in service.due_options(user)]
    return ApiResponse.success(DueOptionsResponse(options=options))


@router.post("/todos", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[TodoDetail])
async def create_todo(body: TodoCreateRequest, user: UserDep, service: ServiceDep) -> ApiResponse[TodoDetail]:
    """API-21."""
    created = await service.create_todo(user, _todo_input(body))
    return ApiResponse.success(TodoDetail.from_dto(created), status=status.HTTP_201_CREATED)


@router.get("/todos/{todo_id}", response_model=ApiResponse[TodoDetail])
async def get_todo(todo_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[TodoDetail]:
    """API-22. Everything the edit screen needs, including the due-date choices."""
    return ApiResponse.success(TodoDetail.from_dto(await service.get_todo(user, todo_id)))


@router.put("/todos/{todo_id}", response_model=ApiResponse[TodoDetail])
async def update_todo(
    todo_id: str, body: TodoUpdateRequest, user: UserDep, service: ServiceDep
) -> ApiResponse[TodoDetail]:
    """API-23. ``due_preset: keep`` (the default) leaves the due date as stored."""
    return ApiResponse.success(TodoDetail.from_dto(await service.update_todo(user, todo_id, _todo_input(body))))


@router.delete("/todos/{todo_id}", response_model=ApiResponse[DeletedResponse])
async def delete_todo(todo_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[DeletedResponse]:
    """API-24."""
    return ApiResponse.success(DeletedResponse.from_dto(await service.delete_todo(user, todo_id)))


@router.post("/todos/{todo_id}/restore", response_model=ApiResponse[TodoDetail])
async def restore_todo(todo_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[TodoDetail]:
    """API-25."""
    return ApiResponse.success(TodoDetail.from_dto(await service.restore_todo(user, todo_id)))


@router.post("/todos/{todo_id}/complete", response_model=ApiResponse[TodoDetail])
async def complete_todo(todo_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[TodoDetail]:
    """API-26. Idempotent."""
    return ApiResponse.success(TodoDetail.from_dto(await service.complete_todo(user, todo_id)))


@router.post("/todos/{todo_id}/reopen", response_model=ApiResponse[TodoDetail])
async def reopen_todo(todo_id: str, user: UserDep, service: ServiceDep) -> ApiResponse[TodoDetail]:
    """API-27. Idempotent."""
    return ApiResponse.success(TodoDetail.from_dto(await service.reopen_todo(user, todo_id)))
