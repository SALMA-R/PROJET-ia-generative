"""Client du SDK officiel ; processus local fixé, aucune commande issue du modèle."""

import asyncio
import json
import os
import sys

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from maintidoc.core.errors import Forbidden
from maintidoc.core.execution import bounded_timeout, reserve_call


class MaintenanceMCP:
    def __init__(self, token, database_url, users_file):
        self.token, self.database_url, self.users_file = token, database_url, users_file

    async def _call(self, name, arguments):
        if name not in {"get_equipment_history", "get_open_tickets", "create_ticket"}:
            raise Forbidden("Outil non autorisé.")
        env = {
            **os.environ,
            "MAINTIDOC_MCP_USER_TOKEN": self.token,
            "MAINTIDOC_APP_DATABASE_URL": self.database_url,
            "MAINTIDOC_USERS_FILE": str(self.users_file),
        }
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "maintidoc.mcp_server.server"],
            env=env,
        )
        async with Client(parameters, read_timeout_seconds=bounded_timeout(30)) as client:
            result = await client.call_tool(name, arguments)
        # Lever nos erreurs après fermeture du TaskGroup du transport.
        if result.is_error:
            raise Forbidden("Outil MCP refusé ou indisponible.")
        data = result.structured_content
        if data is None:
            blocks = [block.text for block in result.content if block.type == "text"]
            if len(blocks) != 1:
                raise Forbidden("Format de réponse MCP invalide.")
            data = json.loads(blocks[0])
        if isinstance(data, dict) and set(data) == {"result"}:
            return data["result"]
        return data

    def call(self, name, arguments):
        reserve_call("mcp")
        return asyncio.run(self._call(name, arguments))
