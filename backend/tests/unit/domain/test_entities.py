import pytest
from uuid import uuid4
from datetime import datetime

from app.domain.entities.tenant import Tenant
from app.domain.entities.user import User
from app.domain.entities.memory import MemoryNode
from app.domain.entities.conversation import Message
from app.domain.entities.oauth_token import OAuthToken


def test_tenant_deactivate():
    tenant = Tenant(name="Test", slug="test")
    assert tenant.is_active is True
    tenant.deactivate()
    assert tenant.is_active is False


def test_user_is_admin():
    user = User(tenant_id=uuid4(), email="a@b.com", google_id="g1", role="admin")
    assert user.is_admin() is True

    user2 = User(tenant_id=uuid4(), email="b@c.com", google_id="g2", role="member")
    assert user2.is_admin() is False


def test_memory_node_invalid_category():
    with pytest.raises(ValueError, match="Invalid category"):
        MemoryNode(
            tenant_id=uuid4(), user_id=uuid4(),
            content="test", category="invalid", source="chat"
        )


def test_memory_node_invalid_source():
    with pytest.raises(ValueError, match="Invalid source"):
        MemoryNode(
            tenant_id=uuid4(), user_id=uuid4(),
            content="test", category="fact", source="unknown"
        )


def test_memory_node_set_embedding():
    node = MemoryNode(
        tenant_id=uuid4(), user_id=uuid4(),
        content="test", category="fact", source="chat"
    )
    embedding = [0.1] * 1536
    node.set_embedding(embedding)
    assert node.embedding == embedding


def test_message_invalid_role():
    with pytest.raises(ValueError, match="Invalid role"):
        Message(
            conversation_id=uuid4(),
            tenant_id=uuid4(),
            role="invalid",
            content="test",
        )


def test_oauth_token_is_expired():
    from datetime import timedelta
    token = OAuthToken(
        user_id=uuid4(), tenant_id=uuid4(), provider="google",
        access_token="a", refresh_token="r",
        expires_at=datetime.utcnow() - timedelta(hours=1),
        scopes=["email"],
    )
    assert token.is_expired() is True


def test_user_record_login():
    user = User(tenant_id=uuid4(), email="a@b.com", google_id="g1")
    assert user.last_login_at is None
    user.record_login()
    assert user.last_login_at is not None
