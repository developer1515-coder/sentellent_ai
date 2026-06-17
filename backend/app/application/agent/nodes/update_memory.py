from langchain_core.messages import ToolMessage
from app.application.agent.state import AgentState


async def update_memory_node(state: AgentState) -> dict:
    """
    After tool execution: queue Celery tasks to extract facts from tool results.
    This node is non-blocking — Celery handles the async persistence.
    """
    tool_results = [
        msg for msg in state["messages"]
        if isinstance(msg, ToolMessage)
    ]

    if not tool_results:
        return {"tool_call_count": state.get("tool_call_count", 0) + 1}

    try:
        from app.application.workers.memory_extraction import extract_and_store_facts

        for result in tool_results:
            if result.content and len(str(result.content)) > 50:
                extract_and_store_facts.delay(
                    tenant_id=state["tenant_id"],
                    user_id=state["user_id"],
                    content=str(result.content)[:3000],
                    source="action",
                    source_ref=state.get("conversation_id"),
                )
    except Exception:
        pass  # Don't fail the agent if Celery is unavailable

    return {
        "tool_call_count": state.get("tool_call_count", 0) + 1,
        "last_tool_used": tool_results[-1].name if tool_results else None,
    }
