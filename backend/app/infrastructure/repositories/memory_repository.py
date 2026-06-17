from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, update
from sqlalchemy.orm import selectinload
from uuid import UUID
from typing import Optional

from app.domain.entities.memory import MemoryNode
from app.domain.repositories.i_memory_repository import IMemoryRepository
from app.infrastructure.db.models.memory_node_model import MemoryNodeModel
from app.infrastructure.db.models.user_model import UserModel


class MemoryRepository(IMemoryRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: MemoryNodeModel) -> MemoryNode:
        return MemoryNode(
            id=model.id, tenant_id=model.tenant_id, user_id=model.user_id,
            content=model.content, category=model.category, source=model.source,
            source_ref=model.source_ref,
            embedding=list(model.embedding) if model.embedding is not None else None,
            confidence=model.confidence, decay_factor=model.decay_factor,
            tags=list(model.tags or []), is_active=model.is_active,
            created_at=model.created_at, updated_at=model.updated_at,
        )

    async def create(self, node: MemoryNode) -> MemoryNode:
        model = MemoryNodeModel(
            id=node.id, tenant_id=node.tenant_id, user_id=node.user_id,
            content=node.content, category=node.category, source=node.source,
            source_ref=node.source_ref, confidence=node.confidence,
            decay_factor=node.decay_factor, tags=node.tags, is_active=node.is_active,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def find_by_id(self, id: UUID, tenant_id: UUID) -> Optional[MemoryNode]:
        result = await self._session.execute(
            select(MemoryNodeModel).where(
                and_(MemoryNodeModel.id == id, MemoryNodeModel.tenant_id == tenant_id)
            )
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def search_similar(
        self,
        tenant_id: UUID,
        user_id: UUID,
        embedding: list[float],
        limit: int = 10,
        min_similarity: float = 0.7,
    ) -> list[tuple[MemoryNode, float]]:
        from pgvector.sqlalchemy import Vector
        from sqlalchemy import cast, literal
        # cosine similarity = 1 - cosine_distance
        distance_col = MemoryNodeModel.embedding.cosine_distance(embedding)
        result = await self._session.execute(
            select(MemoryNodeModel, (1 - distance_col).label("similarity"))
            .where(
                and_(
                    MemoryNodeModel.tenant_id == tenant_id,
                    MemoryNodeModel.user_id == user_id,
                    MemoryNodeModel.is_active == True,
                    MemoryNodeModel.embedding.is_not(None),
                    (1 - distance_col) >= min_similarity,
                )
            )
            .order_by(distance_col)
            .limit(limit)
        )
        rows = result.all()
        return [(self._to_entity(row[0]), float(row[1])) for row in rows]

    async def update(self, node: MemoryNode) -> MemoryNode:
        result = await self._session.execute(
            select(MemoryNodeModel).where(
                and_(MemoryNodeModel.id == node.id, MemoryNodeModel.tenant_id == node.tenant_id)
            )
        )
        model = result.scalar_one_or_none()
        if not model:
            raise ValueError(f"MemoryNode {node.id} not found")
        model.content = node.content
        model.confidence = node.confidence
        model.decay_factor = node.decay_factor
        model.tags = node.tags
        model.is_active = node.is_active
        await self._session.flush()
        await self._session.refresh(model)
        return self._to_entity(model)

    async def deactivate(self, id: UUID, tenant_id: UUID) -> None:
        await self._session.execute(
            update(MemoryNodeModel)
            .where(and_(MemoryNodeModel.id == id, MemoryNodeModel.tenant_id == tenant_id))
            .values(is_active=False)
        )
        await self._session.flush()

    async def list_by_user(
        self,
        tenant_id: UUID,
        user_id: UUID,
        category: Optional[str] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[MemoryNode], int]:
        filters = [
            MemoryNodeModel.tenant_id == tenant_id,
            MemoryNodeModel.user_id == user_id,
            MemoryNodeModel.is_active == True,
        ]
        if category:
            filters.append(MemoryNodeModel.category == category)

        count = await self._session.execute(
            select(func.count(MemoryNodeModel.id)).where(and_(*filters))
        )
        result = await self._session.execute(
            select(MemoryNodeModel).where(and_(*filters))
            .order_by(MemoryNodeModel.created_at.desc())
            .offset(offset).limit(limit)
        )
        return [self._to_entity(m) for m in result.scalars().all()], count.scalar_one()

    async def update_embedding(self, id: UUID, embedding: list[float]) -> None:
        await self._session.execute(
            update(MemoryNodeModel)
            .where(MemoryNodeModel.id == id)
            .values(embedding=embedding)
        )
        await self._session.flush()
