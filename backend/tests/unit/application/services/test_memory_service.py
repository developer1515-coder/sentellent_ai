import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from app.application.services.memory_service import MemoryService
from app.domain.entities.memory import MemoryNode
from app.domain.exceptions import MemoryNodeNotFoundError


@pytest.mark.asyncio
async def test_persist_fact_creates_node(mock_memory_repo, user, tenant):
    node = MemoryNode(
        tenant_id=tenant.id, user_id=user.id,
        content="User hates 9 AM meetings", category="preference", source="chat",
    )
    mock_memory_repo.create.return_value = node

    service = MemoryService(mock_memory_repo)

    with patch("app.application.workers.embedding_generation.generate_and_store_embedding") as mock_task:
        mock_task.delay = AsyncMock()
        result = await service.persist_fact(
            tenant_id=tenant.id, user_id=user.id,
            content="User hates 9 AM meetings", category="preference", source="chat",
        )

    assert result.content == "User hates 9 AM meetings"
    mock_memory_repo.create.assert_called_once()


@pytest.mark.asyncio
async def test_retrieve_context_returns_empty_on_no_embedding(mock_memory_repo, user, tenant):
    mock_memory_repo.search_similar.return_value = []

    service = MemoryService(mock_memory_repo)
    with patch("app.application.services.memory_service.generate_embedding") as mock_embed:
        mock_embed.return_value = [0.0] * 1536
        result = await service.retrieve_relevant_context(tenant.id, user.id, "test query")

    assert result == ""


@pytest.mark.asyncio
async def test_deactivate_memory_not_found(mock_memory_repo, tenant):
    mock_memory_repo.find_by_id.return_value = None
    service = MemoryService(mock_memory_repo)

    with pytest.raises(MemoryNodeNotFoundError):
        await service.deactivate_memory(uuid4(), tenant.id)


@pytest.mark.asyncio
async def test_list_memories_returns_paginated(mock_memory_repo, user, tenant):
    nodes = [
        MemoryNode(tenant_id=tenant.id, user_id=user.id,
                   content=f"Fact {i}", category="fact", source="email")
        for i in range(3)
    ]
    mock_memory_repo.list_by_user.return_value = (nodes, 3)
    service = MemoryService(mock_memory_repo)
    result, total = await service.list_memories(tenant.id, user.id, offset=0, limit=10)
    assert len(result) == 3
    assert total == 3
