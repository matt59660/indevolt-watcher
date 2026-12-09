# Indevolt Watcher

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Intégration Home Assistant qui surveille la documentation officielle Indevolt
(HTTP API, Modbus, MQTT), garde la liste complète des registres et détecte les
nouveaux IDs pour les batteries SF/PF.

## Capteurs

| Capteur | Description |
|---|---|
| `sensor.indevolt_http_count` / `_modbus_count` / `_mqtt_count` | Nombre d'IDs connus (attribut `ids` = liste des numéros) |
| `sensor.indevolt_last_new_id` | Dernier nouvel ID détecté, avec tous ses détails en attributs |
| `sensor.indevolt_discoveries` | Nombre total de nouveautés détectées, et les 10 dernières en attribut |

## Fichiers (dans `/config/indevolt_watcher_integration/`)

| Fichier | Contenu |
|---|---|
| `all_registers.csv` | Tableau complet des 3 protocoles (ouvrable dans Excel / LibreOffice) |
| `snapshot_http.json`, `snapshot_modbus.json`, `snapshot_mqtt.json` | Tables complètes : nom, type, R/W, unité, valeurs, description |
| `history.json` | Historique de toutes les nouveautés détectées, avec la date |

Ces fichiers sont conservés après un redémarrage de Home Assistant.

## Services

- `indevolt_watcher.search` : cherche un registre par `id` et/ou `query` (mot-clé), avec `protocol` en option. Renvoie le détail complet.
- `indevolt_watcher.refresh` : lance un scan immédiat.

## Évènement

Chaque nouvel ID déclenche l'évènement `indevolt_watcher_new_id` (avec protocole, id, nom, description, date),
utilisable dans une automatisation si besoin.

## Installation via HACS

1. HACS → menu `...` → **Dépôts personnalisés**
2. Ajouter `https://github.com/matt59660/indevolt-watcher`, catégorie **Intégration**
3. Installer, puis redémarrer Home Assistant
4. Paramètres → Appareils et services → **Ajouter une intégration** → *Indevolt Watcher*

Le premier scan enregistre la référence sans alerte ; les nouveautés sont détectées dès le suivant (toutes les 24 h).
