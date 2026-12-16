"""Coordinator: polls the fire gently and shares the result with all entities."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import EsceaClient, EsceaError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class EsceaCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Holds the latest state reported by the fire."""

    config_entry: ConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: EsceaClient
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {client.host}",
            update_interval=SCAN_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.async_get_state()
        except EsceaError as err:
            raise UpdateFailed(str(err)) from err

    async def async_send_command(self, **params: bool | int) -> None:
        """Send a command, show the expected result straight away, then re-poll.

        The refresh is debounced by Home Assistant, so quickly tapping several
        controls will not hammer the fire (which answers 408 if asked too often).
        """
        await self.client.async_send(**params)

        # Optimistically reflect what we just asked for.
        new_data = dict(self.data or {})
        for key, value in params.items():
            if key == "on":
                # Real state change (starting/heating/...) will come from the next poll.
                continue
            new_data[key] = value
        # Fan boost and flame effect are mutually exclusive on the fire.
        if params.get("fan_boost") is True:
            new_data["flame_effect"] = False
        if params.get("flame_effect") is True:
            new_data["fan_boost"] = False
        self.async_set_updated_data(new_data)

        await self.async_request_refresh()
