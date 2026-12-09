"""Initialiser seulement les équipements fictifs, sans IA ni écrasement."""

from maintidoc.core.application import ApplicationOptions
from maintidoc.storage.maintenance import MaintenanceStore

if __name__ == "__main__":
    options = ApplicationOptions()
    store = MaintenanceStore(options.database_url, options.approval_ttl_seconds)
    store.seed()
    store.engine.dispose()
    print("Équipements DEMO-P100 et DEMO-C200 préparés ; aucune action industrielle.")
