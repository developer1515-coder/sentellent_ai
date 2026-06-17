from uuid import UUID
from typing import Any, Optional

from app.domain.entities.profile import UserProfile
from app.domain.repositories.i_profile_repository import IProfileRepository
from app.domain.exceptions import EntityNotFoundError


class ProfileService:
    def __init__(self, profile_repo: IProfileRepository):
        self._profile_repo = profile_repo

    async def get_profile(self, user_id: UUID, tenant_id: UUID) -> Optional[UserProfile]:
        return await self._profile_repo.find_by_user_id(user_id, tenant_id)

    async def upsert_profile(
        self, user_id: UUID, tenant_id: UUID, **kwargs: Any
    ) -> UserProfile:
        existing = await self._profile_repo.find_by_user_id(user_id, tenant_id)
        if existing:
            existing.update(**kwargs)
            return await self._profile_repo.update(existing)
        profile = UserProfile(user_id=user_id, tenant_id=tenant_id)
        profile.update(**kwargs)
        return await self._profile_repo.create(profile)

    async def partial_update(
        self, user_id: UUID, tenant_id: UUID, **kwargs: Any
    ) -> UserProfile:
        profile = await self._profile_repo.find_by_user_id(user_id, tenant_id)
        if not profile:
            profile = UserProfile(user_id=user_id, tenant_id=tenant_id)
            profile.update(**kwargs)
            return await self._profile_repo.create(profile)
        profile.update(**kwargs)
        return await self._profile_repo.update(profile)
