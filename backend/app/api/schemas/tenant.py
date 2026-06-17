from pydantic import BaseModel, field_validator
from typing import Any, Optional
import re


class CreateTenantRequest(BaseModel):
    name: str
    slug: str

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, v: str) -> str:
        if not re.match(r"^[a-z0-9-]+$", v):
            raise ValueError("Slug must contain only lowercase letters, numbers, and hyphens")
        return v


class UpdateTenantRequest(BaseModel):
    name: Optional[str] = None
    settings: Optional[dict[str, Any]] = None


class TenantResponse(BaseModel):
    id: str
    name: str
    slug: str
    plan: str
    is_active: bool
    settings: dict[str, Any]
    created_at: str
    updated_at: str
