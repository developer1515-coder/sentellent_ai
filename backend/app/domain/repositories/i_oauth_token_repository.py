from abc import ABC, abstractmethod
from uuid import UUID
from typing import Optional
from app.domain.entities.oauth_token import OAuthToken


class IOAuthTokenRepository(ABC):

    @abstractmethod
    async def create(self, token: OAuthToken) -> OAuthToken: ...

    @abstractmethod
    async def find_by_user_and_provider(
        self, user_id: UUID, provider: str, tenant_id: UUID
    ) -> Optional[OAuthToken]: ...

    @abstractmethod
    async def update(self, token: OAuthToken) -> OAuthToken: ...

    @abstractmethod
    async def upsert(self, token: OAuthToken) -> OAuthToken: ...

    @abstractmethod
    async def delete_by_user_and_provider(
        self, user_id: UUID, provider: str, tenant_id: UUID
    ) -> None: ...

    @abstractmethod
    async def list_valid_by_provider(
        self, provider: str
    ) -> list[OAuthToken]: ...
