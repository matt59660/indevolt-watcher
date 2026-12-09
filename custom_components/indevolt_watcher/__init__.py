"""Indevolt Watcher — surveillance des nouveaux registres Indevolt SF/PF."""
from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
import homeassistant.helpers.config_validation as cv

from .const import (DOMAIN, PLATFORMS, PROTOCOLS, SERVICE_REFRESH, SERVICE_SEARCH)
from .coordinator import IndevoltWatcherCoordinator
from .registry import search

SEARCH_SCHEMA = vol.Schema({
    vol.Optional("id"): vol.Coerce(int),
    vol.Optional("query"): cv.string,
    vol.Optional("protocol"): vol.In(PROTOCOLS),
})


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = IndevoltWatcherCoordinator(hass)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    if not hass.services.has_service(DOMAIN, SERVICE_SEARCH):

        async def handle_search(call: ServiceCall) -> dict:
            coord = next(iter(hass.data[DOMAIN].values()))
            results = search(coord.snapshots, call.data.get("id"),
                             call.data.get("query"), call.data.get("protocol"))
            return {"count": len(results), "results": results}

        async def handle_refresh(call: ServiceCall) -> None:
            for coord in hass.data[DOMAIN].values():
                await coord.async_request_refresh()

        hass.services.async_register(
            DOMAIN, SERVICE_SEARCH, handle_search, schema=SEARCH_SCHEMA,
            supports_response=SupportsResponse.ONLY)
        hass.services.async_register(DOMAIN, SERVICE_REFRESH, handle_refresh)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_SEARCH)
            hass.services.async_remove(DOMAIN, SERVICE_REFRESH)
    return unload_ok
