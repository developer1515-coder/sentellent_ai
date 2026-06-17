import json
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from uuid import UUID
from typing import AsyncGenerator

from app.api.dependencies.services import (
    get_conversation_service, get_memory_service, get_profile_service
)
from app.api.dependencies.auth import get_current_user
from app.api.dependencies.db import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession
from app.application.services.conversation_service import ConversationService
from app.application.services.memory_service import MemoryService
from app.application.services.profile_service import ProfileService
from app.api.schemas.conversation import CreateConversationRequest, SendMessageRequest
from app.api.schemas.common import success_response
from app.domain.entities.user import User
from app.domain.entities.conversation import Message

router = APIRouter(prefix="/conversations", tags=["Conversations"])


def _serialize_conv(c) -> dict:
    return {
        "id": str(c.id), "tenant_id": str(c.tenant_id), "user_id": str(c.user_id),
        "title": c.title, "is_archived": c.is_archived,
        "created_at": c.created_at.isoformat(), "updated_at": c.updated_at.isoformat(),
    }

def _serialize_msg(m: Message) -> dict:
    return {
        "id": str(m.id), "conversation_id": str(m.conversation_id),
        "role": m.role, "content": m.content,
        "tool_calls": m.tool_calls, "created_at": m.created_at.isoformat(),
    }


@router.post("", status_code=201, summary="Start a new conversation")
async def create_conversation(
    request: Request,
    body: CreateConversationRequest,
    current_user: User = Depends(get_current_user),
    conv_service: ConversationService = Depends(get_conversation_service),
):
    conv = await conv_service.create_conversation(
        current_user.tenant_id, current_user.id, body.title
    )
    return success_response(
        _serialize_conv(conv),
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.get("", summary="List conversations (paginated)")
async def list_conversations(
    request: Request,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    conv_service: ConversationService = Depends(get_conversation_service),
):
    convs, total = await conv_service.list_conversations(
        current_user.tenant_id, current_user.id, offset, limit
    )
    return success_response(
        [_serialize_conv(c) for c in convs],
        request_id=getattr(request.state, "correlation_id", ""),
        total=total, offset=offset, limit=limit,
    )


@router.get("/{conversation_id}", summary="Get conversation metadata")
async def get_conversation(
    request: Request,
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    conv_service: ConversationService = Depends(get_conversation_service),
):
    conv = await conv_service.get_conversation(
        conversation_id, current_user.tenant_id, current_user.id
    )
    return success_response(
        _serialize_conv(conv),
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.delete("/{conversation_id}", status_code=204, summary="Archive conversation")
async def archive_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    conv_service: ConversationService = Depends(get_conversation_service),
):
    await conv_service.archive_conversation(
        conversation_id, current_user.tenant_id, current_user.id
    )


@router.get("/{conversation_id}/messages", summary="Get message history (paginated)")
async def get_messages(
    request: Request,
    conversation_id: UUID,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    conv_service: ConversationService = Depends(get_conversation_service),
):
    messages, total = await conv_service.get_messages(
        conversation_id, current_user.tenant_id, offset, limit
    )
    return success_response(
        [_serialize_msg(m) for m in messages],
        request_id=getattr(request.state, "correlation_id", ""),
        total=total, offset=offset, limit=limit,
    )


@router.post("/{conversation_id}/messages", summary="Send message (Server-Sent Events stream)")
async def send_message(
    request: Request,
    conversation_id: UUID,
    body: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    conv_service: ConversationService = Depends(get_conversation_service),
    memory_service: MemoryService = Depends(get_memory_service),
    profile_service: ProfileService = Depends(get_profile_service),
    db: AsyncSession = Depends(get_db_session),
):
    # Validate conversation belongs to user
    await conv_service.get_conversation(
        conversation_id, current_user.tenant_id, current_user.id
    )

    # Persist user message
    user_msg = Message(
        conversation_id=conversation_id,
        tenant_id=current_user.tenant_id,
        role="user",
        content=body.content,
    )
    await conv_service.save_message(user_msg)
    await db.commit()

    return StreamingResponse(
        _stream_agent_response(
            conversation_id=conversation_id,
            user_content=body.content,
            current_user=current_user,
            conv_service=conv_service,
            memory_service=memory_service,
            profile_service=profile_service,
            db=db,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


async def _stream_agent_response(
    conversation_id: UUID,
    user_content: str,
    current_user: User,
    conv_service: ConversationService,
    memory_service: MemoryService,
    profile_service: ProfileService,
    db: AsyncSession,
) -> AsyncGenerator[str, None]:
    from langchain_core.messages import HumanMessage
    from app.application.agent.graph import get_graph
    from app.application.agent.user_context import set_user_context

    # Inject user identity so tools can read it without the LLM having to ask
    set_user_context(str(current_user.id), str(current_user.tenant_id))

    try:
        # Retrieve memory and profile context
        memory_context = await memory_service.retrieve_relevant_context(
            current_user.tenant_id, current_user.id, user_content
        )
        profile = await profile_service.get_profile(current_user.id, current_user.tenant_id)
        profile_parts = []
        if profile:
            if profile.communication_style:
                profile_parts.append(f"Communication style: {profile.communication_style}")
            if profile.timezone:
                profile_parts.append(f"Timezone: {profile.timezone}")
            if profile.work_hours_start:
                profile_parts.append(f"Work hours: {profile.work_hours_start}–{profile.work_hours_end}")
        profile_context = "\n".join(profile_parts)

        graph = get_graph()
        config = {"configurable": {"thread_id": str(conversation_id)}}

        initial_state = {
            "messages": [HumanMessage(content=user_content)],
            "tenant_id": str(current_user.tenant_id),
            "user_id": str(current_user.id),
            "conversation_id": str(conversation_id),
            "memory_context": memory_context,
            "profile_context": profile_context,
            "tool_call_count": 0,
            "last_tool_used": None,
            "tool_results_for_memory": [],
        }

        full_response = ""

        async for event in graph.astream_events(initial_state, config=config, version="v2"):
            kind = event.get("event", "")

            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    token = chunk.content
                    full_response += token
                    yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            elif kind == "on_tool_start":
                tool_name = event.get("name", "")
                yield f"data: {json.dumps({'type': 'tool_call', 'tool': tool_name, 'status': 'running'})}\n\n"

            elif kind == "on_tool_end":
                tool_name = event.get("name", "")
                yield f"data: {json.dumps({'type': 'tool_call', 'tool': tool_name, 'status': 'done'})}\n\n"

        # Persist assistant message
        if full_response:
            assistant_msg = Message(
                conversation_id=conversation_id,
                tenant_id=current_user.tenant_id,
                role="assistant",
                content=full_response,
            )
            await conv_service.save_message(assistant_msg)
            await db.commit()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
