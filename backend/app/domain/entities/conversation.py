from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Any, Optional


@dataclass
class Conversation:
    tenant_id: UUID
    user_id: UUID
    id: UUID = field(default_factory=uuid4)
    title: Optional[str] = None
    is_archived: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def archive(self) -> None:
        self.is_archived = True
        self.updated_at = datetime.utcnow()

    def set_title(self, title: str) -> None:
        self.title = title
        self.updated_at = datetime.utcnow()


@dataclass
class Message:
    conversation_id: UUID
    tenant_id: UUID
    role: str  # user | assistant | tool
    content: str
    id: UUID = field(default_factory=uuid4)
    tool_calls: Optional[dict[str, Any]] = None
    agent_metadata: Optional[dict[str, Any]] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        valid_roles = {"user", "assistant", "tool"}
        if self.role not in valid_roles:
            raise ValueError(f"Invalid role: {self.role}. Must be one of {valid_roles}")
