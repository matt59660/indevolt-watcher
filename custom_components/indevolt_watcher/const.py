"""Constantes Indevolt Watcher."""
DOMAIN = "indevolt_watcher"
PLATFORMS = ["sensor"]

PROTOCOLS = ["HTTP", "Modbus", "MQTT"]

# Dossier de données, créé dans /config (visible dans File Editor)
DATA_DIRNAME = "indevolt_watcher_integration"
HISTORY_LIMIT = 500

EVENT_NEW_ID = "indevolt_watcher_new_id"
EVENT_CHANGED_ID = "indevolt_watcher_id_changed"
SERVICE_SEARCH = "search"
SERVICE_REFRESH = "refresh"
