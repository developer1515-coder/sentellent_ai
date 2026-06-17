from abc import ABC, abstractmethod
from uuid import UUID
from typing import Optional
from app.domain.entities.memory import MemoryNode


class IMemoryRepository(ABC):

    @abstractmethod
    async def create(self, node: MemoryNode) -> MemoryNode: ...

    @abstractmethod
    async def find_by_id(self, id: UUID, tenant_id: UUID) -> Optional[MemoryNode]: ...

    @abstractmethod
    async def search_similar(
        self,
        tenant_id: UUID,
        user_id: UUID,
        embedding: list[float],
        limit: int = 10,
        min_similarity: float = 0.7,
    ) -> list[tuple[MemoryNode, float]]: ...

    @abstractmethod
    async def update(self, node: MemoryNode) -> MemoryNode: ...

    @abstractmethod
    async def deactivate(self, id: UUID, tenant_id: UUID) -> None: ...

    @abstractmethod
    async def list_by_user(
        self,
        tenant_id: UUID,
        user_id: UUID,
        category: Optional[str] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[MemoryNode], int]: ...

    @abstractmethod
    async def update_embedding(self, id: UUID, embedding: list[float]) -> None: ...
