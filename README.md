# Indevolt Watcher

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Intégration Home Assistant qui surveille la documentation officielle Indevolt
(HTTP API, Modbus, MQTT) et détecte les nouveaux registres pour les batteries SF/PF.

## Capteurs

| Capteur | Description |
|---|---|
| `sensor.indevolt_http_count` | Nombre d'IDs HTTP documentés |
| `sensor.indevolt_modbus_count` | Nombre d'IDs Modbus documentés |
| `sensor.indevolt_mqtt_count` | Nombre d'IDs MQTT documentés |
| `sensor.indevolt_last_new_id` | Dernier nouvel ID détecté (avec nom et description en attributs) |

## Installation via HACS

1. HACS → menu `...` → **Dépôts personnalisés**
2. Ajouter `https://github.com/matt59660/indevolt-watcher`, catégorie **Intégration**
3. Installer, puis redémarrer Home Assistant
4. Paramètres → Appareils et services → **Ajouter une intégration** → *Indevolt Watcher*

## Notification

Créer une automatisation avec comme déclencheur un changement d'état de
`sensor.indevolt_last_new_id` et l'action de notification de votre choix.
