from fastapi import APIRouter, Depends, Request
from typing import Optional

from app.api.dependencies.services import get_tenant_service
from app.api.dependencies.auth import get_current_user, get_current_tenant, require_owner
from app.application.services.tenant_service import TenantService
from app.api.schemas.tenant import CreateTenantRequest, UpdateTenantRequest
from app.api.schemas.common import success_response
from app.domain.entities.user import User
from app.domain.entities.tenant import Tenant

router = APIRouter(prefix="/tenants", tags=["Tenants"])


@router.post(
    "",
    status_code=201,
    summary="Create a new tenant (self-registration)",
)
async def create_tenant(
    request: Request,
    body: CreateTenantRequest,
    tenant_service: TenantService = Depends(get_tenant_service),
):
    tenant = await tenant_service.create_tenant(body.name, body.slug)
    return success_response(
        {"id": str(tenant.id), "name": tenant.name, "slug": tenant.slug, "plan": tenant.plan},
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.get(
    "/me",
    summary="Get current tenant info",
)
async def get_my_tenant(
    request: Request,
    current_tenant: Tenant = Depends(get_current_tenant),
):
    return success_response(
        {
            "id": str(current_tenant.id),
            "name": current_tenant.name,
            "slug": current_tenant.slug,
            "plan": current_tenant.plan,
            "is_active": current_tenant.is_active,
            "settings": current_tenant.settings,
            "created_at": current_tenant.created_at.isoformat(),
        },
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.patch(
    "/me",
    summary="Update tenant settings (owner only)",
)
async def update_tenant(
    request: Request,
    body: UpdateTenantRequest,
    current_user: User = Depends(require_owner),
    tenant_service: TenantService = Depends(get_tenant_service),
):
    tenant = await tenant_service.update_tenant(
        current_user.tenant_id,
        name=body.name,
        settings=body.settings,
    )
    return success_response(
        {"id": str(tenant.id), "name": tenant.name, "settings": tenant.settings},
        request_id=getattr(request.state, "correlation_id", ""),
    )
