# Indevolt Watcher

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)

Intégration Home Assistant qui surveille la documentation officielle Indevolt et te prévient quand un **nouveau registre (ID)** apparaît pour les batteries SF/PF, ou quand l'annotation d'un ID existant est **modifiée**. Elle garde aussi la liste complète des IDs, pour que tu puisses les consulter quand tu veux.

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

## Nouvel ID ou simple modification ?

L'intégration fait la différence :

- **Nouvel ID** : un numéro qui n'existait pas avant dans la doc. Il apparaît dans `sensor.indevolt_last_new_id`.
- **ID modifié** : un numéro qui existait déjà, mais dont le nom, la description, l'unité, les valeurs... ont changé. Il apparaît dans `sensor.indevolt_last_change`, avec l'ancienne et la nouvelle valeur de chaque champ modifié.

Si Indevolt change la mise en page d'une page de documentation et que des centaines d'IDs semblent modifiés d'un coup, l'intégration l'indique en une seule ligne (« mise à jour de la doc ») au lieu d'en lister un par un.

## Où retrouver la liste des IDs

### 1. Un tableau complet

Le fichier `all_registers.csv`, dans le dossier `/config/indevolt_watcher_integration/` (visible avec l'add-on File Editor). Il s'ouvre dans Excel ou LibreOffice. Tu y trouves, pour chaque ID : le protocole, le nom, l'unité, lecture/écriture et la description.

Les fichiers `snapshot_http.json`, `snapshot_modbus.json` et `snapshot_mqtt.json` contiennent les mêmes informations, un par protocole. Le fichier `history.json` garde toutes les nouveautés et modifications détectées, avec leur date.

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
| `sensor.indevolt_last_new_id` | Dernier **nouvel ID** détecté, avec tous ses détails en attributs |
| `sensor.indevolt_discoveries` | Nombre total de nouveaux IDs, et les 10 derniers en attribut |
| `sensor.indevolt_last_change` | Dernière **modification** d'un ID existant, avec l'ancienne et la nouvelle valeur en attribut |

## Scanner tout de suite

Outils de développement → **Actions** → `indevolt_watcher.refresh`

## Recevoir une notification (facultatif)

L'intégration n'envoie pas de notification toute seule. Elle émet deux évènements :

- `indevolt_watcher_new_id` : un nouvel ID est apparu
- `indevolt_watcher_id_changed` : un ID existant a été modifié

Pour être notifié d'un nouvel ID, crée une automatisation avec ce code (remplace `notify.notify` par ton service de notification) :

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

Pour être notifié d'une modification, utilise `event_type: indevolt_watcher_id_changed` avec ce message :

```yaml
message: "{{ trigger.event.data.protocol }} #{{ trigger.event.data.id }} modifié : {{ trigger.event.data.changes.keys() | list | join(', ') }}"
```

## Sources surveillées

La documentation officielle Indevolt sur GitHub : [`indevolt-doc`](https://github.com/INDEVOLT/indevolt-doc) (pages HTTP API, Modbus et MQTT).

## Crédits

Développé par [@matt59660](https://github.com/matt59660) pour la communauté Indevolt SF/PF. Les retours et idées sont les bienvenus dans les [Issues](https://github.com/matt59660/indevolt-watcher/issues).
