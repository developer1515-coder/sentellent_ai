from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from typing import Optional

_engine = None
_session_factory = None


def get_engine():
    global _engine
    if _engine is None:
        from app.config import settings
        _engine = create_async_engine(
            settings.DATABASE_URL,
            pool_size=settings.DATABASE_POOL_SIZE,
            max_overflow=settings.DATABASE_MAX_OVERFLOW,
            echo=settings.DEBUG,
            future=True,
        )
    return _engine


def get_session_factory():
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
    return _session_factory


# Lazy engine proxy for use in alembic and lifespan
@property
def engine():
    return get_engine()


async def get_async_session():
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Convenience alias used by Celery workers (contextmanager-style)
class AsyncSessionFactory:
    """Context manager alias so workers can do: async with AsyncSessionFactory() as session:"""
    def __init__(self):
        self._factory = get_session_factory()

    async def __aenter__(self) -> AsyncSession:
        self._session = self._factory()
        return await self._session.__aenter__()

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return await self._session.__aexit__(exc_type, exc_val, exc_tb)
