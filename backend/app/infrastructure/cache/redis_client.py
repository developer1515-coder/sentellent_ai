import redis.asyncio as aioredis
from app.config import settings
from typing import Optional

_redis: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis


async def set_cache(key: str, value: str, expire_seconds: int = 300) -> None:
    r = await get_redis()
    await r.setex(key, expire_seconds, value)


async def get_cache(key: str) -> Optional[str]:
    r = await get_redis()
    return await r.get(key)


async def delete_cache(key: str) -> None:
    r = await get_redis()
    await r.delete(key)
