from langchain_core.tools import tool
from typing import Optional


@tool
async def fetch_inbox(max_results: int = 10) -> str:
    """
    Fetch the user's Gmail inbox. Returns a summary of recent emails.
    Use when the user asks about their emails, inbox, or messages.

    Args:
        max_results: Number of emails to fetch (default 10, max 20)
    """
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.services.gmail_service import GmailService
    from app.application.agent.user_context import get_user_id, get_tenant_id
    from uuid import UUID

    user_id = get_user_id()
    tenant_id = get_tenant_id()

    try:
        async with AsyncSessionFactory() as session:
            token_repo = OAuthTokenRepository(session)
            svc = GmailService(token_repo)
            emails = await svc.get_inbox(UUID(user_id), UUID(tenant_id), min(max_results, 20))
            if not emails:
                return "No emails found in inbox."
            lines = []
            for e in emails:
                lines.append(f"- From: {e['from']} | Subject: {e['subject']} | {e['snippet'][:100]}")
            return f"Found {len(emails)} emails:\n" + "\n".join(lines)
    except Exception as e:
        return f"Error fetching inbox: {str(e)}"


@tool
async def send_email(
    to: str,
    subject: str,
    body: str,
) -> str:
    """
    Send an email on behalf of the user via Gmail.
    Always confirm with the user before calling this tool.

    Args:
        to: Recipient email address
        subject: Email subject line
        body: Email body text
    """
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.services.gmail_service import GmailService
    from app.application.agent.user_context import get_user_id, get_tenant_id
    from uuid import UUID

    user_id = get_user_id()
    tenant_id = get_tenant_id()

    try:
        async with AsyncSessionFactory() as session:
            token_repo = OAuthTokenRepository(session)
            svc = GmailService(token_repo)
            result = await svc.send_email(UUID(user_id), UUID(tenant_id), to, subject, body)
            return f"Email sent successfully to {to}. Message ID: {result.get('id', 'unknown')}"
    except Exception as e:
        return f"Error sending email: {str(e)}"


@tool
async def draft_email_reply(
    to: str,
    subject: str,
    body: str,
) -> str:
    """
    Create a Gmail draft reply without sending it. Use this when you're
    preparing a reply for user review before sending.

    Args:
        to: Recipient email address
        subject: Email subject
        body: Draft email body
    """
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.services.gmail_service import GmailService
    from app.application.agent.user_context import get_user_id, get_tenant_id
    from uuid import UUID

    user_id = get_user_id()
    tenant_id = get_tenant_id()

    try:
        async with AsyncSessionFactory() as session:
            token_repo = OAuthTokenRepository(session)
            svc = GmailService(token_repo)
            result = await svc.create_draft(UUID(user_id), UUID(tenant_id), to, subject, body)
            return f"Draft created. Draft ID: {result.get('id', 'unknown')}. Review it in Gmail before sending."
    except Exception as e:
        return f"Error creating draft: {str(e)}"
