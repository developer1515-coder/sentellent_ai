import asyncio
from app.application.workers.celery_app import celery_app


@celery_app.task(name="app.application.workers.scheduled_sync.sync_all_gmail")
def sync_all_gmail() -> dict:
    """Periodic task: sync Gmail for all users who have a valid Google OAuth token."""
    return asyncio.run(_sync_all_async())


async def _sync_all_async() -> dict:
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.workers.email_ingestion import ingest_user_emails

    async with AsyncSessionFactory() as session:
        token_repo = OAuthTokenRepository(session)
        tokens = await token_repo.list_valid_by_provider("google")

    queued = 0
    for token in tokens:
        ingest_user_emails.delay(str(token.user_id), str(token.tenant_id))
        queued += 1

    return {"status": "queued", "users": queued}
