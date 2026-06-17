from uuid import UUID
from datetime import datetime, timedelta
from typing import Optional

from app.domain.repositories.i_oauth_token_repository import IOAuthTokenRepository
from app.domain.exceptions import OAuthTokenNotFoundError
from app.infrastructure.google.calendar_client import CalendarClient
from app.infrastructure.google import oauth_client


class CalendarService:
    def __init__(self, token_repo: IOAuthTokenRepository):
        self._token_repo = token_repo

    async def _get_client(self, user_id: UUID, tenant_id: UUID) -> CalendarClient:
        token = await self._token_repo.find_by_user_and_provider(user_id, "google", tenant_id)
        if not token:
            raise OAuthTokenNotFoundError(str(user_id), "google")

        if token.is_expired():
            new_access_token, new_expiry = oauth_client.refresh_access_token(token.refresh_token)
            token.refresh(new_access_token, new_expiry)
            await self._token_repo.update(token)

        creds = oauth_client.build_credentials(token.access_token, token.refresh_token)
        return CalendarClient(creds)

    async def list_events(
        self,
        user_id: UUID,
        tenant_id: UUID,
        time_min: Optional[datetime] = None,
        time_max: Optional[datetime] = None,
        max_results: int = 20,
    ) -> list[dict]:
        client = await self._get_client(user_id, tenant_id)
        if not time_min:
            time_min = datetime.utcnow()
        if not time_max:
            time_max = time_min + timedelta(days=7)
        events = client.list_events(time_min=time_min, time_max=time_max, max_results=max_results)
        return [self._format_event(e) for e in events]

    async def create_event(
        self,
        user_id: UUID,
        tenant_id: UUID,
        summary: str,
        start: datetime,
        end: datetime,
        attendees: Optional[list[str]] = None,
        description: Optional[str] = None,
    ) -> dict:
        from datetime import timezone as tz

        # Validate start < end before sending to Google
        start_utc = start.astimezone(tz.utc) if start.tzinfo else start.replace(tzinfo=tz.utc)
        end_utc = end.astimezone(tz.utc) if end.tzinfo else end.replace(tzinfo=tz.utc)

        if end_utc <= start_utc:
            raise ValueError(f"End time ({end}) must be after start time ({start}).")

        client = await self._get_client(user_id, tenant_id)

        def to_rfc3339(dt: datetime) -> str:
            """Return RFC3339 string always in UTC."""
            dt_utc = dt.astimezone(tz.utc) if dt.tzinfo else dt.replace(tzinfo=tz.utc)
            return dt_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        event_body = {
            "summary": summary,
            "start": {"dateTime": to_rfc3339(start), "timeZone": "UTC"},
            "end": {"dateTime": to_rfc3339(end), "timeZone": "UTC"},
        }
        if description:
            event_body["description"] = description
        if attendees:
            event_body["attendees"] = [{"email": a} for a in attendees]
        result = client.create_event(event_body)
        return self._format_event(result)

    async def delete_event(self, user_id: UUID, tenant_id: UUID, event_id: str) -> None:
        client = await self._get_client(user_id, tenant_id)
        client.delete_event(event_id)

    async def check_availability(
        self, user_id: UUID, tenant_id: UUID, time_min: datetime, time_max: datetime
    ) -> dict:
        client = await self._get_client(user_id, tenant_id)
        result = client.get_freebusy(time_min, time_max)
        busy_slots = result.get("calendars", {}).get("primary", {}).get("busy", [])
        return {"time_min": time_min.isoformat(), "time_max": time_max.isoformat(), "busy": busy_slots}

    def _format_event(self, event: dict) -> dict:
        return {
            "id": event.get("id"),
            "summary": event.get("summary", ""),
            "description": event.get("description", ""),
            "start": event.get("start", {}),
            "end": event.get("end", {}),
            "attendees": [a.get("email") for a in event.get("attendees", [])],
            "status": event.get("status", ""),
            "html_link": event.get("htmlLink", ""),
        }
