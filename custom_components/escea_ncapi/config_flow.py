"""Config flow: the user types the fire's IP address, we check it answers."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import EsceaClient, EsceaConnectionError, EsceaError
from .const import DOMAIN


class EsceaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle adding a fire."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            client = EsceaClient(async_get_clientsession(self.hass), host)
            try:
                state = await client.async_get_state()
            except EsceaConnectionError:
                errors["base"] = "cannot_connect"
            except EsceaError:
                errors["base"] = "invalid_response"
            else:
                serial = str(state.get("serial_number") or host)
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(
                    title=f"Escea fire {serial}", data={CONF_HOST: host}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")): str}
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user change the IP address of an existing fire."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            client = EsceaClient(async_get_clientsession(self.hass), host)
            try:
                state = await client.async_get_state()
            except EsceaConnectionError:
                errors["base"] = "cannot_connect"
            except EsceaError:
                errors["base"] = "invalid_response"
            else:
                await self.async_set_unique_id(str(state.get("serial_number") or host))
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_HOST: host}
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {vol.Required(CONF_HOST, default=entry.data[CONF_HOST]): str}
            ),
            errors=errors,
        )
