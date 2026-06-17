from uuid import UUID
from typing import Optional

from app.domain.entities.memory import MemoryNode
from app.domain.repositories.i_memory_repository import IMemoryRepository
from app.domain.exceptions import MemoryNodeNotFoundError
from app.infrastructure.llm.openai_client import generate_embedding


class MemoryService:
    def __init__(self, memory_repo: IMemoryRepository):
        self._repo = memory_repo

    async def retrieve_relevant_context(
        self, tenant_id: UUID, user_id: UUID, query: str, limit: int = 10
    ) -> str:
        try:
            embedding = await generate_embedding(query)
        except Exception:
            return ""

        memories = await self._repo.search_similar(
            tenant_id=tenant_id,
            user_id=user_id,
            embedding=embedding,
            limit=limit,
            min_similarity=0.72,
        )
        if not memories:
            return ""
        return self._format_context(memories)

    async def persist_fact(
        self,
        tenant_id: UUID,
        user_id: UUID,
        content: str,
        category: str,
        source: str,
        source_ref: Optional[str] = None,
        confidence: float = 1.0,
    ) -> MemoryNode:
        node = MemoryNode(
            tenant_id=tenant_id,
            user_id=user_id,
            content=content,
            category=category,
            source=source,
            source_ref=source_ref,
            confidence=confidence,
        )
        saved = await self._repo.create(node)

        # Queue async embedding generation
        try:
            from app.application.workers.embedding_generation import generate_and_store_embedding
            generate_and_store_embedding.delay(str(saved.id))
        except Exception:
            pass  # Don't fail if Celery not available in dev

        return saved

    async def list_memories(
        self,
        tenant_id: UUID,
        user_id: UUID,
        category: Optional[str] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[MemoryNode], int]:
        return await self._repo.list_by_user(tenant_id, user_id, category, offset, limit)

    async def deactivate_memory(
        self, memory_id: UUID, tenant_id: UUID
    ) -> None:
        node = await self._repo.find_by_id(memory_id, tenant_id)
        if not node:
            raise MemoryNodeNotFoundError(str(memory_id))
        await self._repo.deactivate(memory_id, tenant_id)

    async def search_memories(
        self, tenant_id: UUID, user_id: UUID, query: str, limit: int = 10
    ) -> list[tuple[MemoryNode, float]]:
        embedding = await generate_embedding(query)
        return await self._repo.search_similar(
            tenant_id=tenant_id, user_id=user_id, embedding=embedding,
            limit=limit, min_similarity=0.5,
        )

    def _format_context(self, memories: list[tuple[MemoryNode, float]]) -> str:
        lines = [
            f"- [{m.category.upper()}] {m.content} (confidence: {m.confidence:.1f})"
            for m, _ in memories
        ]
        return "What you know about this user:\n" + "\n".join(lines)
