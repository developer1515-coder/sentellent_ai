from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.db.session import get_async_session


async def get_db_session() -> AsyncSession:
    async for session in get_async_session():
        yield session
