"""Climate entity: on/off and target temperature. Works for gas and electric fires."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EsceaConfigEntry
from .const import MAX_TEMP_DECI_C, MIN_TEMP_DECI_C, ROOM_TEMP_UNKNOWN
from .entity import EsceaEntity

_ACTIVE_STATES = {"starting", "retrying", "igniting", "heating", "burn_off", "gas_adjust"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([EsceaClimate(entry.runtime_data)])


class EsceaClimate(EsceaEntity, ClimateEntity):
    """The fireplace as a heater."""

    _attr_name = None  # use the device name
    _attr_translation_key = "fire"
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )
    _attr_min_temp = MIN_TEMP_DECI_C / 10
    _attr_max_temp = MAX_TEMP_DECI_C / 10
    _attr_target_temperature_step = 0.5

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "climate")

    @property
    def target_temperature(self) -> float | None:
        value = self.fire_data.get("target_temp_deci_c")
        return value / 10 if value is not None else None

    @property
    def current_temperature(self) -> float | None:
        """Room temperature comes from the remote; hide it when stale or unknown."""
        value = self.fire_data.get("room_temp_deci_c")
        if value is None or value == ROOM_TEMP_UNKNOWN:
            return None
        if not self.fire_data.get("remote_present", False):
            return None
        return value / 10

    @property
    def hvac_mode(self) -> HVACMode:
        # "shutting_down" means the fire has already been told to turn off.
        return HVACMode.OFF if self.fire_data.get("state") in ("off", "shutting_down", None) else HVACMode.HEAT

    @property
    def hvac_action(self) -> HVACAction:
        state = self.fire_data.get("state")
        if state in _ACTIVE_STATES:
            return HVACAction.HEATING
        if state == "pilot_only":
            return HVACAction.IDLE
        return HVACAction.OFF

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"fire_state": self.fire_data.get("state")}

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        await self.coordinator.async_send_command(on=hvac_mode == HVACMode.HEAT)

    async def async_turn_on(self) -> None:
        await self.coordinator.async_send_command(on=True)

    async def async_turn_off(self) -> None:
        await self.coordinator.async_send_command(on=False)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if (temp := kwargs.get(ATTR_TEMPERATURE)) is None:
            return
        await self.coordinator.async_send_command(target_temp_deci_c=round(temp * 10))
