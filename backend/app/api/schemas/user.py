from pydantic import BaseModel
from typing import Optional


class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    tenant_id: str
    email: str
    name: Optional[str]
    picture_url: Optional[str]
    role: str
    is_active: bool
    last_login_at: Optional[str]
    created_at: str
