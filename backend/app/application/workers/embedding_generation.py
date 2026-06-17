import asyncio
from uuid import UUID

from app.application.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    name="workers.generate_embedding",
)
def generate_and_store_embedding(self, memory_node_id: str) -> dict:
    """
    Fetch a MemoryNode without embedding, generate the embedding via OpenAI,
    and persist it back to the database.
    """
    try:
        return asyncio.run(_generate_embedding_async(memory_node_id))
    except Exception as exc:
        raise self.retry(exc=exc)


async def _generate_embedding_async(memory_node_id: str) -> dict:
    from sqlalchemy.ext.asyncio import AsyncSession
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.memory_repository import MemoryRepository
    from app.infrastructure.llm.openai_client import generate_embedding

    async with AsyncSessionFactory() as session:
        repo = MemoryRepository(session)
        # Find node across any tenant (internal task)
        from app.infrastructure.db.models.memory_node_model import MemoryNodeModel
        from sqlalchemy import select
        result = await session.execute(
            select(MemoryNodeModel).where(
                MemoryNodeModel.id == UUID(memory_node_id)
            )
        )
        model = result.scalar_one_or_none()
        if not model or model.embedding is not None:
            return {"status": "skipped", "id": memory_node_id}

        embedding = await generate_embedding(model.content)
        await repo.update_embedding(UUID(memory_node_id), embedding)
        await session.commit()

    return {"status": "done", "id": memory_node_id}
