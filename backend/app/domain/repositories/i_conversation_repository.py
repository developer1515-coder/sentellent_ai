from abc import ABC, abstractmethod
from uuid import UUID
from typing import Optional
from app.domain.entities.conversation import Conversation, Message


class IConversationRepository(ABC):

    @abstractmethod
    async def create(self, conversation: Conversation) -> Conversation: ...

    @abstractmethod
    async def find_by_id(self, id: UUID, tenant_id: UUID, user_id: UUID) -> Optional[Conversation]: ...

    @abstractmethod
    async def update(self, conversation: Conversation) -> Conversation: ...

    @abstractmethod
    async def list_by_user(
        self, tenant_id: UUID, user_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[Conversation], int]: ...

    @abstractmethod
    async def create_message(self, message: Message) -> Message: ...

    @abstractmethod
    async def list_messages(
        self, conversation_id: UUID, tenant_id: UUID, offset: int = 0, limit: int = 50
    ) -> tuple[list[Message], int]: ...
