from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from datetime import datetime

from app.domain.exceptions import (
    DomainException, EntityNotFoundError, DuplicateEntityError,
    UnauthorizedError, ForbiddenError, InvalidTokenError,
    RateLimitError, ExternalServiceError,
)


def _error_response(request: Request, status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "data": None,
            "error": {"code": code, "message": message},
            "meta": {
                "request_id": getattr(request.state, "correlation_id", "unknown"),
                "timestamp": datetime.utcnow().isoformat() + "Z",
            },
        },
    )


def register_exception_handlers(app: FastAPI) -> None:

    @app.exception_handler(EntityNotFoundError)
    async def not_found_handler(request: Request, exc: EntityNotFoundError):
        return _error_response(request, 404, exc.code, exc.message)

    @app.exception_handler(DuplicateEntityError)
    async def duplicate_handler(request: Request, exc: DuplicateEntityError):
        return _error_response(request, 409, exc.code, exc.message)

    @app.exception_handler(UnauthorizedError)
    async def unauthorized_handler(request: Request, exc: UnauthorizedError):
        return _error_response(request, 401, exc.code, exc.message)

    @app.exception_handler(ForbiddenError)
    async def forbidden_handler(request: Request, exc: ForbiddenError):
        return _error_response(request, 403, exc.code, exc.message)

    @app.exception_handler(InvalidTokenError)
    async def invalid_token_handler(request: Request, exc: InvalidTokenError):
        return _error_response(request, 401, exc.code, exc.message)

    @app.exception_handler(RateLimitError)
    async def rate_limit_handler(request: Request, exc: RateLimitError):
        return _error_response(request, 429, exc.code, exc.message)

    @app.exception_handler(ExternalServiceError)
    async def external_service_handler(request: Request, exc: ExternalServiceError):
        return _error_response(request, 502, exc.code, exc.message)

    @app.exception_handler(DomainException)
    async def domain_exception_handler(request: Request, exc: DomainException):
        return _error_response(request, 400, exc.code, exc.message)

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        return _error_response(request, 500, "INTERNAL_ERROR", "An unexpected error occurred")
