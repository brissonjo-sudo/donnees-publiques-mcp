"""Enregistrement des outils et transports (stdio ou HTTP diffusable sans état)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from collections.abc import Callable
from pathlib import Path

if __package__ in (None, ""):  # lancement direct : python mcp_server/server.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from mcp_server import VERSION, contrat
from mcp_server.outils.commune import commune as _commune
from mcp_server.outils.entreprise import entreprise as _entreprise
from mcp_server.outils.statistique_locale import statistique_locale as _statistique_locale
from mcp_server.transport import ErreurSource

INSTRUCTIONS = (
    "Données publiques françaises en lecture seule. Citez la source, le millésime et la "
    "date d'interrogation de chaque réponse. Ces outils donnent des données, pas des "
    "règles : un seuil, une obligation ou un délai se vérifie par recherche-juridique sur "
    "Légifrance. Si personne_physique ou diffusion_partielle vaut true, appliquez le "
    "cadrage dpo-ct avant toute réutilisation. Après une période d'inactivité, le premier appel peut être lent."
)
# openWorldHint=False comme dans droit-francais-skill : une lecture ne publie rien.
READ_ONLY = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)
LOGGER = logging.getLogger("donnees_publiques.serveur")
#: Un appel d'outil tient en quelques centaines d'octets.
CORPS_MAX = 64 * 1024

#: WARNING par défaut : le niveau INFO journalise les adresses des clients.
NIVEAU_JOURNAL = os.environ.get("MCP_LOG_LEVEL", "WARNING").upper()

server = MCPServer(
    "Données publiques", instructions=INSTRUCTIONS, version=VERSION, log_level=NIVEAU_JOURNAL
)


def _appeler(fonction: Callable[..., str], *args: object) -> str:
    contrat.oublier_interrogations()
    try:
        return fonction(*args)
    except (ValueError, ErreurSource) as exc:
        raise ToolError(str(exc)) from None
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        LOGGER.error("forme inattendue outil=%s type=%s", fonction.__name__, type(exc).__name__)
        raise ToolError("Réponse inattendue de la source, donnée non vérifiée.") from None


@server.tool(
    name="commune",
    title="Fiche d'une commune",
    description=(
        "Commune française : code INSEE, SIREN, EPCI, département, région, codes postaux, "
        "populations municipale et totale datées. Entrée : code (code INSEE, pas le code "
        "postal) ou nom, avec departement s'il y a des homonymes. Population municipale "
        "Insee. La population DGF, utilisée pour les dotations, est publiée par la DGCL et "
        "diffère : ne pas les confondre. Deux millésimes peuvent être renvoyés : citer celui "
        "en vigueur sauf demande contraire. Un seuil se vérifie par recherche-juridique."
    ),
    annotations=READ_ONLY,
    structured_output=False,
)
def commune(code: str | None = None, nom: str | None = None, departement: str | None = None) -> str:
    return _appeler(_commune, code, nom, departement)


@server.tool(
    name="entreprise",
    title="Fiche d'une entreprise",
    description=(
        "Existence et état administratif d'une entreprise (Sirene) : dénomination, actif ou "
        "cessé et date de cessation, catégorie juridique, effectif, siège, établissement. "
        "Entrée : SIREN (9 chiffres), SIRET (14 chiffres) ou dénomination (5 résultats au "
        "plus). Ne qualifie ni la capacité d'un candidat ni la régularité d'une candidature : "
        "c'est le rôle de dcp-fpt. Si personne_physique ou diffusion_partielle vaut true, "
        "cadrer avec dpo-ct."
    ),
    annotations=READ_ONLY,
    structured_output=False,
)
def entreprise(recherche: str) -> str:
    return _appeler(_entreprise, recherche)


@server.tool(
    name="statistique_locale",
    title="Statistiques locales de l'Insee",
    description=(
        "Statistiques Insee par territoire (API Melodi), en trois temps : 1) recherche="
        "mots-clés pour trouver un jeu ; 2) jeu seul pour voir ses dimensions ; 3) jeu et "
        "code_geo (code INSEE de commune, ou EPCI-, DEP-, REG- suivi du code), avec filtres="
        "{dimension: code}. Pour la population en vigueur d'une commune, utiliser commune. Ne "
        "couvre ni Mayotte ni la délinquance (SSMSI). Citer l'unité, la période et la source."
    ),
    annotations=READ_ONLY,
    structured_output=False,
)
def statistique_locale(
    recherche: str | None = None,
    jeu: str | None = None,
    code_geo: str | None = None,
    filtres: dict[str, str] | None = None,
) -> str:
    return _appeler(_statistique_locale, recherche, jeu, code_geo, filtres)


@server.custom_route("/health", methods=["GET"], include_in_schema=False)
async def health(_requete: Request) -> Response:
    return JSONResponse({"status": "ok", "version": VERSION})


def main() -> None:
    parser = argparse.ArgumentParser(description="Serveur MCP données publiques (lecture seule)")
    parser.add_argument("--transport", choices=("stdio", "streamable-http"), default="stdio")
    args = parser.parse_args()
    logging.basicConfig(level=NIVEAU_JOURNAL, stream=sys.stderr)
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
