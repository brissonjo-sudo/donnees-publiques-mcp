"""Sonde fonctionnelle du service déployé : vrais appels, sources publiques.

Usage : python -m tests.sonde https://<service>/mcp
"""

from __future__ import annotations

import asyncio
import json
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from mcp_server.catalog import TOOL_NAMES

#: Personnes morales publiques et stables : Saint-Ouen-sur-Seine.
CONTROLES = (
    ("commune", {"code": "93070"}, "219300704"),
    ("entreprise", {"recherche": "219300704"}, "actif"),
    ("statistique_locale", {"jeu": "DS_POPULATIONS_REFERENCE", "code_geo": "93070"}, "COM-93070"),
)


async def sonder(url: str) -> list[str]:
    echecs: list[str] = []
    async with streamable_http_client(url) as flux:
        async with ClientSession(flux[0], flux[1]) as session:
            await session.initialize()
            noms = tuple(o.name for o in (await session.list_tools()).tools)
            if noms != TOOL_NAMES:
                echecs.append(f"outils annoncés : {noms}")
            for outil, arguments, attendu in CONTROLES:
                resultat = await session.call_tool(outil, arguments)
                texte = resultat.content[0].text
                if resultat.is_error:
                    echecs.append(f"{outil} : {texte}")
                    continue
                reponse = json.loads(texte)
                if attendu not in texte or not reponse["source"]["url"]:
                    echecs.append(f"{outil} : « {attendu} » ou la source manque")
                else:
                    print(f"ok {outil} ({len(texte)} caractères, millésime {reponse['millesime']})")
    return echecs


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    echecs = asyncio.run(asyncio.wait_for(sonder(sys.argv[1]), 300))
    for echec in echecs:
        print(f"::error::{echec}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
