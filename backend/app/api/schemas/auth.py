from pydantic import BaseModel
from typing import Optional


class GoogleAuthUrlResponse(BaseModel):
    auth_url: str
    state: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    id: str
    email: str
    name: Optional[str] = None
    picture_url: Optional[str] = None
    role: str


class TenantInfo(BaseModel):
    id: str
    slug: str
    name: str


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserInfo
    tenant: TenantInfo
