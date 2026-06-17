from fastapi import APIRouter, Depends, Query, Request
from uuid import UUID

from app.api.dependencies.services import get_memory_service
from app.api.dependencies.auth import get_current_user
from app.application.services.memory_service import MemoryService
from app.api.schemas.memory import UpdateMemoryRequest, MemorySearchRequest
from app.api.schemas.common import success_response
from app.domain.entities.user import User
from app.domain.entities.memory import MemoryNode

router = APIRouter(prefix="/memory", tags=["Memory"])


def _serialize_node(node: MemoryNode) -> dict:
    return {
        "id": str(node.id),
        "user_id": str(node.user_id),
        "tenant_id": str(node.tenant_id),
        "content": node.content,
        "category": node.category,
        "source": node.source,
        "source_ref": node.source_ref,
        "confidence": node.confidence,
        "tags": node.tags,
        "is_active": node.is_active,
        "created_at": node.created_at.isoformat(),
        "updated_at": node.updated_at.isoformat(),
    }


@router.get("", summary="List memory nodes (paginated, filterable by category)")
async def list_memories(
    request: Request,
    category: str = Query(None, description="Filter by category: preference|fact|context|style|task"),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    memory_service: MemoryService = Depends(get_memory_service),
):
    nodes, total = await memory_service.list_memories(
        current_user.tenant_id, current_user.id, category, offset, limit
    )
    return success_response(
        [_serialize_node(n) for n in nodes],
        request_id=getattr(request.state, "correlation_id", ""),
        total=total, offset=offset, limit=limit,
    )


@router.get("/search", summary="Semantic search over memory graph")
async def search_memories(
    request: Request,
    query: str = Query(..., min_length=3),
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    memory_service: MemoryService = Depends(get_memory_service),
):
    results = await memory_service.search_memories(
        current_user.tenant_id, current_user.id, query, limit
    )
    return success_response(
        [{"memory": _serialize_node(n), "similarity": round(score, 4)} for n, score in results],
        request_id=getattr(request.state, "correlation_id", ""),
    )


@router.delete("/{memory_id}", status_code=204, summary="Deactivate a memory node")
async def deactivate_memory(
    memory_id: UUID,
    current_user: User = Depends(get_current_user),
    memory_service: MemoryService = Depends(get_memory_service),
):
    await memory_service.deactivate_memory(memory_id, current_user.tenant_id)
