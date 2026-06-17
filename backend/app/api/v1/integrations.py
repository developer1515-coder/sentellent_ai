from fastapi import APIRouter, Depends, Request

from app.api.dependencies.services import get_auth_service, get_token_repo
from app.api.dependencies.auth import get_current_user
from app.application.services.auth_service import AuthService
from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
from app.api.schemas.common import success_response
from app.domain.entities.user import User

router = APIRouter(prefix="/integrations", tags=["Integrations"])


@router.get("", summary="List connected integrations for current user")
async def list_integrations(
    request: Request,
    current_user: User = Depends(get_current_user),
    token_repo: OAuthTokenRepository = Depends(get_token_repo),
):
    token = await token_repo.find_by_user_and_provider(
        current_user.id, "google", current_user.tenant_id
    )
    integrations = []
    if token:
        integrations.append({
            "provider": "google",
            "is_connected": True,
            "is_valid": token.is_valid,
            "scopes": token.scopes,
            "expires_at": token.expires_at.isoformat(),
        })
    else:
        integrations.append({
            "provider": "google",
            "is_connected": False,
            "is_valid": False,
            "scopes": [],
            "expires_at": None,
        })
    return success_response(
        integrations,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.get("/google/connect", summary="Get Google OAuth URL for workspace connection")
async def google_connect_url(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_url, state = auth_service.get_google_auth_url()
    return success_response(
        {"auth_url": auth_url, "state": state},
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.delete("/google", status_code=204, summary="Disconnect Google integration")
async def disconnect_google(
    current_user: User = Depends(get_current_user),
    token_repo: OAuthTokenRepository = Depends(get_token_repo),
):
    await token_repo.delete_by_user_and_provider(
        current_user.id, "google", current_user.tenant_id
    )
