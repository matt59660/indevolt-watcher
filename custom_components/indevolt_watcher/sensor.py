"""Sensors Indevolt Watcher."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, PROTOCOLS
from .coordinator import IndevoltWatcherCoordinator


def _is_new(entry: dict) -> bool:
    # Les anciennes entrées (avant v1.2.0) n'ont pas de "kind" : ce sont des nouveaux IDs
    return entry.get("kind", "new") == "new"


def _is_change(entry: dict) -> bool:
    return entry.get("kind") in ("modified", "bulk_modified")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: IndevoltWatcherCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [IndevoltCountSensor(coordinator, p) for p in PROTOCOLS]
        + [IndevoltLastNewSensor(coordinator),
           IndevoltDiscoveriesSensor(coordinator),
           IndevoltLastChangeSensor(coordinator)]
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
    """Dernier NOUVEL ID détecté (conservé après redémarrage)."""

    _attr_icon = "mdi:bell-ring"
    _attr_name = "Indevolt Last New ID"
    _attr_unique_id = "indevolt_watcher_last_new_id"

    def _last(self) -> dict | None:
        return next((e for e in reversed(self.coordinator.history) if _is_new(e)), None)

    @property
    def native_value(self) -> str:
        e = self._last()
        if not e:
            return "Aucun"
        return f"{e['protocol']} #{e['id']} — {e.get('name', '')}"[:250]

    @property
    def extra_state_attributes(self) -> dict:
        e = self._last()
        return dict(e) if e else {}


class IndevoltDiscoveriesSensor(CoordinatorEntity, SensorEntity):
    """Nombre total de nouveaux IDs détectés depuis l'installation."""

    _attr_icon = "mdi:format-list-bulleted"
    _attr_name = "Indevolt Discoveries"
    _attr_unique_id = "indevolt_watcher_discoveries"
    _attr_native_unit_of_measurement = "IDs"

    def _news(self) -> list[dict]:
        return [e for e in self.coordinator.history if _is_new(e)]

    @property
    def native_value(self) -> int:
        return len(self._news())

    @property
    def extra_state_attributes(self) -> dict:
        return {"derniers": [
            {"protocol": e["protocol"], "id": e["id"],
             "name": e.get("name", ""), "date": e.get("date", "")}
            for e in reversed(self._news()[-10:])
        ]}


class IndevoltLastChangeSensor(CoordinatorEntity, SensorEntity):
    """Dernière MODIFICATION d'un ID existant (nom, description, unité...)."""

    _attr_icon = "mdi:file-document-edit-outline"
    _attr_name = "Indevolt Last Change"
    _attr_unique_id = "indevolt_watcher_last_change"

    def _changes(self) -> list[dict]:
        return [e for e in self.coordinator.history if _is_change(e)]

    @property
    def native_value(self) -> str:
        changes = self._changes()
        if not changes:
            return "Aucun"
        e = changes[-1]
        if e["kind"] == "bulk_modified":
            return f"{e['protocol']} : {e['count']} IDs modifiés (mise à jour de la doc)"
        fields = ", ".join(e["changes"])
        return f"{e['protocol']} #{e['id']} — {e.get('name', '')} (modifié : {fields})"[:250]

    @property
    def extra_state_attributes(self) -> dict:
        changes = self._changes()
        if not changes:
            return {}
        attrs = dict(changes[-1])
        attrs["nombre_total"] = len(changes)
        return attrs
