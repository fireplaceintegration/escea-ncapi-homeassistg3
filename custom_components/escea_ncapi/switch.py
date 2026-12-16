"""Switches for fan boost and flame effect. Gas fires only (per the spec)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import EsceaConfigEntry
from .const import FIRE_TYPE_GAS
from .entity import EsceaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EsceaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    # Electric fires do not support these controls, so we do not create them.
    if coordinator.data.get("fire_type") != FIRE_TYPE_GAS:
        return
    async_add_entities(
        [
            EsceaSwitch(coordinator, "fan_boost", "fan_boost", "mdi:fan"),
            EsceaSwitch(coordinator, "flame_effect", "flame_effect", "mdi:fire"),
        ]
    )


class EsceaSwitch(EsceaEntity, SwitchEntity):
    def __init__(self, coordinator, key: str, translation_key: str, icon: str) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_translation_key = translation_key
        self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        value = self.fire_data.get(self._key)
        return bool(value) if value is not None else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        # The fire turns the other of the pair off by itself.
        await self.coordinator.async_send_command(**{self._key: True})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_send_command(**{self._key: False})
