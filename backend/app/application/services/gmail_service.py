import base64
import email as email_lib
from email.mime.text import MIMEText
from uuid import UUID
from datetime import datetime
from typing import Optional

from app.domain.repositories.i_oauth_token_repository import IOAuthTokenRepository
from app.domain.exceptions import OAuthTokenNotFoundError, OAuthTokenExpiredError
from app.infrastructure.google.gmail_client import GmailClient
from app.infrastructure.google import oauth_client
from app.infrastructure.security.token_encryptor import decrypt_token


class GmailService:
    def __init__(self, token_repo: IOAuthTokenRepository):
        self._token_repo = token_repo

    async def _get_client(self, user_id: UUID, tenant_id: UUID) -> GmailClient:
        token = await self._token_repo.find_by_user_and_provider(user_id, "google", tenant_id)
        if not token:
            raise OAuthTokenNotFoundError(str(user_id), "google")

        if token.is_expired():
            new_access_token, new_expiry = oauth_client.refresh_access_token(token.refresh_token)
            token.refresh(new_access_token, new_expiry)
            await self._token_repo.update(token)

        creds = oauth_client.build_credentials(token.access_token, token.refresh_token)
        return GmailClient(creds)

    async def get_inbox(
        self, user_id: UUID, tenant_id: UUID, max_results: int = 20
    ) -> list[dict]:
        client = await self._get_client(user_id, tenant_id)
        messages_meta = client.list_messages(max_results=max_results, label_ids=["INBOX"])
        results = []
        for meta in messages_meta[:max_results]:
            msg = client.get_message(meta["id"])
            headers = client.extract_headers(msg)
            results.append({
                "id": msg["id"],
                "thread_id": msg.get("threadId"),
                "subject": headers.get("subject", "(no subject)"),
                "from": headers.get("from", ""),
                "date": headers.get("date", ""),
                "snippet": msg.get("snippet", ""),
                "labels": msg.get("labelIds", []),
            })
        return results

    async def get_thread(self, user_id: UUID, tenant_id: UUID, message_id: str) -> dict:
        client = await self._get_client(user_id, tenant_id)
        msg = client.get_message(message_id)
        headers = client.extract_headers(msg)
        body = client.extract_body(msg)
        return {
            "id": msg["id"],
            "thread_id": msg.get("threadId"),
            "subject": headers.get("subject", ""),
            "from": headers.get("from", ""),
            "to": headers.get("to", ""),
            "date": headers.get("date", ""),
            "body": body,
            "labels": msg.get("labelIds", []),
        }

    async def send_email(
        self,
        user_id: UUID,
        tenant_id: UUID,
        to: str,
        subject: str,
        body: str,
        thread_id: Optional[str] = None,
    ) -> dict:
        client = await self._get_client(user_id, tenant_id)
        mime_msg = MIMEText(body)
        mime_msg["to"] = to
        mime_msg["subject"] = subject
        raw = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode()
        return client.send_message(raw)

    async def create_draft(
        self, user_id: UUID, tenant_id: UUID, to: str, subject: str, body: str
    ) -> dict:
        client = await self._get_client(user_id, tenant_id)
        mime_msg = MIMEText(body)
        mime_msg["to"] = to
        mime_msg["subject"] = subject
        raw = base64.urlsafe_b64encode(mime_msg.as_bytes()).decode()
        return client.create_draft(raw)

    async def trigger_sync(self, user_id: UUID, tenant_id: UUID) -> str:
        try:
            from app.application.workers.email_ingestion import ingest_user_emails
            task = ingest_user_emails.delay(str(user_id), str(tenant_id))
            return task.id
        except Exception as e:
            return "sync-queued"
