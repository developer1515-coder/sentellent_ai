from fastapi import APIRouter, Depends, Query, Request
from typing import Optional

from app.api.dependencies.services import get_auth_service
from app.api.dependencies.auth import get_current_user
from app.application.services.auth_service import AuthService
from app.api.schemas.auth import GoogleAuthUrlResponse, RefreshRequest, AuthResponse, UserInfo
from app.api.schemas.common import success_response
from app.domain.entities.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get(
    "/google",
    summary="Initiate Google OAuth",
    description="Returns a Google OAuth authorization URL. Redirect the user to this URL.",
)
async def google_auth_url(
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_url, state = auth_service.get_google_auth_url()
    return success_response(
        {"auth_url": auth_url, "state": state}
    )


from fastapi.responses import RedirectResponse
from urllib.parse import urlencode
from app.config import settings

@router.get(
    "/google/callback",
    summary="Google OAuth callback",
    description="Exchange authorization code for JWT access/refresh tokens.",
)
async def google_callback(
    request: Request,
    code: str = Query(..., description="Authorization code from Google"),
    state: str = Query(..., description="OAuth state parameter"),
    tenant_slug: Optional[str] = Query(None, description="Tenant slug to join"),
    auth_service: AuthService = Depends(get_auth_service),
):
    result = await auth_service.handle_google_callback(code, state, tenant_slug)
    
    access_token = result.get("access_token")
    refresh_token = result.get("refresh_token")
    
    params = {}
    if access_token:
        params["access_token"] = access_token
    if refresh_token:
        params["refresh_token"] = refresh_token
        
    redirect_url = f"{settings.FRONTEND_URL}/login"
    if params:
        redirect_url = f"{redirect_url}?{urlencode(params)}"
        
    return RedirectResponse(url=redirect_url)


@router.post(
    "/refresh",
    summary="Refresh access token",
    description="Exchange a valid refresh token for a new access token.",
)
async def refresh_token(
    request: Request,
    body: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    result = await auth_service.refresh_session(body.refresh_token)
    return success_response(
        result,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.get(
    "/me",
    summary="Get current authenticated user",
)
async def get_me(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    return success_response(
        {
            "id": str(current_user.id),
            "email": current_user.email,
            "name": current_user.name,
            "picture_url": current_user.picture_url,
            "role": current_user.role,
            "tenant_id": str(current_user.tenant_id),
        },
        request_id=getattr(request.state, "correlation_id", ""),
    )
