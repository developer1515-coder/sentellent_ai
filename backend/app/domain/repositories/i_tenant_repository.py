from abc import ABC, abstractmethod
from uuid import UUID
from typing import Optional
from app.domain.entities.tenant import Tenant


class ITenantRepository(ABC):

    @abstractmethod
    async def create(self, tenant: Tenant) -> Tenant: ...

    @abstractmethod
    async def find_by_id(self, id: UUID) -> Optional[Tenant]: ...

    @abstractmethod
    async def find_by_slug(self, slug: str) -> Optional[Tenant]: ...

    @abstractmethod
    async def update(self, tenant: Tenant) -> Tenant: ...

    @abstractmethod
    async def list_all(self, offset: int = 0, limit: int = 20) -> tuple[list[Tenant], int]: ...
