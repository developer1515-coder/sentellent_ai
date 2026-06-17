from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.db import get_db_session
from app.infrastructure.repositories.tenant_repository import TenantRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.repositories.profile_repository import ProfileRepository
from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
from app.infrastructure.repositories.conversation_repository import ConversationRepository
from app.infrastructure.repositories.memory_repository import MemoryRepository
from app.application.services.tenant_service import TenantService
from app.application.services.auth_service import AuthService
from app.application.services.user_service import UserService
from app.application.services.profile_service import ProfileService
from app.application.services.conversation_service import ConversationService
from app.application.services.memory_service import MemoryService
from app.application.services.gmail_service import GmailService
from app.application.services.calendar_service import CalendarService


# --- Repository providers ---

def get_tenant_repo(session: AsyncSession = Depends(get_db_session)) -> TenantRepository:
    return TenantRepository(session)

def get_user_repo(session: AsyncSession = Depends(get_db_session)) -> UserRepository:
    return UserRepository(session)

def get_profile_repo(session: AsyncSession = Depends(get_db_session)) -> ProfileRepository:
    return ProfileRepository(session)

def get_token_repo(session: AsyncSession = Depends(get_db_session)) -> OAuthTokenRepository:
    return OAuthTokenRepository(session)

def get_conversation_repo(session: AsyncSession = Depends(get_db_session)) -> ConversationRepository:
    return ConversationRepository(session)

def get_memory_repo(session: AsyncSession = Depends(get_db_session)) -> MemoryRepository:
    return MemoryRepository(session)


# --- Service providers ---

def get_tenant_service(
    tenant_repo: TenantRepository = Depends(get_tenant_repo),
) -> TenantService:
    return TenantService(tenant_repo)

def get_auth_service(
    user_repo: UserRepository = Depends(get_user_repo),
    tenant_repo: TenantRepository = Depends(get_tenant_repo),
    token_repo: OAuthTokenRepository = Depends(get_token_repo),
    profile_repo: ProfileRepository = Depends(get_profile_repo),
) -> AuthService:
    return AuthService(user_repo, tenant_repo, token_repo, profile_repo)

def get_user_service(
    user_repo: UserRepository = Depends(get_user_repo),
) -> UserService:
    return UserService(user_repo)

def get_profile_service(
    profile_repo: ProfileRepository = Depends(get_profile_repo),
) -> ProfileService:
    return ProfileService(profile_repo)

def get_conversation_service(
    conv_repo: ConversationRepository = Depends(get_conversation_repo),
) -> ConversationService:
    return ConversationService(conv_repo)

def get_memory_service(
    memory_repo: MemoryRepository = Depends(get_memory_repo),
) -> MemoryService:
    return MemoryService(memory_repo)

def get_gmail_service(
    token_repo: OAuthTokenRepository = Depends(get_token_repo),
) -> GmailService:
    return GmailService(token_repo)

def get_calendar_service(
    token_repo: OAuthTokenRepository = Depends(get_token_repo),
) -> CalendarService:
    return CalendarService(token_repo)
