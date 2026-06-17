from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Any


@dataclass
class Tenant:
    name: str
    slug: str
    id: UUID = field(default_factory=uuid4)
    plan: str = "free"
    is_active: bool = True
    settings: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.utcnow()

    def update_settings(self, new_settings: dict[str, Any]) -> None:
        self.settings.update(new_settings)
        self.updated_at = datetime.utcnow()
