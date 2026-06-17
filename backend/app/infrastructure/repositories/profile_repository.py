from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from uuid import UUID
from typing import Optional

from app.domain.entities.profile import UserProfile
from app.domain.repositories.i_profile_repository import IProfileRepository
from app.infrastructure.db.models.profile_model import UserProfileModel


class ProfileRepository(IProfileRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: UserProfileModel) -> UserProfile:
        return UserProfile(
            id=model.id,
            user_id=model.user_id,
            tenant_id=model.tenant_id,
            display_name=model.display_name,
            timezone=model.timezone,
            language=model.language,
            communication_style=model.communication_style,
            preferred_llm=model.preferred_llm,
            work_hours_start=model.work_hours_start,
            work_hours_end=model.work_hours_end,
            avoid_meeting_times=model.avoid_meeting_times or [],
            email_signature=model.email_signature,
            bio=model.bio,
            preferences=model.preferences or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _apply_to_model(self, model: UserProfileModel, entity: UserProfile) -> None:
        model.display_name = entity.display_name
        model.timezone = entity.timezone
        model.language = entity.language
        model.communication_style = entity.communication_style
        model.preferred_llm = entity.preferred_llm
        model.work_hours_start = entity.work_hours_start
        model.work_hours_end = entity.work_hours_end
        model.avoid_meeting_times = entity.avoid_meeting_times
        model.email_signature = entity.email_signature
        model.bio = entity.bio
        model.preferences = entity.preferences

    async def create(self, profile: UserProfile) -> UserProfile:
        model = UserProfileModel(
            id=profile.id,
            user_id=profile.user_id,
            tenant_id=profile.tenant_id,
        )
        self._apply_to_model(model, profile)
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def find_by_user_id(self, user_id: UUID, tenant_id: UUID) -> Optional[UserProfile]:
        result = await self._session.execute(
            select(UserProfileModel).where(
                and_(UserProfileModel.user_id == user_id, UserProfileModel.tenant_id == tenant_id)
            )
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def upsert(self, profile: UserProfile) -> UserProfile:
        existing = await self.find_by_user_id(profile.user_id, profile.tenant_id)
        if existing:
            profile.id = existing.id
            return await self.update(profile)
        return await self.create(profile)

    async def update(self, profile: UserProfile) -> UserProfile:
        result = await self._session.execute(
            select(UserProfileModel).where(
                and_(
                    UserProfileModel.user_id == profile.user_id,
                    UserProfileModel.tenant_id == profile.tenant_id,
                )
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Profile for user {profile.user_id} not found")
        self._apply_to_model(model, profile)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)
