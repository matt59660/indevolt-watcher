# Indevolt Watcher

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Intégration Home Assistant qui surveille la documentation officielle Indevolt et te prévient quand un **nouveau registre (ID)** apparaît pour les batteries SF/PF. Elle garde aussi la liste complète des IDs, pour que tu puisses les consulter quand tu veux.

> Projet communautaire, non officiel, sans lien avec Indevolt. Il lit la documentation publique d'Indevolt (HTTP, Modbus, MQTT), pas ta batterie.

## Installation

1. Dans HACS, menu `⋮` → **Dépôts personnalisés**
2. Colle `https://github.com/matt59660/indevolt-watcher`, catégorie **Intégration**
3. Installe, puis redémarre Home Assistant
4. Paramètres → Appareils et services → **Ajouter une intégration** → *Indevolt Watcher*

## Comment ça marche

- Tout est **automatique** : un scan à chaque démarrage de Home Assistant, puis toutes les 24 h. Aucune automatisation à créer.
- Le **premier scan** enregistre la liste de départ, sans alerte. Les nouveautés sont signalées à partir du scan suivant.
- Les données sont conservées après un redémarrage.

## Où retrouver la liste des IDs

### 1. Un tableau complet

Le fichier `all_registers.csv`, dans le dossier `/config/indevolt_watcher_integration/` (visible avec l'add-on File Editor). Il s'ouvre dans Excel ou LibreOffice. Tu y trouves, pour chaque ID : le protocole, le nom, l'unité, lecture/écriture et la description.

Les fichiers `snapshot_http.json`, `snapshot_modbus.json` et `snapshot_mqtt.json` contiennent les mêmes informations, un par protocole. Le fichier `history.json` garde toutes les nouveautés détectées, avec leur date.

### 2. Une recherche dans Home Assistant

Outils de développement → **Actions** → `indevolt_watcher.search`

- Tape un **numéro** (ex. `11009`) pour voir le détail d'un ID
- ou un **mot-clé** (ex. `meter`) pour chercher dans les noms et descriptions
- Tu peux limiter la recherche à un protocole (HTTP, Modbus ou MQTT)

### 3. Les capteurs

| Capteur | Description |
|---|---|
| `sensor.indevolt_http_count` | Nombre d'IDs HTTP connus |
| `sensor.indevolt_modbus_count` | Nombre d'IDs Modbus connus |
| `sensor.indevolt_mqtt_count` | Nombre d'IDs MQTT connus |
| `sensor.indevolt_last_new_id` | Dernier nouvel ID détecté, avec tous ses détails en attributs |
| `sensor.indevolt_discoveries` | Nombre total de nouveautés, et les 10 dernières en attribut |

## Scanner tout de suite

Outils de développement → **Actions** → `indevolt_watcher.refresh`

## Recevoir une notification (facultatif)

L'intégration n'envoie pas de notification toute seule. Si tu en veux une, crée une automatisation avec ce code (remplace `notify.notify` par ton service de notification) :

```yaml
alias: Indevolt - nouvel ID détecté
trigger:
  - platform: event
    event_type: indevolt_watcher_new_id
action:
  - service: notify.notify
    data:
      title: "Nouvel ID Indevolt"
      message: "{{ trigger.event.data.protocol }} #{{ trigger.event.data.id }} - {{ trigger.event.data.name }} : {{ trigger.event.data.description }}"
```

## Sources surveillées

La documentation officielle Indevolt sur GitHub : [`indevolt-doc`](https://github.com/INDEVOLT/indevolt-doc) (pages HTTP API, Modbus et MQTT).

## Photos
<img width="1828" height="473" alt="Capture d&#39;écran 2026-12-09 141709" src="https://github.com/user-attachments/assets/57e96597-c036-40d9-b0b3-b282440fa7cc" />
<img width="1820" height="697" alt="Capture d&#39;écran 2026-12-09 141556" src="https://github.com/user-attachments/assets/a6da16bf-39be-48e8-b872-e2450d6771b0" />


## Crédits

Développé par [@matt59660](https://github.com/matt59660) pour la communauté Indevolt SF/PF. Les retours et idées sont les bienvenus dans les [Issues](https://github.com/matt59660/indevolt-watcher/issues).
