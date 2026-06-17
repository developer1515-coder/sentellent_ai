from uuid import UUID
from typing import Optional

from app.domain.entities.user import User
from app.domain.repositories.i_user_repository import IUserRepository
from app.domain.exceptions import UserNotFoundError, ForbiddenError


class UserService:
    def __init__(self, user_repo: IUserRepository):
        self._user_repo = user_repo

    async def get_user(self, user_id: UUID, tenant_id: UUID) -> User:
        user = await self._user_repo.find_by_id(user_id, tenant_id)
        if not user:
            raise UserNotFoundError(str(user_id))
        return user

    async def list_users(
        self, tenant_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[User], int]:
        return await self._user_repo.list_by_tenant(tenant_id, offset, limit)

    async def update_user(
        self,
        user_id: UUID,
        tenant_id: UUID,
        name: Optional[str] = None,
        role: Optional[str] = None,
    ) -> User:
        user = await self.get_user(user_id, tenant_id)
        if name is not None:
            user.name = name
        if role is not None:
            user.role = role
        return await self._user_repo.update(user)

    async def remove_user(
        self, user_id: UUID, tenant_id: UUID, requesting_user: User
    ) -> None:
        if not requesting_user.is_owner():
            raise ForbiddenError("Only owners can remove users")
        if requesting_user.id == user_id:
            raise ForbiddenError("Cannot remove yourself")
        await self._user_repo.delete(user_id, tenant_id)
