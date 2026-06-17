from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from uuid import UUID
from typing import Optional

from app.domain.entities.user import User
from app.domain.repositories.i_user_repository import IUserRepository
from app.infrastructure.db.models.user_model import UserModel


class UserRepository(IUserRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: UserModel) -> User:
        return User(
            id=model.id,
            tenant_id=model.tenant_id,
            email=model.email,
            google_id=model.google_id,
            name=model.name,
            picture_url=model.picture_url,
            role=model.role,
            is_active=model.is_active,
            last_login_at=model.last_login_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def create(self, user: User) -> User:
        model = UserModel(
            id=user.id,
            tenant_id=user.tenant_id,
            email=user.email,
            google_id=user.google_id,
            name=user.name,
            picture_url=user.picture_url,
            role=user.role,
            is_active=user.is_active,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def find_by_id(self, id: UUID, tenant_id: UUID) -> Optional[User]:
        result = await self._session.execute(
            select(UserModel).where(and_(UserModel.id == id, UserModel.tenant_id == tenant_id))
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def find_by_email(self, email: str, tenant_id: UUID) -> Optional[User]:
        result = await self._session.execute(
            select(UserModel).where(and_(UserModel.email == email, UserModel.tenant_id == tenant_id))
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def find_by_google_id(self, google_id: str, tenant_id: UUID) -> Optional[User]:
        result = await self._session.execute(
            select(UserModel).where(
                and_(UserModel.google_id == google_id, UserModel.tenant_id == tenant_id)
            )
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def find_by_google_id_any_tenant(self, google_id: str) -> Optional[User]:
        result = await self._session.execute(
            select(UserModel).where(UserModel.google_id == google_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def update(self, user: User) -> User:
        result = await self._session.execute(
            select(UserModel).where(and_(UserModel.id == user.id, UserModel.tenant_id == user.tenant_id))
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"User {user.id} not found")
        model.name = user.name
        model.picture_url = user.picture_url
        model.role = user.role
        model.is_active = user.is_active
        model.last_login_at = user.last_login_at
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def list_by_tenant(
        self, tenant_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[User], int]:
        count_result = await self._session.execute(
            select(func.count(UserModel.id)).where(UserModel.tenant_id == tenant_id)
        )
        total = count_result.scalar_one()
        result = await self._session.execute(
            select(UserModel)
            .where(UserModel.tenant_id == tenant_id)
            .offset(offset)
            .limit(limit)
        )
        return [self._to_entity(m) for m in result.scalars().all()], total

    async def delete(self, id: UUID, tenant_id: UUID) -> None:
        result = await self._session.execute(
            select(UserModel).where(and_(UserModel.id == id, UserModel.tenant_id == tenant_id))
        )
        model = result.scalar_one_or_none()
        if model:
            await self._session.delete(model)
            await self._session.flush()
