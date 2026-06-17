from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Optional


VALID_CATEGORIES = {"preference", "fact", "context", "style", "task"}
VALID_SOURCES = {"chat", "email", "action", "profile"}


@dataclass
class MemoryNode:
    tenant_id: UUID
    user_id: UUID
    content: str
    category: str
    source: str
    id: UUID = field(default_factory=uuid4)
    source_ref: Optional[str] = None
    embedding: Optional[list[float]] = None
    confidence: float = 1.0
    decay_factor: float = 1.0
    tags: list[str] = field(default_factory=list)
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        if self.category not in VALID_CATEGORIES:
            raise ValueError(f"Invalid category: {self.category}")
        if self.source not in VALID_SOURCES:
            raise ValueError(f"Invalid source: {self.source}")

    def set_embedding(self, embedding: list[float]) -> None:
        self.embedding = embedding
        self.updated_at = datetime.utcnow()

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.utcnow()

    def update_confidence(self, confidence: float) -> None:
        self.confidence = max(0.0, min(1.0, confidence))
        self.updated_at = datetime.utcnow()
