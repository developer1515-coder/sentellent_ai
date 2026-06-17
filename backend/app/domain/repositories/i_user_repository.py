from abc import ABC, abstractmethod
from uuid import UUID
from typing import Optional
from app.domain.entities.user import User


class IUserRepository(ABC):

    @abstractmethod
    async def create(self, user: User) -> User: ...

    @abstractmethod
    async def find_by_id(self, id: UUID, tenant_id: UUID) -> Optional[User]: ...

    @abstractmethod
    async def find_by_email(self, email: str, tenant_id: UUID) -> Optional[User]: ...

    @abstractmethod
    async def find_by_google_id(self, google_id: str, tenant_id: UUID) -> Optional[User]: ...

    @abstractmethod
    async def find_by_google_id_any_tenant(self, google_id: str) -> Optional[User]: ...

    @abstractmethod
    async def update(self, user: User) -> User: ...

    @abstractmethod
    async def list_by_tenant(
        self, tenant_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[User], int]: ...

    @abstractmethod
    async def delete(self, id: UUID, tenant_id: UUID) -> None: ...
