from sqlalchemy import String, ForeignKey, TIMESTAMP, JSON, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID
import uuid
from datetime import datetime
from typing import Optional
from app.infrastructure.db.base import Base


class UserProfileModel(Base):
    __tablename__ = "user_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    timezone: Mapped[str] = mapped_column(String(100), nullable=False, default="UTC")
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    communication_style: Mapped[str] = mapped_column(String(50), nullable=False, default="professional")
    preferred_llm: Mapped[str] = mapped_column(String(100), nullable=False, default="gpt-4o")
    work_hours_start: Mapped[str] = mapped_column(String(10), nullable=False, default="09:00")
    work_hours_end: Mapped[str] = mapped_column(String(10), nullable=False, default="18:00")
    avoid_meeting_times: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    email_signature: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    preferences: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=text("NOW()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=text("NOW()"), onupdate=datetime.utcnow
    )

    user = relationship("UserModel", back_populates="profile")
