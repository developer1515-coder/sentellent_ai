from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional


@dataclass
class OAuthToken:
    user_id: UUID
    tenant_id: UUID
    provider: str
    access_token: str  # stored encrypted
    refresh_token: str  # stored encrypted
    expires_at: datetime
    scopes: list[str]
    id: UUID = field(default_factory=uuid4)
    is_valid: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def is_expired(self) -> bool:
        from datetime import timezone
        now = datetime.now(timezone.utc)
        if self.expires_at.tzinfo is None:
            now = now.replace(tzinfo=None)
        return now >= self.expires_at

    def refresh(
        self,
        new_access_token: str,
        new_expires_at: datetime,
        new_refresh_token: Optional[str] = None,
    ) -> None:
        self.access_token = new_access_token
        self.expires_at = new_expires_at
        if new_refresh_token:
            self.refresh_token = new_refresh_token
        self.is_valid = True
        self.updated_at = datetime.utcnow()

    def invalidate(self) -> None:
        self.is_valid = False
        self.updated_at = datetime.utcnow()
