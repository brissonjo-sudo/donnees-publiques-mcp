"""Sonde fonctionnelle du service déployé : vrais appels, sources publiques.

Usage : python -m tests.sonde https://<service>/mcp
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from mcp_server import contrat
from mcp_server.catalog import TOOL_NAMES
from mcp_server.contrat import TAILLE_MAX
from mcp_server.outils.commune import ALERTE_DGF
from mcp_server.outils.entreprise import IMPOSEES

#: Personnes morales publiques et stables : Saint-Ouen-sur-Seine.
CONTROLES = (
    ("commune", {"code": "93070"}),
    ("entreprise", {"recherche": "219300704"}),
    ("statistique_locale", {"jeu": "DS_POPULATIONS_REFERENCE", "code_geo": "93070"}),
)
HOTES_ATTENDUS = {
    "commune": {"api.insee.fr", "github.com"},
    "entreprise": {"recherche-entreprises.api.gouv.fr"},
    "statistique_locale": {"api.insee.fr"},
}

#: La date d'interrogation peut venir du cache : 24 h au plus, et une marge d'horloge.
ANCIENNETE_MAX = timedelta(hours=25)
AVANCE_MAX = timedelta(minutes=5)
RESERVE_SIRENE = re.compile(
    r"Pas de millésime : données Sirene, fiche mise à jour par l'Insee le "
    r"(?:(\d{4}-\d{2}-\d{2})|date inconnue)\."
)
#: Le serveur ajoute ce signe à tout texte raccourci, et l'alerte qui l'annonce le contient.
COUPURE = "…"


def _date_correcte(valeur) -> bool:
    try:
        instant = datetime.fromisoformat(valeur)
    except (TypeError, ValueError):
        return False
    if instant.tzinfo is None:
        return False
    return -AVANCE_MAX <= contrat.maintenant() - instant <= ANCIENNETE_MAX


def _reserve_entiere(alerte: str) -> bool:
    """La phrase complète, jusqu'au point final, avec une date réelle et non future."""
    trouve = RESERVE_SIRENE.fullmatch(alerte)
    if not trouve:
        return False
    if trouve[1] is None:
        return True
    try:
        return date.fromisoformat(trouve[1]) <= contrat.maintenant().date()
    except ValueError:
        return False


def _nombre(valeur) -> bool:
    return isinstance(valeur, (int, float)) and not isinstance(valeur, bool) and valeur > 0


def _metier(outil: str, reponse: dict, donnees: dict) -> list[str]:
    """Contrôles sur les champs, jamais sur le texte : une URL ou une alerte ne prouve rien."""
    if outil == "commune":
        premiere = (donnees.get("populations") or [{}])[0]
        return [motif for motif, correct in (
            ("code INSEE inattendu", donnees.get("code") == "93070"),
            ("SIREN inattendu", donnees.get("siren") == "219300704"),
            ("population municipale absente", _nombre(premiere.get("municipale"))),
            ("millésime absent", bool(reponse.get("millesime"))),
            ("statut ou origine de la population absent",
             bool(premiere.get("statut")) and bool(premiere.get("origine"))),
            ("authentification non renseignée", "authentification" in premiere),
            ("source en retard", all(p.get("statut") != "ancienne"
                                     for p in donnees.get("populations") or [])),
            ("alerte sur la population DGF absente", ALERTE_DGF in reponse["alertes"]),
        ) if not correct]
    if outil == "entreprise":
        alertes = reponse["alertes"]
        return [motif for motif, correct in (
            ("SIREN inattendu", donnees.get("siren") == "219300704"),
            ("état administratif inattendu", donnees.get("etat") == "actif"),
            # La commune est une personne morale entièrement diffusée : les deux indicateurs
            # sont présents et faux, et aucune mise en garde de cadrage ne les contredit.
            ("indicateur personne_physique inattendu", reponse.get("personne_physique") is False),
            ("indicateur diffusion_partielle inattendu",
             donnees.get("diffusion_partielle") is False),
            ("réserve contraire aux indicateurs", not any(a in IMPOSEES for a in alertes)),
            ("millésime inattendu", reponse.get("millesime", "") is None),
            ("réserve sur le millésime absente ou incomplète",
             any(_reserve_entiere(a) for a in alertes)),
            ("réponse raccourcie", COUPURE not in json.dumps(reponse, ensure_ascii=False)),
        ) if not correct]
    observations = donnees.get("observations") or []
    return [motif for motif, correct in (
        ("territoire inattendu", donnees.get("territoire") == "COM-93070"),
        ("aucune observation chiffrée", any(_nombre(o.get("valeur")) for o in observations)),
        ("millésime absent", bool(reponse.get("millesime"))),
    ) if not correct]


def verifier(outil: str, texte: str) -> list[str]:
    """Motifs d'échec d'une réponse d'outil ; liste vide si elle est correcte."""
    if len(texte) > TAILLE_MAX:
        return [f"réponse de {len(texte)} caractères"]
    try:
        reponse = json.loads(texte)
        hote = urlsplit(reponse["source"]["url"]).hostname
        donnees, alertes = reponse["donnees"], reponse["alertes"]
    except (ValueError, KeyError, TypeError):
        return ["réponse hors contrat"]
    if not isinstance(donnees, dict):
        return ["aucune donnée"]
    if not isinstance(alertes, list) or not all(isinstance(a, str) for a in alertes):
        return ["alertes hors contrat"]
    motifs = [] if hote in HOTES_ATTENDUS[outil] else [f"source inattendue : {hote}"]
    if not _date_correcte(reponse.get("interroge_le")):
        motifs.append("date d'interrogation absente ou hors limites")
    return motifs + _metier(outil, reponse, donnees)


async def sonder(url: str) -> list[str]:
    echecs: list[str] = []
    async with streamable_http_client(url) as flux:
        async with ClientSession(flux[0], flux[1]) as session:
            await session.initialize()
            noms = tuple(o.name for o in (await session.list_tools()).tools)
            if noms != TOOL_NAMES:
                echecs.append(f"outils annoncés : {noms}")
            for outil, arguments in CONTROLES:
                resultat = await session.call_tool(outil, arguments)
                texte = resultat.content[0].text
                motifs = [texte] if resultat.is_error else verifier(outil, texte)
                echecs += [f"{outil} : {motif}" for motif in motifs]
                if not motifs:
                    millesime = json.loads(texte)["millesime"]
                    print(f"ok {outil} ({len(texte)} caractères, millésime {millesime})")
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
