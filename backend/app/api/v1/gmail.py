from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from typing import Optional

from app.api.dependencies.services import get_gmail_service
from app.api.dependencies.auth import get_current_user
from app.application.services.gmail_service import GmailService
from app.api.schemas.common import success_response
from app.domain.entities.user import User

router = APIRouter(prefix="/gmail", tags=["Gmail"])


class SendEmailRequest(BaseModel):
    to: str
    subject: str
    body: str
    thread_id: Optional[str] = None


class DraftEmailRequest(BaseModel):
    to: str
    subject: str
    body: str


@router.get("/inbox", summary="Fetch inbox summary")
async def get_inbox(
    request: Request,
    max_results: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service),
):
    emails = await gmail_service.get_inbox(current_user.id, current_user.tenant_id, max_results)
    return success_response(
        emails,
        request_id=getattr(request.state, "correlation_id", ""),
        total=len(emails), offset=0, limit=max_results,
    )


@router.get("/threads/{message_id}", summary="Get full email thread")
async def get_thread(
    request: Request,
    message_id: str,
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service),
):
    thread = await gmail_service.get_thread(current_user.id, current_user.tenant_id, message_id)
    return success_response(
        thread,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.post("/send", summary="Send an email")
async def send_email(
    request: Request,
    body: SendEmailRequest,
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service),
):
    result = await gmail_service.send_email(
        current_user.id, current_user.tenant_id,
        body.to, body.subject, body.body, body.thread_id,
    )
    return success_response(
        result,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.post("/draft", summary="Create a draft email")
async def create_draft(
    request: Request,
    body: DraftEmailRequest,
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service),
):
    result = await gmail_service.create_draft(
        current_user.id, current_user.tenant_id,
        body.to, body.subject, body.body,
    )
    return success_response(
        result,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.post("/sync", summary="Trigger manual Gmail sync")
async def trigger_sync(
    request: Request,
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service),
):
    task_id = await gmail_service.trigger_sync(current_user.id, current_user.tenant_id)
    return success_response(
        {"task_id": task_id, "status": "queued"},
        request_id=getattr(request.state, "correlation_id", ""),
    )
