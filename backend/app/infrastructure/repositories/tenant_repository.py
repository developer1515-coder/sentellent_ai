from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID
from typing import Optional

from app.domain.entities.tenant import Tenant
from app.domain.repositories.i_tenant_repository import ITenantRepository
from app.infrastructure.db.models.tenant_model import TenantModel


class TenantRepository(ITenantRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: TenantModel) -> Tenant:
        return Tenant(
            id=model.id,
            name=model.name,
            slug=model.slug,
            plan=model.plan,
            is_active=model.is_active,
            settings=model.settings or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def _to_model(self, entity: Tenant) -> TenantModel:
        return TenantModel(
            id=entity.id,
            name=entity.name,
            slug=entity.slug,
            plan=entity.plan,
            is_active=entity.is_active,
            settings=entity.settings,
        )

    async def create(self, tenant: Tenant) -> Tenant:
        model = self._to_model(tenant)
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def find_by_id(self, id: UUID) -> Optional[Tenant]:
        result = await self._session.execute(select(TenantModel).where(TenantModel.id == id))
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def find_by_slug(self, slug: str) -> Optional[Tenant]:
        result = await self._session.execute(select(TenantModel).where(TenantModel.slug == slug))
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def update(self, tenant: Tenant) -> Tenant:
        result = await self._session.execute(select(TenantModel).where(TenantModel.id == tenant.id))
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Tenant {tenant.id} not found")
        model.name = tenant.name
        model.slug = tenant.slug
        model.plan = tenant.plan
        model.is_active = tenant.is_active
        model.settings = tenant.settings
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def list_all(self, offset: int = 0, limit: int = 20) -> tuple[list[Tenant], int]:
        count_result = await self._session.execute(select(func.count(TenantModel.id)))
        total = count_result.scalar_one()
        result = await self._session.execute(
            select(TenantModel).offset(offset).limit(limit)
        )
        return [self._to_entity(m) for m in result.scalars().all()], total
