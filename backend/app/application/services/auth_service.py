from datetime import datetime
from uuid import UUID
from typing import Optional

from app.domain.entities.user import User
from app.domain.entities.tenant import Tenant
from app.domain.entities.oauth_token import OAuthToken
from app.domain.entities.profile import UserProfile
from app.domain.repositories.i_user_repository import IUserRepository
from app.domain.repositories.i_tenant_repository import ITenantRepository
from app.domain.repositories.i_oauth_token_repository import IOAuthTokenRepository
from app.domain.repositories.i_profile_repository import IProfileRepository
from app.domain.exceptions import InvalidTokenError, UnauthorizedError
from app.infrastructure.google import oauth_client
from app.infrastructure.security.jwt_handler import (
    create_access_token, create_refresh_token, decode_refresh_token
)


class AuthService:
    def __init__(
        self,
        user_repo: IUserRepository,
        tenant_repo: ITenantRepository,
        token_repo: IOAuthTokenRepository,
        profile_repo: IProfileRepository,
    ):
        self._user_repo = user_repo
        self._tenant_repo = tenant_repo
        self._token_repo = token_repo
        self._profile_repo = profile_repo

    def get_google_auth_url(self) -> tuple[str, str]:
        return oauth_client.get_authorization_url()

    async def handle_google_callback(
        self, code: str, state: str, tenant_slug: Optional[str] = None
    ) -> dict:
        token_data = oauth_client.exchange_code(code, state)
        user_info = oauth_client.get_user_info(token_data["access_token"])

        google_id = user_info.get("id")
        email = user_info.get("email")
        name = user_info.get("name")
        picture = user_info.get("picture")

        # Resolve or create tenant
        tenant = await self._resolve_tenant(tenant_slug, email)

        # Find or create user
        user = await self._user_repo.find_by_google_id(google_id, tenant.id)
        if not user:
            # First user in a tenant becomes owner
            existing_users, count = await self._user_repo.list_by_tenant(tenant.id, limit=1)
            role = "owner" if count == 0 else "member"
            user = User(
                tenant_id=tenant.id,
                email=email,
                google_id=google_id,
                name=name,
                picture_url=picture,
                role=role,
            )
            user = await self._user_repo.create(user)

            # Create default profile
            profile = UserProfile(user_id=user.id, tenant_id=tenant.id, display_name=name)
            await self._profile_repo.create(profile)
        else:
            user.name = name
            user.picture_url = picture
            user.record_login()
            await self._user_repo.update(user)

        # Persist OAuth token (encrypted)
        oauth_token = OAuthToken(
            user_id=user.id,
            tenant_id=tenant.id,
            provider="google",
            access_token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token", ""),
            expires_at=token_data["expires_at"],
            scopes=token_data["scopes"],
        )
        await self._token_repo.upsert(oauth_token)

        # Issue JWTs
        token_payload = {
            "sub": str(user.id),
            "tenant_id": str(tenant.id),
            "email": user.email,
            "role": user.role,
        }
        return {
            "access_token": create_access_token(token_payload),
            "refresh_token": create_refresh_token(token_payload),
            "token_type": "bearer",
            "user": {"id": str(user.id), "email": user.email, "name": user.name},
            "tenant": {"id": str(tenant.id), "slug": tenant.slug, "name": tenant.name},
        }

    async def refresh_session(self, refresh_token: str) -> dict:
        try:
            payload = decode_refresh_token(refresh_token)
        except Exception:
            raise InvalidTokenError()

        user_id = UUID(payload["sub"])
        tenant_id = UUID(payload["tenant_id"])
        user = await self._user_repo.find_by_id(user_id, tenant_id)
        if not user or not user.is_active:
            raise UnauthorizedError()

        token_payload = {
            "sub": str(user.id),
            "tenant_id": str(tenant_id),
            "email": user.email,
            "role": user.role,
        }
        return {
            "access_token": create_access_token(token_payload),
            "refresh_token": create_refresh_token(token_payload),
            "token_type": "bearer",
        }

    async def _resolve_tenant(self, slug: Optional[str], email: str) -> Tenant:
        if slug:
            tenant = await self._tenant_repo.find_by_slug(slug)
            if tenant:
                return tenant
        # Auto-create tenant from email domain
        domain = email.split("@")[1].replace(".", "-")
        existing = await self._tenant_repo.find_by_slug(domain)
        if existing:
            return existing
        tenant = Tenant(name=domain.replace("-", " ").title(), slug=domain)
        return await self._tenant_repo.create(tenant)
