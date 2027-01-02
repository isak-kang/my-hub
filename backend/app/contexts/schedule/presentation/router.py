"""HTTP endpoints. Keep them thin: parse the request, call the service, wrap the result in ApiResponse."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.contexts.schedule.application.service import ScheduleService
from app.contexts.schedule.dependencies import get_schedule_service
from app.contexts.schedule.presentation.schemas import CreateScheduleRequest, ScheduleResponse
from app.shared.response.api_response import ApiResponse

router = APIRouter(prefix="/schedule", tags=["schedule"])

ScheduleServiceDep = Annotated[ScheduleService, Depends(get_schedule_service)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApiResponse[ScheduleResponse])
async def create_schedule(request: CreateScheduleRequest, service: ScheduleServiceDep) -> ApiResponse[ScheduleResponse]:
    created = await service.create_schedule(request.name)
    return ApiResponse.success(ScheduleResponse.from_dto(created), status=status.HTTP_201_CREATED)


@router.get("/{schedule_id}", response_model=ApiResponse[ScheduleResponse])
async def get_schedule(schedule_id: str, service: ScheduleServiceDep) -> ApiResponse[ScheduleResponse]:
    found = await service.get_schedule(schedule_id)
    return ApiResponse.success(ScheduleResponse.from_dto(found))


@router.get("", response_model=ApiResponse[list[ScheduleResponse]])
async def list_schedules(service: ScheduleServiceDep) -> ApiResponse[list[ScheduleResponse]]:
    dtos = await service.list_schedules()
    return ApiResponse.success([ScheduleResponse.from_dto(dto) for dto in dtos])
