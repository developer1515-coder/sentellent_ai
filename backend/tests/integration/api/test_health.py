import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_health_endpoint():
    with patch("app.api.v1.health.get_db_session") as mock_db, \
         patch("app.infrastructure.cache.redis_client.get_redis") as mock_redis:

        mock_session = AsyncMock()
        mock_session.execute = AsyncMock()
        mock_db.return_value = mock_session

        mock_r = AsyncMock()
        mock_r.ping = AsyncMock(return_value=True)
        mock_redis.return_value = mock_r

        from app.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "dependencies" in data
