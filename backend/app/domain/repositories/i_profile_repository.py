from abc import ABC, abstractmethod
from uuid import UUID
from typing import Optional
from app.domain.entities.profile import UserProfile


class IProfileRepository(ABC):

    @abstractmethod
    async def create(self, profile: UserProfile) -> UserProfile: ...

    @abstractmethod
    async def find_by_user_id(self, user_id: UUID, tenant_id: UUID) -> Optional[UserProfile]: ...

    @abstractmethod
    async def upsert(self, profile: UserProfile) -> UserProfile: ...

    @abstractmethod
    async def update(self, profile: UserProfile) -> UserProfile: ...
