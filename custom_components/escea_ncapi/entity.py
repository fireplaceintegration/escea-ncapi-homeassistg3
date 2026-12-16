"""Shared base entity."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EsceaCoordinator


class EsceaEntity(CoordinatorEntity[EsceaCoordinator]):
    """Base class: ties every entity to the same device and coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: EsceaCoordinator, key: str) -> None:
        super().__init__(coordinator)
        serial = str(coordinator.data.get("serial_number") or coordinator.client.host)
        self._attr_unique_id = f"{serial}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            manufacturer="Escea",
            model=f"Gen 3 {str(coordinator.data.get('fire_type', 'fire')).capitalize()} fireplace",
            name=f"Escea fire {serial}",
            serial_number=serial,
            configuration_url=f"http://{coordinator.client.host}/",
        )

    @property
    def fire_data(self) -> dict:
        return self.coordinator.data or {}
