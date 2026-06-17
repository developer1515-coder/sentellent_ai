from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from googleapiclient.errors import HttpError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from datetime import datetime
from typing import Optional

from app.domain.exceptions import ExternalServiceError


class CalendarClient:
    def __init__(self, credentials: Credentials):
        self._service = build("calendar", "v3", credentials=credentials)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(HttpError),
    )
    def list_events(
        self,
        calendar_id: str = "primary",
        time_min: Optional[datetime] = None,
        time_max: Optional[datetime] = None,
        max_results: int = 20,
    ) -> list[dict]:
        try:
            params = {
                "calendarId": calendar_id,
                "maxResults": max_results,
                "singleEvents": True,
                "orderBy": "startTime",
            }
            if time_min:
                params["timeMin"] = time_min.isoformat() if time_min.tzinfo else time_min.isoformat() + "Z"
            if time_max:
                params["timeMax"] = time_max.isoformat() if time_max.tzinfo else time_max.isoformat() + "Z"
            result = self._service.events().list(**params).execute()
            return result.get("items", [])
        except HttpError as e:
            raise ExternalServiceError("Google Calendar", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def create_event(self, event_body: dict, calendar_id: str = "primary") -> dict:
        try:
            return self._service.events().insert(
                calendarId=calendar_id, body=event_body
            ).execute()
        except HttpError as e:
            raise ExternalServiceError("Google Calendar", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def update_event(
        self, event_id: str, event_body: dict, calendar_id: str = "primary"
    ) -> dict:
        try:
            return self._service.events().update(
                calendarId=calendar_id, eventId=event_id, body=event_body
            ).execute()
        except HttpError as e:
            raise ExternalServiceError("Google Calendar", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def delete_event(self, event_id: str, calendar_id: str = "primary") -> None:
        try:
            self._service.events().delete(
                calendarId=calendar_id, eventId=event_id
            ).execute()
        except HttpError as e:
            if e.resp.status in (404, 410):
                return  # Event is already deleted or not found
            raise ExternalServiceError("Google Calendar", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_freebusy(
        self,
        time_min: datetime,
        time_max: datetime,
        calendar_ids: Optional[list[str]] = None,
    ) -> dict:
        try:
            body = {
                "timeMin": time_min.isoformat() if time_min.tzinfo else time_min.isoformat() + "Z",
                "timeMax": time_max.isoformat() if time_max.tzinfo else time_max.isoformat() + "Z",
                "items": [{"id": cid} for cid in (calendar_ids or ["primary"])],
            }
            return self._service.freebusy().query(body=body).execute()
        except HttpError as e:
            raise ExternalServiceError("Google Calendar", str(e))
