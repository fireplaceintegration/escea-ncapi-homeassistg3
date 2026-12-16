"""Sensors: operating state of the fire and room temperature."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EsceaConfigEntry
from .const import FIRE_STATES, ROOM_TEMP_UNKNOWN
from .entity import EsceaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([EsceaStateSensor(coordinator), EsceaRoomTempSensor(coordinator)])


class EsceaStateSensor(EsceaEntity, SensorEntity):
    _attr_translation_key = "fire_state"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = FIRE_STATES

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "state")

    @property
    def native_value(self) -> str | None:
        value = self.fire_data.get("state")
        return value if value in FIRE_STATES else None


class EsceaRoomTempSensor(EsceaEntity, SensorEntity):
    _attr_translation_key = "room_temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "room_temperature")

    @property
    def native_value(self) -> float | None:
        value = self.fire_data.get("room_temp_deci_c")
        if value is None or value == ROOM_TEMP_UNKNOWN:
            return None
        if not self.fire_data.get("remote_present", False):
            return None  # stale value
        return value / 10
