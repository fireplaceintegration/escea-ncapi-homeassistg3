"""Diagnostic binary sensors: is the remote seen, does the fire have errors."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EsceaConfigEntry
from .entity import EsceaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            EsceaBinarySensor(
                coordinator, "remote_present", "remote_present",
                BinarySensorDeviceClass.CONNECTIVITY,
            ),
            EsceaBinarySensor(
                coordinator, "errors", "errors", BinarySensorDeviceClass.PROBLEM
            ),
        ]
    )


class EsceaBinarySensor(EsceaEntity, BinarySensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, key: str, translation_key: str, device_class) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_translation_key = translation_key
        self._attr_device_class = device_class

    @property
    def is_on(self) -> bool | None:
        value = self.fire_data.get(self._key)
        return bool(value) if value is not None else None
