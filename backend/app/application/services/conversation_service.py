from uuid import UUID
from typing import Optional

from app.domain.entities.conversation import Conversation, Message
from app.domain.repositories.i_conversation_repository import IConversationRepository
from app.domain.exceptions import ConversationNotFoundError, ForbiddenError


class ConversationService:
    def __init__(self, conversation_repo: IConversationRepository):
        self._repo = conversation_repo

    async def create_conversation(
        self, tenant_id: UUID, user_id: UUID, title: Optional[str] = None
    ) -> Conversation:
        conv = Conversation(tenant_id=tenant_id, user_id=user_id, title=title)
        return await self._repo.create(conv)

    async def get_conversation(
        self, conversation_id: UUID, tenant_id: UUID, user_id: UUID
    ) -> Conversation:
        conv = await self._repo.find_by_id(conversation_id, tenant_id, user_id)
        if not conv:
            raise ConversationNotFoundError(str(conversation_id))
        return conv

    async def list_conversations(
        self, tenant_id: UUID, user_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[Conversation], int]:
        return await self._repo.list_by_user(tenant_id, user_id, offset, limit)

    async def archive_conversation(
        self, conversation_id: UUID, tenant_id: UUID, user_id: UUID
    ) -> None:
        conv = await self.get_conversation(conversation_id, tenant_id, user_id)
        conv.archive()
        await self._repo.update(conv)

    async def save_message(self, message: Message) -> Message:
        return await self._repo.create_message(message)

    async def get_messages(
        self, conversation_id: UUID, tenant_id: UUID, offset: int = 0, limit: int = 50
    ) -> tuple[list[Message], int]:
        return await self._repo.list_messages(conversation_id, tenant_id, offset, limit)

    async def update_title(
        self, conversation_id: UUID, tenant_id: UUID, user_id: UUID, title: str
    ) -> Conversation:
        conv = await self.get_conversation(conversation_id, tenant_id, user_id)
        conv.set_title(title)
        return await self._repo.update(conv)
