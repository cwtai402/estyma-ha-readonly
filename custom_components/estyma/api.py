"""Read-only client for the Estyma web portal. No settings/write endpoints."""
from __future__ import annotations

import asyncio
import json
from typing import Any
from urllib.parse import urlparse

import aiohttp

from .const import BASE_URL


class EstymaError(Exception):
    """Portal or response invalid."""


class EstymaAuthError(EstymaError):
    """Login failed or session expired."""


class EstymaClient:
    def __init__(self, username: str, password: str, session: aiohttp.ClientSession):
        self._username = username
        self._password = password
        self._session = session
        self._logged_in = False
        self._lock = asyncio.Lock()

    async def _login(self) -> None:
        self._logged_in = False
        # Never forward credentials through a redirect; TLS verification is on.
        async with self._session.post(
            f"{BASE_URL}/login",
            data={"login": self._username, "haslo": self._password, "zaloguj": "Login"},
            allow_redirects=False,
        ) as res:
            if res.status in (401, 403):
                raise EstymaAuthError("Nie udało się zalogować")
            if res.status not in (301, 302, 303, 307, 308):
                # This portal returns a redirect on successful login. Do not retry guesses.
                if res.status == 200:
                    raise EstymaAuthError("Portal nie potwierdził zalogowania")
                raise EstymaError(f"Logowanie HTTP {res.status}")
            location = res.headers.get("Location", "")
            target = urlparse(location)
            if target.netloc and (target.scheme != "https" or target.netloc != "net.estyma.pl"):
                raise EstymaError("Nieoczekiwane przekierowanie logowania")
            if target.path.rstrip("/") == "/login":
                raise EstymaAuthError("Portal ponownie wymaga logowania")
        self._logged_in = True

    async def _read_json(self, path: str, form: dict[str, Any]) -> dict[str, Any]:
        # Allowlist: read-only POST endpoints (the portal uses POST for reads).
        if path not in ("/main_panel/get_user_device_list", "/info_panel_update"):
            raise ValueError("Niedozwolony endpoint")
        async with self._lock:
            if not self._logged_in:
                await self._login()
            for attempt in range(2):
                async with self._session.post(f"{BASE_URL}{path}", data=form, allow_redirects=False) as res:
                    if res.status == 403:
                        raise EstymaAuthError("Brak uprawnień do odczytu")
                    if res.status in (401, 301, 302, 303, 307, 308):
                        expired = True
                    elif res.status != 200:
                        raise EstymaError(f"Odczyt HTTP {res.status}")
                    else:
                        # Estyma sometimes serves JSON as text/html.
                        body = await res.text()
                        try:
                            payload = json.loads(body)
                        except (json.JSONDecodeError, ValueError):
                            # HTML login page is not telemetry; retry only once.
                            expired = "name=\"haslo\"" in body or "name='haslo'" in body or "name=\"login\"" in body
                            if not expired:
                                raise EstymaError("Portal nie zwrócił JSON") from None
                        else:
                            if not isinstance(payload, dict):
                                raise EstymaError("Nieprawidłowy format danych")
                            return payload
                if expired and attempt == 0:
                    self._logged_in = False
                    await self._login()
                else:
                    self._logged_in = False
                    raise EstymaAuthError("Sesja nie ma dostępu do danych")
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
            raise EstymaError("Nie rozpoznano danych kotła")
        return result
