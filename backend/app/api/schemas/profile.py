from pydantic import BaseModel
from typing import Any, Optional


class UpdateProfileRequest(BaseModel):
    display_name: Optional[str] = None
    timezone: Optional[str] = None
    language: Optional[str] = None
    communication_style: Optional[str] = None
    preferred_llm: Optional[str] = None
    work_hours_start: Optional[str] = None
    work_hours_end: Optional[str] = None
    avoid_meeting_times: Optional[list[dict[str, str]]] = None
    email_signature: Optional[str] = None
    bio: Optional[str] = None
    preferences: Optional[dict[str, Any]] = None


class ProfileResponse(BaseModel):
    id: str
    user_id: str
    tenant_id: str
    display_name: Optional[str]
    timezone: str
    language: str
    communication_style: str
    preferred_llm: str
    work_hours_start: str
    work_hours_end: str
    avoid_meeting_times: list[dict[str, str]]
    email_signature: Optional[str]
    bio: Optional[str]
    preferences: dict[str, Any]
    created_at: str
    updated_at: str
