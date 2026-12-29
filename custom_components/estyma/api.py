"""Read-only client for the Estyma web portal. No settings/write endpoints."""
from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlparse

import aiohttp

from .const import BASE_URL


class EstymaError(Exception):
    """Portal or response invalid. Message contains no raw response data."""

    def __init__(self, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class EstymaAuthError(EstymaError):
    """Credentials explicitly rejected by the login endpoint."""


class EstymaSessionError(EstymaError):
    """Temporary session failure; keep polling with backoff."""


class EstymaClient:
    def __init__(self, username: str, password: str, session: aiohttp.ClientSession):
        self._username = username
        self._password = password
        self._session = session
        self._logged_in = False
        self._lock = asyncio.Lock()

    def _invalidate_session(self) -> None:
        self._logged_in = False
        # The session belongs only to this client. Remove stale portal cookies.
        jar = getattr(self._session, "cookie_jar", None)
        if jar is not None:
            jar.clear()

    @staticmethod
    def _retry_after(res) -> int | None:
        value = res.headers.get("Retry-After", "")
        if value.isascii() and value.isdigit() and len(value) < 10:
            return int(value)
        try:
            dt = parsedate_to_datetime(value)
            if dt.tzinfo is not None:
                return max(0, int((dt - datetime.now(timezone.utc)).total_seconds()) + 1)
        except (ValueError, TypeError, OverflowError):
            pass
        return None

    async def _login(self) -> None:
        self._invalidate_session()
        # Never forward credentials through a redirect; TLS verification is on.
        async with self._session.post(
            f"{BASE_URL}/login",
            data={"login": self._username, "haslo": self._password, "zaloguj": "Login"},
            allow_redirects=False,
        ) as res:
            if res.status == 401:
                raise EstymaAuthError("Logowanie: HTTP 401")
            if res.status == 403:
                raise EstymaSessionError("Logowanie: HTTP 403 (odmowa lub blokada portalu)", self._retry_after(res))
            if res.status not in (301, 302, 303, 307, 308):
                # HTML, upstream errors or challenges do not establish bad credentials.
                raise EstymaSessionError(f"Logowanie niepotwierdzone: HTTP {res.status}", self._retry_after(res))
            location = res.headers.get("Location", "")
            target = urlparse(location)
            if not location or (target.scheme and target.scheme != "https") or (
                target.netloc and target.netloc != "net.estyma.pl"
            ):
                raise EstymaError("Nieoczekiwane przekierowanie logowania")
            if target.path.rstrip("/").lower().lstrip("/") == "login":
                raise EstymaSessionError("Portal ponownie wymaga logowania")
        self._logged_in = True

    @staticmethod
    def _login_form(body: str) -> bool:
        # Handles single/double/unquoted attributes and optional spaces.
        return bool(re.search(r"""\bname\s*=\s*(?:"(?:haslo|login)"|'(?:haslo|login)'|(?:haslo|login)(?=[\s/>]))""", body, re.I))

    async def _read_json(self, path: str, form: dict[str, Any]) -> dict[str, Any]:
        # Allowlist: read-only POST endpoints (the portal uses POST for reads).
        if path not in ("/main_panel/get_user_device_list", "/info_panel_update"):
            raise ValueError("Niedozwolony endpoint")
        async with self._lock:
            try:
                if not self._logged_in:
                    await self._login()
                for attempt in range(2):
                    async with self._session.post(
                        f"{BASE_URL}{path}", data=form, allow_redirects=False
                    ) as res:
                        if res.status in (401, 403, 301, 302, 303, 307, 308):
                            expired = True
                            reason = f"Odczyt: HTTP {res.status}"
                        elif res.status != 200:
                            raise EstymaError(f"Odczyt: HTTP {res.status}", self._retry_after(res))
                        else:
                            body = await res.text()
                            try:
                                payload = json.loads(body)
                            except (json.JSONDecodeError, ValueError):
                                expired = self._login_form(body)
                                reason = "Odczyt: formularz logowania"
                                if not expired:
                                    raise EstymaError("Odczyt: odpowiedź nie jest JSON") from None
                            else:
                                if not isinstance(payload, dict):
                                    raise EstymaError("Odczyt: nieprawidłowy format danych")
                                return payload
                    if expired and attempt == 0:
                        await self._login()
                    else:
                        raise EstymaSessionError(reason + " po odnowieniu sesji")
            except (EstymaError, aiohttp.ClientError, asyncio.TimeoutError):
                # All failed requests invalidate the local session. The next
                # scheduled poll starts clean; never loop on login indefinitely.
                self._invalidate_session()
                raise
        raise EstymaError("Brak odpowiedzi")

    async def devices(self) -> dict[str, str]:
        # DataTables parameters demonstrated in the upstream EstymaApi project.
        form = {"sEcho": "1", "iColumns": "8", "sColumns": "", "iDisplayStart": "0", "iDisplayLength": "100", "sSearch": "", "bRegex": "false", "iSortingCols": "1", "iSortCol_0": "0", "sSortDir_0": "asc", "sByUserName": ""}
        for i in range(8):
            form.update({f"mDataProp_{i}": str(i), f"sSearch_{i}": "", f"bRegex_{i}": "false", f"bSearchable_{i}": "true", f"bSortable_{i}": "true" if i < 3 else "false"})
        result = await self._read_json("/main_panel/get_user_device_list", form)
        rows = result.get("devices_list")
        if not isinstance(rows, list):
            raise EstymaError("Brak listy urządzeń")
        devices = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            device_id = row.get("id")
            if device_id is not None and str(device_id).isdigit():
                label = row.get("0", "Kocioł")
                devices[str(device_id)] = str(label)[:100]
        return devices

    async def read_device(self, device_id: str) -> dict[str, Any]:
        if not str(device_id).isdigit():
            raise ValueError("Nieprawidłowy ID")
        result = await self._read_json("/info_panel_update", {"id_urzadzenia": str(device_id)})
        if "online" not in result or "kociol_temp_sub1" not in result:
            self._invalidate_session()
            raise EstymaError("Odczyt: nie rozpoznano danych kotła")
        return result
