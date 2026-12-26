"""Coordinator Indevolt Watcher — scan quotidien, stockage disque, détection des nouveautés."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DATA_DIRNAME, EVENT_CHANGED_ID, EVENT_NEW_ID, HISTORY_LIMIT
from .registry import (compute_changes, compute_new, fetch_all_registers,
                       load_state, save_state)

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(hours=24)


class IndevoltWatcherCoordinator(DataUpdateCoordinator):
    """Rafraîchit les registres toutes les 24 h et les garde sur disque."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(hass, _LOGGER, name="Indevolt Watcher",
                         update_interval=SCAN_INTERVAL)
        self.directory = hass.config.path(DATA_DIRNAME)
        self.snapshots: dict[str, dict] = {}
        self.history: list[dict] = []
        self.new_entries: list[dict] = []
        self.changed_entries: list[dict] = []
        self._loaded = False

    async def _async_update_data(self) -> dict:
        if not self._loaded:
            self.snapshots, self.history = await self.hass.async_add_executor_job(
                load_state, self.directory)
            self._loaded = True

        try:
            fetched = await self.hass.async_add_executor_job(fetch_all_registers)
        except Exception as err:
            raise UpdateFailed(f"Erreur lors de la mise à jour : {err}") from err

        date = dt_util.now().isoformat(timespec="seconds")
        new = compute_new(self.snapshots, fetched, date)
        changed = compute_changes(self.snapshots, fetched, date)

        for protocol, entries in fetched.items():
            self.snapshots[protocol] = entries

        if new or changed:
            _LOGGER.info("Indevolt : %d nouveau(x) ID, %d modification(s)",
                         len(new), len(changed))
            self.history = (self.history + new + changed)[-HISTORY_LIMIT:]
            for record in new:
                self.hass.bus.async_fire(EVENT_NEW_ID, record)
            for record in changed:
                self.hass.bus.async_fire(EVENT_CHANGED_ID, record)
        self.new_entries = new
        self.changed_entries = changed

        try:
            await self.hass.async_add_executor_job(
                save_state, self.directory, self.snapshots, self.history)
        except OSError as err:
            _LOGGER.error("Écriture des fichiers impossible : %s", err)

        return dict(self.snapshots)
