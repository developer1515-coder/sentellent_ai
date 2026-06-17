from pydantic import BaseModel
from typing import Any, Generic, Optional, TypeVar
from datetime import datetime

T = TypeVar("T")


class PaginationMeta(BaseModel):
    total: int
    offset: int
    limit: int


class ResponseMeta(BaseModel):
    request_id: str = ""
    timestamp: str = ""
    pagination: Optional[PaginationMeta] = None


class ApiResponse(BaseModel, Generic[T]):
    data: Optional[T] = None
    error: Optional[dict[str, Any]] = None
    meta: ResponseMeta = ResponseMeta()


def success_response(
    data: Any,
    request_id: str = "",
    total: Optional[int] = None,
    offset: Optional[int] = None,
    limit: Optional[int] = None,
) -> dict:
    meta = {
        "request_id": request_id,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    if total is not None:
        meta["pagination"] = {"total": total, "offset": offset or 0, "limit": limit or 20}
    return {"data": data, "error": None, "meta": meta}
