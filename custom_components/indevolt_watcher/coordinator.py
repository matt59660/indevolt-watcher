"""Coordinator Indevolt Watcher — téléchargement et parsing des registres."""
from __future__ import annotations

import html
import logging
import re
import ssl
import urllib.request
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(hours=24)

BASE_URL = "https://raw.githubusercontent.com/INDEVOLT/indevolt-doc/main/docs/hardware/open-data/"
URLS = {
    "HTTP": BASE_URL + "http-api.md",
    "Modbus": BASE_URL + "modbus-register-table.md",
    "MQTT": BASE_URL + "mqtt-data-points.md",
}

HTTP_FIELDS = ["type", "rw", "unit", "name", "enum", "api", "description"]
MQTT_FIELDS = ["type", "rw", "unit", "name", "enum", "description"]
MODBUS_FIELDS = ["name", "value", "type", "scale", "unit", "rw",
                 "system", "register_type", "version", "description"]


def _fetch(url: str) -> str:
    context = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30, context=context) as r:
        return r.read().decode("utf-8", errors="replace")


def _clean_cell(raw: str) -> str:
    raw = re.sub(r"<br\s*/?>", " | ", raw, flags=re.IGNORECASE)
    raw = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(raw).replace("\xa0", " ").strip()


def _parse_html_table(source: str, fields: list) -> dict:
    entries = {}
    for block in re.finditer(r"<tr>(.*?)</tr>", source, re.DOTALL):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", block.group(1), re.DOTALL)
        cells = [_clean_cell(t) for t in tds]
        if not cells or not re.match(r"^\d{2,5}$", cells[0]):
            continue
        n = int(cells[0])
        if not 70 <= n <= 60000:
            continue
        entry = {"id": n}
        for i, field in enumerate(fields):
            entry[field] = cells[i + 1] if i + 1 < len(cells) else ""
        entries.setdefault(str(n), entry)
    return entries


def _parse_modbus_table(source: str) -> dict:
    entries = {}
    for line in source.splitlines():
        if not re.match(r"\|\s*\d{2,5}\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        n = int(cells[0])
        if not 70 <= n <= 60000:
            continue
        entry = {"id": n}
        for i, field in enumerate(MODBUS_FIELDS):
            entry[field] = cells[i + 1] if i + 1 < len(cells) else ""
        entries.setdefault(str(n), entry)
    return entries


def fetch_all_registers() -> dict[str, dict]:
    """Télécharge et parse les 3 sources. Lève une erreur si tout échoue."""
    result: dict[str, dict] = {}
    for protocol, url in URLS.items():
        try:
            source = _fetch(url)
            if protocol == "Modbus":
                result[protocol] = _parse_modbus_table(source)
            else:
                fields = HTTP_FIELDS if protocol == "HTTP" else MQTT_FIELDS
                result[protocol] = _parse_html_table(source, fields)
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Erreur fetch %s : %s", protocol, err)
    if not any(result.values()):
        raise RuntimeError("Aucune source Indevolt n'a pu être lue")
    return result


class IndevoltWatcherCoordinator(DataUpdateCoordinator):
    """Rafraîchit les registres toutes les 24 h."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(hass, _LOGGER, name="Indevolt Watcher",
                         update_interval=SCAN_INTERVAL)
        self.previous: dict[str, dict] = {}
        self.new_entries: list[dict] = []

    async def _async_update_data(self) -> dict:
        try:
            current = await self.hass.async_add_executor_job(fetch_all_registers)
        except Exception as err:
            raise UpdateFailed(f"Erreur lors de la mise à jour : {err}") from err

        self.new_entries = []
        if self.previous:  # pas d'alerte au tout premier scan
            for protocol, entries in current.items():
                prev_keys = set(self.previous.get(protocol, {}))
                for key in sorted(set(entries) - prev_keys, key=int):
                    self.new_entries.append({"protocol": protocol, **entries[key]})

        self.previous = current
        return current
