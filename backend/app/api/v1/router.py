from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.tenants import router as tenants_router
from app.api.v1.users import router as users_router
from app.api.v1.profiles import router as profiles_router
from app.api.v1.integrations import router as integrations_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.gmail import router as gmail_router
from app.api.v1.calendar import router as calendar_router
from app.api.v1.memory import router as memory_router

router = APIRouter()

router.include_router(health_router)
router.include_router(auth_router)
router.include_router(tenants_router)
router.include_router(users_router)
router.include_router(profiles_router)
router.include_router(integrations_router)
router.include_router(conversations_router)
router.include_router(gmail_router)
router.include_router(calendar_router)
router.include_router(memory_router)
