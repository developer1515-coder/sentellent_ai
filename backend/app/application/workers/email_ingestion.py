import asyncio
from uuid import UUID

from app.application.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    name="workers.ingest_email",
)
def ingest_user_emails(self, user_id: str, tenant_id: str, max_results: int = 20) -> dict:
    try:
        return asyncio.run(_ingest_emails_async(user_id, tenant_id, max_results))
    except Exception as exc:
        raise self.retry(exc=exc)


async def _ingest_emails_async(user_id: str, tenant_id: str, max_results: int) -> dict:
    from uuid import UUID
    from sqlalchemy import select, and_
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.infrastructure.db.models.email_ingestion_log_model import EmailIngestionLogModel
    from app.infrastructure.google import oauth_client
    from app.infrastructure.google.gmail_client import GmailClient
    from app.application.workers.memory_extraction import extract_and_store_facts
    from datetime import datetime

    uid = UUID(user_id)
    tid = UUID(tenant_id)

    async with AsyncSessionFactory() as session:
        token_repo = OAuthTokenRepository(session)
        token = await token_repo.find_by_user_and_provider(uid, "google", tid)
        if not token:
            return {"status": "no_token"}

        if token.is_expired():
            new_access, new_expiry = oauth_client.refresh_access_token(token.refresh_token)
            token.refresh(new_access, new_expiry)
            await token_repo.update(token)
            await session.commit()

        creds = oauth_client.build_credentials(token.access_token, token.refresh_token)
        client = GmailClient(creds)
        messages = client.list_messages(max_results=max_results, label_ids=["INBOX"])

        ingested = 0
        for msg_meta in messages:
            msg_id = msg_meta["id"]
            # Check if already ingested
            existing = await session.execute(
                select(EmailIngestionLogModel).where(
                    and_(
                        EmailIngestionLogModel.user_id == uid,
                        EmailIngestionLogModel.gmail_message_id == msg_id,
                    )
                )
            )
            if existing.scalar_one_or_none():
                continue

            # Log as pending
            log = EmailIngestionLogModel(
                tenant_id=tid, user_id=uid,
                gmail_message_id=msg_id, status="processing",
            )
            session.add(log)
            await session.commit()

            try:
                full_msg = client.get_message(msg_id)
                headers = client.extract_headers(full_msg)
                body = client.extract_body(full_msg)
                content = f"Subject: {headers.get('subject', '')}\nFrom: {headers.get('from', '')}\n\n{body}"

                # Queue memory extraction async
                extract_and_store_facts.delay(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    content=content,
                    source="email",
                    source_ref=msg_id,
                )

                log.status = "done"
                log.processed_at = datetime.utcnow()
                ingested += 1
            except Exception as e:
                log.status = "failed"
                log.error_message = str(e)[:500]

            await session.commit()

    return {"status": "done", "ingested": ingested}
