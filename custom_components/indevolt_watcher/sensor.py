"""Sensors Indevolt Watcher."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import IndevoltWatcherCoordinator

PROTOCOLS = ["HTTP", "Modbus", "MQTT"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: IndevoltWatcherCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [IndevoltCountSensor(coordinator, p) for p in PROTOCOLS]
        + [IndevoltLastNewSensor(coordinator)]
    )


class IndevoltCountSensor(CoordinatorEntity, SensorEntity):
    """Nombre d'IDs documentés par protocole."""

    _attr_icon = "mdi:counter"
    _attr_native_unit_of_measurement = "IDs"

    def __init__(self, coordinator: IndevoltWatcherCoordinator, protocol: str) -> None:
        super().__init__(coordinator)
        self._protocol = protocol
        self._attr_name = f"Indevolt {protocol} Count"
        self._attr_unique_id = f"indevolt_watcher_{protocol.lower()}_count"

    @property
    def native_value(self) -> int:
        return len((self.coordinator.data or {}).get(self._protocol, {}))

    @property
    def extra_state_attributes(self) -> dict:
        entries = (self.coordinator.data or {}).get(self._protocol, {})
        return {"ids": sorted(int(k) for k in entries)}


class IndevoltLastNewSensor(CoordinatorEntity, SensorEntity):
    """Dernier nouvel ID détecté."""

    _attr_icon = "mdi:bell-ring"
    _attr_name = "Indevolt Last New ID"
    _attr_unique_id = "indevolt_watcher_last_new_id"

    def __init__(self, coordinator: IndevoltWatcherCoordinator) -> None:
        super().__init__(coordinator)
        self._last_new: dict | None = None

    @property
    def native_value(self) -> str:
        if self.coordinator.new_entries:
            self._last_new = self.coordinator.new_entries[-1]
        if not self._last_new:
            return "Aucun"
        e = self._last_new
        return f"{e['protocol']} #{e['id']} — {e.get('name', '')}"

    @property
    def extra_state_attributes(self) -> dict:
        return self._last_new or {}
