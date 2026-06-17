from langchain_core.tools import tool
from typing import Optional


@tool
async def list_calendar_events(days_ahead: int = 7) -> str:
    """
    List upcoming calendar events for the user. Returns events for the next N days.
    Use when user asks about their schedule, meetings, or upcoming events.

    Args:
        days_ahead: Number of days to look ahead (default 7)
    """
    from datetime import datetime, timedelta, timezone
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.services.calendar_service import CalendarService
    from app.application.agent.user_context import get_user_id, get_tenant_id
    from uuid import UUID

    user_id = get_user_id()
    tenant_id = get_tenant_id()

    try:
        async with AsyncSessionFactory() as session:
            token_repo = OAuthTokenRepository(session)
            svc = CalendarService(token_repo)
            now = datetime.now(timezone.utc)
            events = await svc.list_events(
                UUID(user_id), UUID(tenant_id),
                time_min=now, time_max=now + timedelta(days=days_ahead)
            )
            if not events:
                return f"No events in the next {days_ahead} days."
            lines = []
            for e in events:
                start = e.get("start", {}).get("dateTime", e.get("start", {}).get("date", "?"))
                lines.append(f"- {e['summary']} | {start}")
            return f"Upcoming events ({len(events)}):\n" + "\n".join(lines)
    except Exception as e:
        return f"Error fetching calendar: {str(e)}"


@tool
async def create_calendar_event(
    summary: str,
    start_iso: str,
    end_iso: str,
    attendees: Optional[list[str]] = None,
    description: Optional[str] = None,
) -> str:
    """
    Create a new calendar event. Always confirm details with the user before calling.

    Args:
        summary: Event title/name
        start_iso: Start datetime in ISO format (e.g. '2026-06-20T14:00:00')
        end_iso: End datetime in ISO format (e.g. '2026-06-20T14:30:00')
        attendees: List of attendee email addresses (optional)
        description: Event description (optional)
    """
    from datetime import datetime
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.services.calendar_service import CalendarService
    from app.application.agent.user_context import get_user_id, get_tenant_id
    from uuid import UUID

    user_id = get_user_id()
    tenant_id = get_tenant_id()

    try:
        async with AsyncSessionFactory() as session:
            token_repo = OAuthTokenRepository(session)
            svc = CalendarService(token_repo)
            event = await svc.create_event(
                user_id=UUID(user_id),
                tenant_id=UUID(tenant_id),
                summary=summary,
                start=datetime.fromisoformat(start_iso),
                end=datetime.fromisoformat(end_iso),
                attendees=attendees,
                description=description,
            )
            return (
                f"Event created: '{event['summary']}'\n"
                f"Start: {event['start']}\nEnd: {event['end']}\n"
                f"Link: {event.get('html_link', 'N/A')}"
            )
    except Exception as e:
        return f"Error creating event: {str(e)}"


@tool
async def check_availability(start_iso: str, end_iso: str) -> str:
    """
    Check the user's free/busy availability for a time range.
    Use before scheduling meetings to find open slots.

    Args:
        start_iso: Start datetime in ISO format
        end_iso: End datetime in ISO format
    """
    from datetime import datetime
    from app.infrastructure.db.session import AsyncSessionFactory
    from app.infrastructure.repositories.oauth_token_repository import OAuthTokenRepository
    from app.application.services.calendar_service import CalendarService
    from app.application.agent.user_context import get_user_id, get_tenant_id
    from uuid import UUID

    user_id = get_user_id()
    tenant_id = get_tenant_id()

    try:
        async with AsyncSessionFactory() as session:
            token_repo = OAuthTokenRepository(session)
            svc = CalendarService(token_repo)
            result = await svc.check_availability(
                UUID(user_id), UUID(tenant_id),
                datetime.fromisoformat(start_iso),
                datetime.fromisoformat(end_iso),
            )
            busy = result.get("busy", [])
            if not busy:
                return f"User is FREE during {start_iso} to {end_iso}."
            busy_str = "\n".join(f"  - {b['start']} to {b['end']}" for b in busy)
            return f"User has {len(busy)} busy slot(s):\n{busy_str}"
    except Exception as e:
        return f"Error checking availability: {str(e)}"
