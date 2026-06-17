from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from uuid import UUID
from typing import Optional

from app.domain.entities.conversation import Conversation, Message
from app.domain.repositories.i_conversation_repository import IConversationRepository
from app.infrastructure.db.models.conversation_model import ConversationModel, MessageModel


class ConversationRepository(IConversationRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _conv_to_entity(self, m: ConversationModel) -> Conversation:
        return Conversation(
            id=m.id, tenant_id=m.tenant_id, user_id=m.user_id,
            title=m.title, is_archived=m.is_archived,
            metadata=m.metadata_ or {}, created_at=m.created_at, updated_at=m.updated_at,
        )

    def _msg_to_entity(self, m: MessageModel) -> Message:
        return Message(
            id=m.id, conversation_id=m.conversation_id, tenant_id=m.tenant_id,
            role=m.role, content=m.content,
            tool_calls=m.tool_calls, agent_metadata=m.agent_metadata,
            created_at=m.created_at,
        )

    async def create(self, conversation: Conversation) -> Conversation:
        model = ConversationModel(
            id=conversation.id, tenant_id=conversation.tenant_id, user_id=conversation.user_id,
            title=conversation.title, is_archived=conversation.is_archived,
            metadata_=conversation.metadata,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._conv_to_entity(model)

    async def find_by_id(self, id: UUID, tenant_id: UUID, user_id: UUID) -> Optional[Conversation]:
        result = await self._session.execute(
            select(ConversationModel).where(
                and_(ConversationModel.id == id, ConversationModel.tenant_id == tenant_id,
                     ConversationModel.user_id == user_id)
            )
        )
        model = result.scalar_one_or_none()
        return self._conv_to_entity(model) if model else None

    async def update(self, conversation: Conversation) -> Conversation:
        result = await self._session.execute(
            select(ConversationModel).where(
                and_(ConversationModel.id == conversation.id,
                     ConversationModel.tenant_id == conversation.tenant_id)
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"Conversation {conversation.id} not found")
        model.title = conversation.title
        model.is_archived = conversation.is_archived
        model.metadata_ = conversation.metadata
        await self._session.flush()
        await self._session.refresh(model)
        return self._conv_to_entity(model)

    async def list_by_user(
        self, tenant_id: UUID, user_id: UUID, offset: int = 0, limit: int = 20
    ) -> tuple[list[Conversation], int]:
        count = await self._session.execute(
            select(func.count(ConversationModel.id)).where(
                and_(ConversationModel.tenant_id == tenant_id,
                     ConversationModel.user_id == user_id,
                     ConversationModel.is_archived == False)
            )
        )
        result = await self._session.execute(
            select(ConversationModel).where(
                and_(ConversationModel.tenant_id == tenant_id,
                     ConversationModel.user_id == user_id,
                     ConversationModel.is_archived == False)
            ).order_by(ConversationModel.updated_at.desc()).offset(offset).limit(limit)
        )
        return [self._conv_to_entity(m) for m in result.scalars().all()], count.scalar_one()

    async def create_message(self, message: Message) -> Message:
        model = MessageModel(
            id=message.id, conversation_id=message.conversation_id,
            tenant_id=message.tenant_id, role=message.role, content=message.content,
            tool_calls=message.tool_calls, agent_metadata=message.agent_metadata,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._msg_to_entity(model)

    async def list_messages(
        self, conversation_id: UUID, tenant_id: UUID, offset: int = 0, limit: int = 50
    ) -> tuple[list[Message], int]:
        count = await self._session.execute(
            select(func.count(MessageModel.id)).where(
                and_(MessageModel.conversation_id == conversation_id,
                     MessageModel.tenant_id == tenant_id)
            )
        )
        result = await self._session.execute(
            select(MessageModel).where(
                and_(MessageModel.conversation_id == conversation_id,
                     MessageModel.tenant_id == tenant_id)
            ).order_by(MessageModel.created_at.asc()).offset(offset).limit(limit)
        )
        return [self._msg_to_entity(m) for m in result.scalars().all()], count.scalar_one()
