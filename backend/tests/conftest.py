import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4
from datetime import datetime

from app.domain.entities.tenant import Tenant
from app.domain.entities.user import User
from app.domain.entities.profile import UserProfile
from app.domain.entities.memory import MemoryNode
from app.domain.entities.conversation import Conversation, Message


@pytest.fixture
def tenant() -> Tenant:
    return Tenant(id=uuid4(), name="Test Corp", slug="test-corp", plan="pro")


@pytest.fixture
def user(tenant: Tenant) -> User:
    return User(
        id=uuid4(),
        tenant_id=tenant.id,
        email="test@testcorp.com",
        google_id="google_123",
        name="Test User",
        role="owner",
    )


@pytest.fixture
def profile(user: User) -> UserProfile:
    return UserProfile(
        id=uuid4(),
        user_id=user.id,
        tenant_id=user.tenant_id,
        display_name="Test User",
        communication_style="professional",
    )


@pytest.fixture
def conversation(user: User, tenant: Tenant) -> Conversation:
    return Conversation(
        id=uuid4(),
        tenant_id=tenant.id,
        user_id=user.id,
        title="Test Conversation",
    )


@pytest.fixture
def memory_node(user: User, tenant: Tenant) -> MemoryNode:
    return MemoryNode(
        id=uuid4(),
        tenant_id=tenant.id,
        user_id=user.id,
        content="User prefers formal email tone",
        category="preference",
        source="chat",
        confidence=0.95,
    )


@pytest.fixture
def mock_tenant_repo():
    repo = AsyncMock()
    return repo


@pytest.fixture
def mock_user_repo():
    repo = AsyncMock()
    return repo


@pytest.fixture
def mock_memory_repo():
    repo = AsyncMock()
    return repo


@pytest.fixture
def mock_conversation_repo():
    repo = AsyncMock()
    return repo
