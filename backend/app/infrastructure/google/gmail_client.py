from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from googleapiclient.errors import HttpError
from typing import Optional
import base64

from app.domain.exceptions import ExternalServiceError


class GmailClient:
    def __init__(self, credentials: Credentials):
        self._service = build("gmail", "v1", credentials=credentials)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(HttpError),
    )
    def list_messages(
        self,
        max_results: int = 20,
        query: str = "",
        label_ids: Optional[list[str]] = None,
    ) -> list[dict]:
        params = {"userId": "me", "maxResults": max_results}
        if query:
            params["q"] = query
        if label_ids:
            params["labelIds"] = label_ids
        try:
            result = self._service.users().messages().list(**params).execute()
            return result.get("messages", [])
        except HttpError as e:
            raise ExternalServiceError("Gmail", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_message(self, message_id: str) -> dict:
        try:
            return self._service.users().messages().get(
                userId="me", id=message_id, format="full"
            ).execute()
        except HttpError as e:
            raise ExternalServiceError("Gmail", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def send_message(self, raw_message: str) -> dict:
        try:
            message = {"raw": raw_message}
            return self._service.users().messages().send(
                userId="me", body=message
            ).execute()
        except HttpError as e:
            raise ExternalServiceError("Gmail", str(e))

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def create_draft(self, raw_message: str) -> dict:
        try:
            draft = {"message": {"raw": raw_message}}
            return self._service.users().drafts().create(
                userId="me", body=draft
            ).execute()
        except HttpError as e:
            raise ExternalServiceError("Gmail", str(e))

    @staticmethod
    def extract_body(message: dict) -> str:
        payload = message.get("payload", {})
        parts = payload.get("parts", [])
        if not parts:
            data = payload.get("body", {}).get("data", "")
            return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore") if data else ""
        for part in parts:
            if part.get("mimeType") == "text/plain":
                data = part.get("body", {}).get("data", "")
                return base64.urlsafe_b64decode(data + "==").decode("utf-8", errors="ignore") if data else ""
        return ""

    @staticmethod
    def extract_headers(message: dict) -> dict:
        headers = {}
        for h in message.get("payload", {}).get("headers", []):
            headers[h["name"].lower()] = h["value"]
        return headers
