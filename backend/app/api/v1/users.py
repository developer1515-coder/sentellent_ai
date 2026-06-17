from fastapi import APIRouter, Depends, Query, Request
from uuid import UUID

from app.api.dependencies.services import get_user_service
from app.api.dependencies.auth import get_current_user, require_admin, require_owner
from app.application.services.user_service import UserService
from app.api.schemas.user import UpdateUserRequest
from app.api.schemas.common import success_response
from app.domain.entities.user import User

router = APIRouter(prefix="/users", tags=["Users"])


def _serialize_user(user: User) -> dict:
    return {
        "id": str(user.id),
        "tenant_id": str(user.tenant_id),
        "email": user.email,
        "name": user.name,
        "picture_url": user.picture_url,
        "role": user.role,
        "is_active": user.is_active,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat(),
    }


@router.get("", summary="List users in tenant (admin only)")
async def list_users(
    request: Request,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_admin),
    user_service: UserService = Depends(get_user_service),
):
    users, total = await user_service.list_users(current_user.tenant_id, offset, limit)
    return success_response(
        [_serialize_user(u) for u in users],
        request_id=getattr(request.state, "correlation_id", ""),
        total=total, offset=offset, limit=limit,
    )


@router.get("/me", summary="Get current user")
async def get_me(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    return success_response(
        _serialize_user(current_user),
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.patch("/me", summary="Update current user")
async def update_me(
    request: Request,
    body: UpdateUserRequest,
    current_user: User = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
):
    updated = await user_service.update_user(
        current_user.id, current_user.tenant_id, name=body.name
    )
    return success_response(
        _serialize_user(updated),
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.get("/{user_id}", summary="Get user by ID (admin only)")
async def get_user(
    request: Request,
    user_id: UUID,
    current_user: User = Depends(require_admin),
    user_service: UserService = Depends(get_user_service),
):
    user = await user_service.get_user(user_id, current_user.tenant_id)
    return success_response(
        _serialize_user(user),
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.delete("/{user_id}", status_code=204, summary="Remove user from tenant (owner only)")
async def remove_user(
    user_id: UUID,
    current_user: User = Depends(require_owner),
    user_service: UserService = Depends(get_user_service),
):
    await user_service.remove_user(user_id, current_user.tenant_id, current_user)
