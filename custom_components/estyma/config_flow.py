from __future__ import annotations
import asyncio
import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType, SelectSelector, SelectSelectorConfig, SelectOptionDict
from homeassistant.const import CONF_USERNAME, CONF_PASSWORD, CONF_DEVICE_ID
from .api import EstymaClient, EstymaAuthError, EstymaError
from .const import DOMAIN


class EstymaFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as session:
                    client = EstymaClient(user_input[CONF_USERNAME], user_input[CONF_PASSWORD], session)
                    devices = await client.devices()
                    if not devices:
                        errors["base"] = "no_devices"
                    elif len(devices) == 1:
                        device_id, name = next(iter(devices.items()))
                        await client.read_device(device_id)
                        return await self._finish(user_input, device_id, name)
                    else:
                        self._credentials = user_input
                        self._devices = devices
                        return await self.async_step_device()
            except EstymaAuthError:
                errors["base"] = "invalid_auth"
            except (EstymaError, aiohttp.ClientError, asyncio.TimeoutError):
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="user", data_schema=vol.Schema({vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}), errors=errors)

    async def async_step_device(self, user_input=None):
        errors = {}
        if user_input is not None:
            did = user_input[CONF_DEVICE_ID]
            if did in self._devices:
                try:
                    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as session:
                        client = EstymaClient(self._credentials[CONF_USERNAME], self._credentials[CONF_PASSWORD], session)
                        await client.read_device(did)
                    return await self._finish(self._credentials, did, self._devices[did])
                except EstymaAuthError:
                    errors["base"] = "invalid_auth"
                except (EstymaError, aiohttp.ClientError, asyncio.TimeoutError):
                    errors["base"] = "cannot_connect"
        options = [SelectOptionDict(value=key, label=name) for key, name in self._devices.items()]
        return self.async_show_form(step_id="device", data_schema=vol.Schema({vol.Required(CONF_DEVICE_ID): SelectSelector(SelectSelectorConfig(options=options))}), errors=errors)

    async def _finish(self, creds, device_id, name):
        await self.async_set_unique_id(str(device_id))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=name or "Estyma", data={**creds, CONF_DEVICE_ID: str(device_id)})

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as session:
                    client = EstymaClient(user_input[CONF_USERNAME], user_input[CONF_PASSWORD], session)
                    await client.read_device(entry.data[CONF_DEVICE_ID])
                return self.async_update_reload_and_abort(entry, data_updates=user_input)
            except EstymaAuthError:
                errors["base"] = "invalid_auth"
            except (EstymaError, aiohttp.ClientError, asyncio.TimeoutError):
                errors["base"] = "cannot_connect"
        schema = vol.Schema({vol.Required(CONF_USERNAME, default=entry.data[CONF_USERNAME]): str, vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))})
        return self.async_show_form(step_id="reauth_confirm", data_schema=schema, errors=errors)
