"""Logique pure (sans Home Assistant) : téléchargement, parsing, stockage, recherche."""
from __future__ import annotations

import csv
import html
import json
import logging
import os
import re
import urllib.request

_LOGGER = logging.getLogger(__name__)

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

CSV_COLUMNS = ["protocol", "id", "name", "type", "rw", "unit", "enum", "api",
               "value", "scale", "system", "register_type", "version", "description"]


# ---------- Téléchargement et parsing ----------

def _fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def _clean_cell(raw: str) -> str:
    raw = re.sub(r"<br\s*/?>", " | ", raw, flags=re.IGNORECASE)
    raw = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(raw).replace("\xa0", " ").strip()


def parse_html_table(source: str, fields: list) -> dict:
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


def parse_modbus_table(source: str) -> dict:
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
    """Télécharge les 3 sources. Ne renvoie que les protocoles lus avec succès."""
    result: dict[str, dict] = {}
    for protocol, url in URLS.items():
        try:
            source = _fetch(url)
            if protocol == "Modbus":
                entries = parse_modbus_table(source)
            else:
                fields = HTTP_FIELDS if protocol == "HTTP" else MQTT_FIELDS
                entries = parse_html_table(source, fields)
            if entries:
                result[protocol] = entries
            else:
                _LOGGER.error("Aucune entrée extraite pour %s", protocol)
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Erreur fetch %s : %s", protocol, err)
    if not result:
        raise RuntimeError("Aucune source Indevolt n'a pu être lue")
    return result


# ---------- Comparaison ----------

def compute_new(previous: dict, fetched: dict, date: str) -> list[dict]:
    """Nouveaux IDs. Un protocole sans snapshot précédent est initialisé sans alerte."""
    records = []
    for protocol, entries in fetched.items():
        prev = previous.get(protocol)
        if not prev:
            continue
        for key in sorted(set(entries) - set(prev), key=int):
            records.append({"protocol": protocol, "date": date, "kind": "new", **entries[key]})
    return records


def _norm(value) -> str:
    return " ".join(str(value).split())


# Au-delà de ce seuil, on considère que c'est le format de la page qui a changé
# (colonne ajoutée, etc.) et on ne liste pas chaque ID un par un.
BULK_MIN = 20
BULK_RATIO = 0.10


def compute_changes(previous: dict, fetched: dict, date: str) -> list[dict]:
    """IDs existants dont le nom, la description, l'unité, etc. ont changé."""
    records = []
    for protocol, entries in fetched.items():
        prev = previous.get(protocol)
        if not prev:
            continue
        protocol_changes = []
        for key in sorted(set(entries) & set(prev), key=int):
            old, new = prev[key], entries[key]
            diff = {}
            for field in (set(old) | set(new)) - {"id"}:
                if _norm(old.get(field, "")) != _norm(new.get(field, "")):
                    diff[field] = {"old": old.get(field, ""), "new": new.get(field, "")}
            if diff:
                protocol_changes.append({
                    "protocol": protocol, "date": date, "kind": "modified",
                    "id": new["id"], "name": new.get("name", ""), "changes": diff,
                })
        if len(protocol_changes) > max(BULK_MIN, int(len(prev) * BULK_RATIO)):
            records.append({"protocol": protocol, "date": date,
                            "kind": "bulk_modified", "count": len(protocol_changes)})
        else:
            records.extend(protocol_changes)
    return records


# ---------- Stockage sur disque ----------

def _write_json(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _read_json(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def load_state(directory: str) -> tuple[dict, list]:
    snapshots: dict[str, dict] = {}
    for protocol in URLS:
        data = _read_json(os.path.join(directory, f"snapshot_{protocol.lower()}.json"), {})
        if isinstance(data, dict) and data:
            snapshots[protocol] = data
    history = _read_json(os.path.join(directory, "history.json"), [])
    return snapshots, history if isinstance(history, list) else []


def save_state(directory: str, snapshots: dict, history: list) -> None:
    os.makedirs(directory, exist_ok=True)
    for protocol, entries in snapshots.items():
        _write_json(os.path.join(directory, f"snapshot_{protocol.lower()}.json"), entries)
    _write_json(os.path.join(directory, "history.json"), history)

    # Tableau lisible dans Excel / LibreOffice
    path = os.path.join(directory, "all_registers.csv")
    with open(path + ".tmp", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore", delimiter=";")
        writer.writeheader()
        for protocol in URLS:
            for key in sorted(snapshots.get(protocol, {}), key=int):
                writer.writerow({"protocol": protocol, **snapshots[protocol][key]})
    os.replace(path + ".tmp", path)


# ---------- Recherche ----------

def search(snapshots: dict, reg_id: int | None = None, query: str | None = None,
           protocol: str | None = None, limit: int = 50) -> list[dict]:
    q = query.lower().strip() if query else None
    results = []
    for proto, entries in snapshots.items():
        if protocol and proto != protocol:
            continue
        for key in sorted(entries, key=int):
            entry = entries[key]
            if reg_id is not None and entry.get("id") != reg_id:
                continue
            if q:
                text = " ".join(str(entry.get(k, "")) for k in ("name", "description", "enum")).lower()
                if q not in text:
                    continue
            results.append({"protocol": proto, **entry})
            if len(results) >= limit:
                return results
    return results
