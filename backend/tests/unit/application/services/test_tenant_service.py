import pytest
from unittest.mock import AsyncMock
from uuid import uuid4

from app.application.services.tenant_service import TenantService
from app.domain.entities.tenant import Tenant
from app.domain.exceptions import DuplicateEntityError, TenantNotFoundError


@pytest.mark.asyncio
async def test_create_tenant_success(mock_tenant_repo):
    mock_tenant_repo.find_by_slug.return_value = None
    created = Tenant(name="Acme", slug="acme")
    mock_tenant_repo.create.return_value = created

    service = TenantService(mock_tenant_repo)
    result = await service.create_tenant("Acme", "acme")

    assert result.slug == "acme"
    mock_tenant_repo.create.assert_called_once()


@pytest.mark.asyncio
async def test_create_tenant_duplicate_slug(mock_tenant_repo):
    existing = Tenant(name="Acme", slug="acme")
    mock_tenant_repo.find_by_slug.return_value = existing

    service = TenantService(mock_tenant_repo)
    with pytest.raises(DuplicateEntityError):
        await service.create_tenant("Acme 2", "acme")


@pytest.mark.asyncio
async def test_get_tenant_not_found(mock_tenant_repo):
    mock_tenant_repo.find_by_id.return_value = None

    service = TenantService(mock_tenant_repo)
    with pytest.raises(TenantNotFoundError):
        await service.get_tenant(uuid4())
