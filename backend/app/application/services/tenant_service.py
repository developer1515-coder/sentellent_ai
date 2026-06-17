from uuid import UUID
from typing import Optional

from app.domain.entities.tenant import Tenant
from app.domain.repositories.i_tenant_repository import ITenantRepository
from app.domain.exceptions import TenantNotFoundError, DuplicateEntityError


class TenantService:
    def __init__(self, tenant_repo: ITenantRepository):
        self._tenant_repo = tenant_repo

    async def create_tenant(self, name: str, slug: str) -> Tenant:
        existing = await self._tenant_repo.find_by_slug(slug)
        if existing:
            raise DuplicateEntityError("Tenant", "slug", slug)
        tenant = Tenant(name=name, slug=slug)
        return await self._tenant_repo.create(tenant)

    async def get_tenant(self, tenant_id: UUID) -> Tenant:
        tenant = await self._tenant_repo.find_by_id(tenant_id)
        if not tenant:
            raise TenantNotFoundError(str(tenant_id))
        return tenant

    async def get_by_slug(self, slug: str) -> Optional[Tenant]:
        return await self._tenant_repo.find_by_slug(slug)

    async def update_tenant(
        self, tenant_id: UUID, name: Optional[str] = None, settings: Optional[dict] = None
    ) -> Tenant:
        tenant = await self.get_tenant(tenant_id)
        if name:
            tenant.name = name
        if settings is not None:
            tenant.update_settings(settings)
        return await self._tenant_repo.update(tenant)
