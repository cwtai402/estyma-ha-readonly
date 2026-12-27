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


class EstymaCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client: EstymaClient, device_id: str):
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=timedelta(seconds=SCAN_SECONDS))
        self.client = client
        self.device_id = device_id

    async def _async_update_data(self):
        try:
            return normalize(await self.client.read_device(self.device_id))
        except EstymaAuthError as err:
            raise ConfigEntryAuthFailed("Estyma wymaga ponownego logowania") from err
        except (EstymaError, aiohttp.ClientError, asyncio.TimeoutError) as err:
            # Never include raw payload or credentials in logs.
            raise UpdateFailed("Estyma: nie udało się odczytać danych") from err
