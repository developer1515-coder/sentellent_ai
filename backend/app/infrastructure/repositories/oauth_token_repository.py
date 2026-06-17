from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from uuid import UUID
from typing import Optional

from app.domain.entities.oauth_token import OAuthToken
from app.domain.repositories.i_oauth_token_repository import IOAuthTokenRepository
from app.infrastructure.db.models.oauth_token_model import OAuthTokenModel
from app.infrastructure.security.token_encryptor import encrypt_token, decrypt_token


class OAuthTokenRepository(IOAuthTokenRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: OAuthTokenModel) -> OAuthToken:
        return OAuthToken(
            id=model.id,
            user_id=model.user_id,
            tenant_id=model.tenant_id,
            provider=model.provider,
            access_token=decrypt_token(model.access_token),
            refresh_token=decrypt_token(model.refresh_token),
            expires_at=model.expires_at,
            scopes=list(model.scopes or []),
            is_valid=model.is_valid,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def create(self, token: OAuthToken) -> OAuthToken:
        model = OAuthTokenModel(
            id=token.id,
            user_id=token.user_id,
            tenant_id=token.tenant_id,
            provider=token.provider,
            access_token=encrypt_token(token.access_token),
            refresh_token=encrypt_token(token.refresh_token),
            expires_at=token.expires_at,
            scopes=token.scopes,
            is_valid=token.is_valid,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def find_by_user_and_provider(
        self, user_id: UUID, provider: str, tenant_id: UUID
    ) -> Optional[OAuthToken]:
        result = await self._session.execute(
            select(OAuthTokenModel).where(
                and_(
                    OAuthTokenModel.user_id == user_id,
                    OAuthTokenModel.provider == provider,
                    OAuthTokenModel.tenant_id == tenant_id,
                )
            )
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def update(self, token: OAuthToken) -> OAuthToken:
        result = await self._session.execute(
            select(OAuthTokenModel).where(OAuthTokenModel.id == token.id)
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Token {token.id} not found")
        model.access_token = encrypt_token(token.access_token)
        model.refresh_token = encrypt_token(token.refresh_token)
        model.expires_at = token.expires_at
        model.is_valid = token.is_valid
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def upsert(self, token: OAuthToken) -> OAuthToken:
        existing = await self.find_by_user_and_provider(
            token.user_id, token.provider, token.tenant_id
        )
        if existing:
            token.id = existing.id
            return await self.update(token)
        return await self.create(token)

    async def delete_by_user_and_provider(
        self, user_id: UUID, provider: str, tenant_id: UUID
    ) -> None:
        result = await self._session.execute(
            select(OAuthTokenModel).where(
                and_(
                    OAuthTokenModel.user_id == user_id,
                    OAuthTokenModel.provider == provider,
                    OAuthTokenModel.tenant_id == tenant_id,
                )
            )
        )
        model = result.scalar_one_or_none()
        if model:
            await self._session.delete(model)
            await self._session.flush()

    async def list_valid_by_provider(self, provider: str) -> list[OAuthToken]:
        result = await self._session.execute(
            select(OAuthTokenModel).where(
                and_(OAuthTokenModel.provider == provider, OAuthTokenModel.is_valid == True)
            )
        )
        return [self._to_entity(m) for m in result.scalars().all()]
