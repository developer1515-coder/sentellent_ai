from fastapi import APIRouter, Depends, Request

from app.api.dependencies.services import get_profile_service
from app.api.dependencies.auth import get_current_user
from app.application.services.profile_service import ProfileService
from app.api.schemas.profile import UpdateProfileRequest
from app.api.schemas.common import success_response
from app.domain.entities.user import User
from app.domain.entities.profile import UserProfile

router = APIRouter(prefix="/profiles", tags=["Profiles"])


def _serialize_profile(profile: UserProfile) -> dict:
    return {
        "id": str(profile.id),
        "user_id": str(profile.user_id),
        "tenant_id": str(profile.tenant_id),
        "display_name": profile.display_name,
        "timezone": profile.timezone,
        "language": profile.language,
        "communication_style": profile.communication_style,
        "preferred_llm": profile.preferred_llm,
        "work_hours_start": profile.work_hours_start,
        "work_hours_end": profile.work_hours_end,
        "avoid_meeting_times": profile.avoid_meeting_times,
        "email_signature": profile.email_signature,
        "bio": profile.bio,
        "preferences": profile.preferences,
        "created_at": profile.created_at.isoformat(),
        "updated_at": profile.updated_at.isoformat(),
    }


@router.get("/me", summary="Get current user's profile")
async def get_my_profile(
    request: Request,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    profile = await profile_service.get_profile(current_user.id, current_user.tenant_id)
    return success_response(
        _serialize_profile(profile) if profile else None,
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.put("/me", summary="Create or replace full profile")
async def upsert_profile(
    request: Request,
    body: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    profile = await profile_service.upsert_profile(
        current_user.id, current_user.tenant_id, **body.model_dump(exclude_none=True)
    )
    return success_response(
        _serialize_profile(profile),
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.patch("/me", summary="Partial update of profile")
async def partial_update_profile(
    request: Request,
    body: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    profile_service: ProfileService = Depends(get_profile_service),
):
    profile = await profile_service.partial_update(
        current_user.id, current_user.tenant_id, **body.model_dump(exclude_none=True)
    )
    return success_response(
        _serialize_profile(profile),
        request_id=getattr(request.state, "correlation_id", ""),
    )
