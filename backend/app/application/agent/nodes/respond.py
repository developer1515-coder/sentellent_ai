from app.application.agent.state import AgentState


async def respond_node(state: AgentState) -> dict:
    """
    Terminal node: the last assistant message is already in state['messages'].
    Optionally extract facts from the full conversation for memory.
    """
    messages = state.get("messages", [])
    if not messages:
        return {}

    # Queue fact extraction from the user's last message (captures preferences stated in chat)
    try:
        user_messages = [m for m in messages if hasattr(m, "type") and m.type == "human"]
        if user_messages:
            last_user_msg = user_messages[-1].content
            if len(last_user_msg) > 30:
                from app.application.workers.memory_extraction import extract_and_store_facts
                extract_and_store_facts.delay(
                    tenant_id=state["tenant_id"],
                    user_id=state["user_id"],
                    content=last_user_msg,
                    source="chat",
                    source_ref=state.get("conversation_id"),
                )
    except Exception:
        pass

    return {}
