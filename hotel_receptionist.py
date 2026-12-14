"""Professional API client and workflow helpers for hotel reception automation.

Credentials are intentionally not stored in this repository. The service URL and
operational settings can be supplied through environment variables.
"""
from __future__ import annotations

import logging
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.parse import urljoin

import requests


LOGGER = logging.getLogger("hotel_receptionist")


class HotelAPIError(RuntimeError):
    """Raised when the hotel service returns an unsuccessful response."""


@dataclass(frozen=True)
class Settings:
    base_url: str = "https://ai-interview.azzurrohotels.com/api/hotel/v1"
    timeout: float = 15.0
    max_retries: int = 3
    retry_backoff: float = 1.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            base_url=os.getenv(
                "HOTEL_API_BASE_URL",
                "https://ai-interview.azzurrohotels.com/api/hotel/v1",
            ).rstrip("/") + "/",
            timeout=max(1.0, float(os.getenv("HOTEL_TIMEOUT", "15"))),
            max_retries=max(0, int(os.getenv("HOTEL_MAX_RETRIES", "3"))),
            retry_backoff=max(0.1, float(os.getenv("HOTEL_RETRY_BACKOFF", "1"))),
        )


class HotelAPI:
    """Small, testable HTTP client. Only safe GET requests are retried."""

    def __init__(
        self,
        settings: Settings | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self.settings = settings or Settings.from_env()
        self.session = session or requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "HotelReceptionist/1.0",
        })

    def request(
        self,
        method: str,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        payload: Mapping[str, Any] | None = None,
    ) -> Any:
        method = method.upper()
        url = urljoin(self.settings.base_url, endpoint.lstrip("/"))
        attempts = self.settings.max_retries + 1 if method == "GET" else 1

        for attempt in range(attempts):
            try:
                response = self.session.request(
                    method,
                    url,
                    params=params,
                    json=payload,
                    timeout=self.settings.timeout,
                )
                if response.status_code in (204,):
                    return None
                response.raise_for_status()
                if not response.content:
                    return None
                try:
                    return response.json()
                except ValueError as exc:
                    raise HotelAPIError(
                        f"Service returned invalid JSON for {method} {endpoint}"
                    ) from exc
            except (requests.Timeout, requests.ConnectionError) as exc:
                if attempt + 1 >= attempts:
                    raise HotelAPIError(
                        f"Could not reach hotel service ({method} {endpoint})"
                    ) from exc
                delay = self.settings.retry_backoff * (2 ** attempt)
                LOGGER.warning(
                    "Temporary network error; retrying %s in %.1fs",
                    endpoint,
                    delay,
                )
                time.sleep(delay)
            except requests.HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else "unknown"
                raise HotelAPIError(
                    f"Hotel service rejected {method} {endpoint} (HTTP {status})"
                ) from exc

        raise HotelAPIError(f"Request failed: {method} {endpoint}")

    def get(self, endpoint: str, *, params: Mapping[str, Any] | None = None) -> Any:
        return self.request("GET", endpoint, params=params)

    def post(self, endpoint: str, payload: Mapping[str, Any]) -> Any:
        # POST is deliberately not retried: repeating an action may create duplicates.
        return self.request("POST", endpoint, payload=payload)


def extract_records(data: Any) -> list[dict[str, Any]]:
    """Normalize common API response envelopes into a list of records."""
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if not isinstance(data, dict):
        return []
    for key in ("bookings", "reservations", "events", "results", "data", "items"):
        value = data.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
        if isinstance(value, dict):
            nested = extract_records(value)
            if nested:
                return nested
    return []


def parse_room_numbers(message: str) -> set[int]:
    """Find explicit room numbers without interpreting unrelated numbers as rooms."""
    rooms: set[int] = set()
    for match in re.finditer(r"\b(?:room|rooms|kamra|kamre)\s*#?\s*(\d{3,4})\b", message, re.I):
        rooms.add(int(match.group(1)))
    return rooms


def parse_deadline_minutes(value: str) -> int | None:
    """Convert a 24-hour HH:MM time to minutes after midnight."""
    match = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*", value)
    if not match:
        return None
    hour, minute = map(int, match.groups())
    if hour > 23 or minute > 59:
        return None
    return hour * 60 + minute


class HotelReceptionist:
    """High-level workflow facade; API paths match the hotel interview service."""

    def __init__(self, api: HotelAPI | None = None) -> None:
        self.api = api or HotelAPI()

    def bookings(self) -> list[dict[str, Any]]:
        return extract_records(self.api.get("bookings"))

    def events(self, *, after: str | None = None) -> list[dict[str, Any]]:
        params = {"after": after} if after is not None else None
        return extract_records(self.api.get("events", params=params))

    def assign_room(self, booking_id: str, room_number: int) -> Any:
        if not booking_id or room_number <= 0:
            raise ValueError("A valid booking ID and room number are required.")
        return self.api.post("assign", {
            "booking_id": booking_id,
            "room_number": room_number,
        })

    def send_guest_message(self, booking_id: str, message: str) -> Any:
        if not booking_id or not message.strip():
            raise ValueError("A booking ID and non-empty message are required.")
        return self.api.post("messages", {
            "booking_id": booking_id,
            "message": message.strip(),
        })

    def create_maintenance_request(
        self,
        room_number: int,
        description: str,
        *,
        priority: str = "normal",
    ) -> Any:
        allowed = {"low", "normal", "high", "urgent"}
        if room_number <= 0 or not description.strip():
            raise ValueError("A valid room number and description are required.")
        if priority not in allowed:
            raise ValueError(f"Priority must be one of: {', '.join(sorted(allowed))}")
        return self.api.post("maintenance", {
            "room_number": room_number,
            "description": description.strip(),
            "priority": priority,
        })


def main() -> int:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    receptionist = HotelReceptionist()
    try:
        bookings = receptionist.bookings()
        LOGGER.info("Connected successfully. Retrieved %d booking record(s).", len(bookings))
    except HotelAPIError as exc:
        LOGGER.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
