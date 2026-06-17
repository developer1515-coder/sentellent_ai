from typing import Annotated, Optional, Any
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class AgentState(TypedDict):
    # Core conversation messages (LangGraph manages this list)
    messages: Annotated[list[BaseMessage], add_messages]

    # Tenant / user context (injected per request, not mutated)
    tenant_id: str
    user_id: str
    conversation_id: str

    # Memory context string injected before each reasoning step
    memory_context: str

    # Profile context injected from DB
    profile_context: str

    # Track tool usage for memory extraction
    tool_call_count: int
    last_tool_used: Optional[str]

    # Collected tool results for memory update node
    tool_results_for_memory: list[dict[str, Any]]
