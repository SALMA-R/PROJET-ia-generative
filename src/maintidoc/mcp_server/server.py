"""Serveur MCP STDIO réel : identité imposée par environnement du processus hôte."""

import os
from functools import wraps

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from maintidoc.core.application import ApplicationOptions
from maintidoc.core.errors import MaintiDocError
from maintidoc.core.settings import Settings
from maintidoc.security.auth import authenticate
from maintidoc.storage.maintenance import MaintenanceStore


def create_server(store=None, user_provider=None):
    options = ApplicationOptions()
    store = store or MaintenanceStore(options.database_url, options.approval_ttl_seconds)

    def identity():
        if user_provider is not None:
            return user_provider()
        return authenticate(os.environ.get("MAINTIDOC_MCP_USER_TOKEN", ""), Settings().users_file)

    server = MCPServer("MaintiDoc — maintenance exclusivement fictive")

    def guarded(function):
        @wraps(function)
        def checked(*args, **kwargs):
            try:
                return function(*args, **kwargs)
            except MaintiDocError:
                raise ToolError("Action refusée par la politique de démonstration.") from None

        return checked

    @server.tool()
    @guarded
    def get_equipment_history(equipment_id: str) -> dict:
        """Consulter l'historique FICTIF d'un équipement autorisé."""
        return store.history(equipment_id, identity())

    @server.tool()
    @guarded
    def get_open_tickets(equipment_id: str) -> list[dict]:
        """Lister les tickets FICTIFS autorisés."""
        return store.open_tickets(equipment_id, identity())

    @server.tool()
    @guarded
    def create_ticket(equipment_id: str, title: str, description: str, approval_token: str) -> dict:
        """Créer un ticket FICTIF, uniquement avec autorisation serveur exacte et valide."""
        if not 3 <= len(title) <= 200 or not 3 <= len(description) <= 4000:
            raise ValueError("Contenu du ticket invalide.")
        return store.create_ticket(equipment_id, title, description, approval_token, identity())

    return server


if __name__ == "__main__":
    create_server().run(transport="stdio")
