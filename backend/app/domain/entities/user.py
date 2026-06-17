from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional


@dataclass
class User:
    tenant_id: UUID
    email: str
    google_id: str
    name: Optional[str] = None
    picture_url: Optional[str] = None
    role: str = "member"  # owner | admin | member
    is_active: bool = True
    id: UUID = field(default_factory=uuid4)
    last_login_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def record_login(self) -> None:
        self.last_login_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.utcnow()

    def is_admin(self) -> bool:
        return self.role in ("owner", "admin")

    def is_owner(self) -> bool:
        return self.role == "owner"
