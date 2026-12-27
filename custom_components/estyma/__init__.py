from __future__ import annotations
from dataclasses import dataclass
import aiohttp
from homeassistant.const import CONF_USERNAME, CONF_PASSWORD, CONF_DEVICE_ID, Platform
from .api import EstymaClient
from .coordinator import EstymaCoordinator

PLATFORMS = [Platform.SENSOR]


@dataclass
class Runtime:
    session: aiohttp.ClientSession
    coordinator: EstymaCoordinator


async def async_setup_entry(hass, entry):
    session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25))
    client = EstymaClient(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD], session)
    coordinator = EstymaCoordinator(hass, entry, client, entry.data[CONF_DEVICE_ID])
    try:
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = Runtime(session, coordinator)
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        await session.close()
        raise
    return True


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.session.close()
        return True
    return False
