"""Sensors Indevolt Watcher."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, PROTOCOLS
from .coordinator import IndevoltWatcherCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: IndevoltWatcherCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [IndevoltCountSensor(coordinator, p) for p in PROTOCOLS]
        + [IndevoltLastNewSensor(coordinator), IndevoltDiscoveriesSensor(coordinator)]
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
    """Dernier nouvel ID détecté (conservé après redémarrage)."""

    _attr_icon = "mdi:bell-ring"
    _attr_name = "Indevolt Last New ID"
    _attr_unique_id = "indevolt_watcher_last_new_id"

    @property
    def native_value(self) -> str:
        history = self.coordinator.history
        if not history:
            return "Aucun"
        e = history[-1]
        return f"{e['protocol']} #{e['id']} — {e.get('name', '')}"[:250]

    @property
    def extra_state_attributes(self) -> dict:
        history = self.coordinator.history
        return dict(history[-1]) if history else {}


class IndevoltDiscoveriesSensor(CoordinatorEntity, SensorEntity):
    """Nombre total de nouveaux IDs détectés depuis l'installation."""

    _attr_icon = "mdi:format-list-bulleted"
    _attr_name = "Indevolt Discoveries"
    _attr_unique_id = "indevolt_watcher_discoveries"
    _attr_native_unit_of_measurement = "IDs"

    @property
    def native_value(self) -> int:
        return len(self.coordinator.history)

    @property
    def extra_state_attributes(self) -> dict:
        last = self.coordinator.history[-10:]
        return {"derniers": [
            {"protocol": e["protocol"], "id": e["id"],
             "name": e.get("name", ""), "date": e.get("date", "")}
            for e in reversed(last)
        ]}
