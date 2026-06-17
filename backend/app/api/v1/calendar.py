from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.api.dependencies.services import get_calendar_service
from app.api.dependencies.auth import get_current_user
from app.application.services.calendar_service import CalendarService
from app.api.schemas.common import success_response
from app.domain.entities.user import User

router = APIRouter(prefix="/calendar", tags=["Calendar"])


class CreateEventRequest(BaseModel):
    summary: str
    start: datetime
    end: datetime
    attendees: Optional[list[str]] = None
    description: Optional[str] = None

class ScheduleInstructionRequest(BaseModel):
    instruction: str

class ExtractedEvent(BaseModel):
    summary: str = Field(description="The title or summary of the event")
    start_iso: str = Field(description="Start time in ISO format (e.g. 2026-06-18T10:00:00)")
    end_iso: str = Field(description="End time in ISO format (e.g. 2026-06-18T11:00:00)")
    description: Optional[str] = Field(None, description="Event description")
    attendees: Optional[list[str]] = Field(None, description="List of attendee email addresses")


@router.get("/events", summary="List upcoming calendar events")
async def list_events(
    request: Request,
    days_ahead: int = Query(7, ge=1, le=60),
    max_results: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    from datetime import timedelta
    now = datetime.utcnow()
    events = await calendar_service.list_events(
        current_user.id, current_user.tenant_id,
        time_min=now,
        time_max=now + timedelta(days=days_ahead),
        max_results=max_results,
    )
    return success_response(
        events,
        request_id=getattr(request.state, "correlation_id", ""),
        total=len(events), offset=0, limit=max_results,
    )


@router.post("/events", status_code=201, summary="Create a calendar event")
async def create_event(
    request: Request,
    body: CreateEventRequest,
    current_user: User = Depends(get_current_user),
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    event = await calendar_service.create_event(
        user_id=current_user.id,
        tenant_id=current_user.tenant_id,
        summary=body.summary,
        start=body.start,
        end=body.end,
        attendees=body.attendees,
        description=body.description,
    )
    return success_response(
        event,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.post("/schedule", status_code=201, summary="Schedule an event from natural language")
async def schedule_event(
    request: Request,
    body: ScheduleInstructionRequest,
    current_user: User = Depends(get_current_user),
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    from app.infrastructure.llm.llm_factory import get_chat_llm
    
    llm = get_chat_llm(streaming=False, temperature=0)
    structured_llm = llm.with_structured_output(ExtractedEvent)
    
    now = datetime.now().isoformat()
    prompt = f"Extract event details from the following instruction. The current time is {now}.\nInstruction: {body.instruction}"
    
    extracted = await structured_llm.ainvoke(prompt)
    
    event = await calendar_service.create_event(
        user_id=current_user.id,
        tenant_id=current_user.tenant_id,
        summary=extracted.summary,
        start=datetime.fromisoformat(extracted.start_iso),
        end=datetime.fromisoformat(extracted.end_iso),
        attendees=extracted.attendees,
        description=extracted.description,
    )
    
    return success_response(
        event,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.delete("/events/{event_id}", status_code=204, summary="Delete a calendar event")
async def delete_event(
    event_id: str,
    current_user: User = Depends(get_current_user),
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    await calendar_service.delete_event(current_user.id, current_user.tenant_id, event_id)


@router.get("/availability", summary="Check free/busy availability")
async def check_availability(
    request: Request,
    start: str = Query(..., description="ISO datetime start"),
    end: str = Query(..., description="ISO datetime end"),
    current_user: User = Depends(get_current_user),
    calendar_service: CalendarService = Depends(get_calendar_service),
):
    result = await calendar_service.check_availability(
        current_user.id, current_user.tenant_id,
        datetime.fromisoformat(start),
        datetime.fromisoformat(end),
    )
    return success_response(
        result,
        request_id=getattr(request.state, "correlation_id", ""),
    )
