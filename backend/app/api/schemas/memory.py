from pydantic import BaseModel
from typing import Optional


class MemoryNodeResponse(BaseModel):
    id: str
    user_id: str
    tenant_id: str
    content: str
    category: str
    source: str
    source_ref: Optional[str]
    confidence: float
    tags: list[str]
    is_active: bool
    created_at: str
    updated_at: str


class UpdateMemoryRequest(BaseModel):
    content: Optional[str] = None
    confidence: Optional[float] = None
    tags: Optional[list[str]] = None


class MemorySearchRequest(BaseModel):
    query: str
    limit: int = 10
