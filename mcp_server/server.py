"""Enregistrement des outils et transports (stdio ou HTTP diffusable sans état)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

if __package__ in (None, ""):  # lancement direct : python mcp_server/server.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from mcp_server import VERSION

INSTRUCTIONS = (
    "Données publiques françaises en lecture seule. Citez la source, le millésime et la "
    "date d'interrogation de chaque réponse. Ces outils donnent des données, pas des "
    "règles : un seuil, une obligation ou un délai se vérifie par recherche-juridique sur "
    "Légifrance. Si personne_physique vaut true, appliquez le cadrage dpo-ct avant toute "
    "réutilisation."
)
READ_ONLY = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)
#: Un appel d'outil tient en quelques centaines d'octets.
CORPS_MAX = 64 * 1024

server = MCPServer("Données publiques", instructions=INSTRUCTIONS, version=VERSION)


@server.custom_route("/health", methods=["GET"], include_in_schema=False)
async def health(_requete: Request) -> Response:
    return JSONResponse({"status": "ok", "version": VERSION})


def main() -> None:
    parser = argparse.ArgumentParser(description="Serveur MCP données publiques (lecture seule)")
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    args = parser.parse_args()
    logging.basicConfig(level=os.environ.get("MCP_LOG_LEVEL", "WARNING"), stream=sys.stderr)
    if args.transport == "stdio":
        server.run(transport="stdio")
        return
    server.run(
        transport="streamable-http",
        host=os.environ.get("MCP_HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")),
        stateless_http=True,
        json_response=True,
        max_request_body_size=CORPS_MAX,
    )


if __name__ == "__main__":
    main()
