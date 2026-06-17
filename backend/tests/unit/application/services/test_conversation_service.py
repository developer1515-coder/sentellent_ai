import pytest
from unittest.mock import AsyncMock
from uuid import uuid4

from app.application.services.conversation_service import ConversationService
from app.domain.entities.conversation import Conversation, Message
from app.domain.exceptions import ConversationNotFoundError


@pytest.mark.asyncio
async def test_create_conversation(mock_conversation_repo, user, tenant):
    conv = Conversation(tenant_id=tenant.id, user_id=user.id, title="Test")
    mock_conversation_repo.create.return_value = conv

    service = ConversationService(mock_conversation_repo)
    result = await service.create_conversation(tenant.id, user.id, "Test")

    assert result.title == "Test"
    mock_conversation_repo.create.assert_called_once()


@pytest.mark.asyncio
async def test_get_conversation_not_found(mock_conversation_repo, user, tenant):
    mock_conversation_repo.find_by_id.return_value = None
    service = ConversationService(mock_conversation_repo)

    with pytest.raises(ConversationNotFoundError):
        await service.get_conversation(uuid4(), tenant.id, user.id)


@pytest.mark.asyncio
async def test_save_message(mock_conversation_repo, conversation, tenant):
    msg = Message(
        conversation_id=conversation.id,
        tenant_id=tenant.id,
        role="user",
        content="Hello",
    )
    mock_conversation_repo.create_message.return_value = msg
    service = ConversationService(mock_conversation_repo)
    result = await service.save_message(msg)
    assert result.role == "user"
    assert result.content == "Hello"
