from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.api.dependencies.db import get_db_session
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.repositories.tenant_repository import TenantRepository
from app.infrastructure.security.jwt_handler import decode_token
from app.domain.entities.user import User
from app.domain.entities.tenant import Tenant
from app.domain.exceptions import InvalidTokenError, UnauthorizedError, ForbiddenError

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
    session: AsyncSession = Depends(get_db_session),
) -> User:
    if not credentials:
        raise UnauthorizedError("Missing authorization header")

    try:
        payload = decode_token(credentials.credentials)
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id = UUID(payload["sub"])
    tenant_id = UUID(payload["tenant_id"])

    user_repo = UserRepository(session)
    user = await user_repo.find_by_id(user_id, tenant_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User not found or inactive")

    return user


async def get_current_tenant(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> Tenant:
    tenant_repo = TenantRepository(session)
    tenant = await tenant_repo.find_by_id(current_user.tenant_id)
    if not tenant or not tenant.is_active:
        raise UnauthorizedError("Tenant not found or inactive")
    return tenant


def require_role(*roles: str):
    """Dependency factory to enforce role-based access."""
    async def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise ForbiddenError(
                f"This action requires one of the following roles: {', '.join(roles)}"
            )
        return current_user
    return _check


require_admin = require_role("owner", "admin")
require_owner = require_role("owner")
