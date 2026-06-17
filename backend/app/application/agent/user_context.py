"""
Per-request context variables for the agent.

These are set in the API layer before the graph runs and read by tools
so the LLM never needs to ask the user for their IDs.
"""
from contextvars import ContextVar

_user_id: ContextVar[str] = ContextVar("user_id", default="")
_tenant_id: ContextVar[str] = ContextVar("tenant_id", default="")


def set_user_context(user_id: str, tenant_id: str) -> None:
    _user_id.set(user_id)
    _tenant_id.set(tenant_id)


def get_user_id() -> str:
    return _user_id.get()


def get_tenant_id() -> str:
    return _tenant_id.get()
