from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.middleware.correlation_id import CorrelationIdMiddleware
from app.api.middleware.error_handler import register_exception_handlers
from app.api.v1.router import router as v1_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — engine created lazily on first DB call
    yield
    # Shutdown — dispose engine if it was created
    from app.infrastructure.db.session import _engine
    if _engine is not None:
        await _engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url=f"{settings.BASE_PATH}/docs",
        redoc_url=f"{settings.BASE_PATH}/redoc",
        openapi_url=f"{settings.BASE_PATH}/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Correlation ID middleware
    app.add_middleware(CorrelationIdMiddleware)

    # Global exception handlers
    register_exception_handlers(app)

    # Routers
    app.include_router(v1_router, prefix=f"{settings.BASE_PATH}/v1")

    return app


app = create_app()
