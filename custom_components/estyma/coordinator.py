from datetime import timedelta
import asyncio
import logging
import aiohttp
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.exceptions import ConfigEntryAuthFailed
from .api import EstymaClient, EstymaAuthError, EstymaError
from .const import DOMAIN, SCAN_SECONDS
from .values import normalize

_LOGGER = logging.getLogger(__name__)
MAX_BACKOFF_SECONDS = 1800


class EstymaCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client: EstymaClient, device_id: str):
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=SCAN_SECONDS))
        self.client = client
        self.device_id = device_id
        self._failures = 0
        self._stale = False

    async def _async_update_data(self):
        try:
            data = normalize(await self.client.read_device(self.device_id))
        except EstymaAuthError:
            # Only explicit HTTP 401 during login is a hard authentication error.
            # Do not keep resubmitting a clearly rejected password.
            raise ConfigEntryAuthFailed("Estyma: logowanie odrzucone (HTTP 401)") from None
        except (EstymaError, aiohttp.ClientError, asyncio.TimeoutError) as err:
            self._failures = min(self._failures + 1, 10)
            delay = min(SCAN_SECONDS * 2 ** (self._failures - 1), MAX_BACKOFF_SECONDS)
            # Never include raw payload, URLs, credentials or exception strings
            # from HTTP libraries. EstymaError messages are fixed/sanitized.
            reason = str(err) if isinstance(err, EstymaError) else type(err).__name__
            if isinstance(err, EstymaError) and err.retry_after is not None:
                delay = max(delay, err.retry_after)
            self.update_interval = timedelta(seconds=delay)
            _LOGGER.debug("Estyma: %s; ponowienie za %s s (próba %s)", reason, delay, self._failures)
            raise UpdateFailed(f"Estyma: {reason}; ponowienie za {delay} s") from None

        if self._failures:
            _LOGGER.info("Estyma: połączenie odtworzone automatycznie po %s błędach", self._failures)
        self._failures = 0
        self.update_interval = timedelta(seconds=SCAN_SECONDS)
        if not data["fresh"] and not self._stale:
            _LOGGER.warning("Estyma: próbka nieaktualna lub kocioł offline; oczekuję na świeże dane")
        elif data["fresh"] and self._stale:
            _LOGGER.info("Estyma: świeże dane kotła znów dostępne")
        self._stale = not data["fresh"]
        return data
