from app.application.agent.state import AgentState
from app.application.services.memory_service import MemoryService
from app.application.services.profile_service import ProfileService
from uuid import UUID


async def retrieve_memory_node(
    state: AgentState,
    memory_service: MemoryService,
    profile_service: ProfileService,
) -> dict:
    """
    Phase 5 node: retrieve relevant memories from pgvector before each reasoning step.
    Also injects user profile context.
    """
    messages = state.get("messages", [])
    if not messages:
        return {"memory_context": "", "profile_context": ""}

    # Get the last user message as the query
    last_user_content = ""
    for msg in reversed(messages):
        if hasattr(msg, "type") and msg.type == "human":
            last_user_content = msg.content
            break
    if not last_user_content:
        return {"memory_context": "", "profile_context": ""}

    tenant_id = UUID(state["tenant_id"])
    user_id = UUID(state["user_id"])

    memory_context = await memory_service.retrieve_relevant_context(
        tenant_id=tenant_id,
        user_id=user_id,
        query=last_user_content,
        limit=10,
    )

    # Build profile context
    profile = await profile_service.get_profile(user_id, tenant_id)
    profile_context = ""
    if profile:
        parts = []
        if profile.communication_style:
            parts.append(f"Communication style: {profile.communication_style}")
        if profile.timezone:
            parts.append(f"Timezone: {profile.timezone}")
        if profile.work_hours_start and profile.work_hours_end:
            parts.append(f"Work hours: {profile.work_hours_start} – {profile.work_hours_end}")
        if profile.avoid_meeting_times:
            avoid = ", ".join(
                f"{t.get('day', '')} {t.get('time', '')}" for t in profile.avoid_meeting_times
            )
            parts.append(f"Avoid meeting times: {avoid}")
        if profile.email_signature:
            parts.append(f"Email signature: {profile.email_signature}")
        profile_context = "\n".join(parts)

    return {"memory_context": memory_context, "profile_context": profile_context}
