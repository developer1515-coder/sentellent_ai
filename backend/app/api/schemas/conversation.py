from pydantic import BaseModel
from typing import Any, Optional


class CreateConversationRequest(BaseModel):
    title: Optional[str] = None


class SendMessageRequest(BaseModel):
    content: str


class ConversationResponse(BaseModel):
    id: str
    tenant_id: str
    user_id: str
    title: Optional[str]
    is_archived: bool
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    tool_calls: Optional[dict[str, Any]]
    created_at: str
