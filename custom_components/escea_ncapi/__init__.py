"""Escea Fireplace (NCAPI, Gen 3) integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import EsceaClient
from .coordinator import EsceaCoordinator

PLATFORMS: list[Platform] = [
    Platform.CLIMATE,
    Platform.SWITCH,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

type EsceaConfigEntry = ConfigEntry[EsceaCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: EsceaConfigEntry) -> bool:
    """Set up a fire from a config entry."""
    client = EsceaClient(async_get_clientsession(hass), entry.data[CONF_HOST])
    coordinator = EsceaCoordinator(hass, entry, client)

    # Raises ConfigEntryNotReady automatically if the fire is unreachable;
    # Home Assistant will keep retrying with back-off.
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EsceaConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
