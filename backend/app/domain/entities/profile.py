from dataclasses import dataclass, field
from datetime import datetime, time
from uuid import UUID, uuid4
from typing import Any, Optional


@dataclass
class UserProfile:
    user_id: UUID
    tenant_id: UUID
    id: UUID = field(default_factory=uuid4)
    display_name: Optional[str] = None
    timezone: str = "UTC"
    language: str = "en"
    communication_style: str = "professional"  # formal | casual | professional
    preferred_llm: str = "gpt-4o"
    work_hours_start: str = "09:00"
    work_hours_end: str = "18:00"
    avoid_meeting_times: list[dict[str, str]] = field(default_factory=list)
    email_signature: Optional[str] = None
    bio: Optional[str] = None
    preferences: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def update(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            if hasattr(self, key) and value is not None:
                setattr(self, key, value)
        self.updated_at = datetime.utcnow()
