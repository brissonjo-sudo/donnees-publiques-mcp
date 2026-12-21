"""API Découpage administratif : identité des communes. La population n'y a pas de millésime."""

from __future__ import annotations

import unicodedata
from typing import Any
from urllib.parse import urlencode

from mcp_server import transport

BASE = "https://geo.api.gouv.fr/communes"
CHAMPS = "code,nom,siren,epci,departement,region,codesPostaux,population"


def normaliser(nom: str) -> str:
    """Comparaison de noms sans accents, casse, traits d'union ni « St » abrégé."""
    sans = "".join(c for c in unicodedata.normalize("NFKD", nom) if not unicodedata.combining(c))
    mots = "".join(c if c.isalnum() else " " for c in sans.lower()).split()
    return " ".join({"st": "saint", "ste": "sainte"}.get(m, m) for m in mots)


def url_commune(code: str) -> str:
    return f"{BASE}/{code}?{urlencode({'fields': CHAMPS})}"


def par_code(code: str) -> dict[str, Any] | None:
    try:
        return transport.get_json(url_commune(code), ttl=transport.JOUR)
    except transport.ErreurSource as exc:
        if exc.statut == 404:
            return None
        raise


def url_recherche(nom: str, departement: str | None = None) -> str:
    params = {"nom": nom, "fields": "code,nom,departement", "boost": "population", "limit": 50}
    if departement:
        params["codeDepartement"] = departement
    return f"{BASE}?{urlencode(params)}"


def par_nom(nom: str, departement: str | None = None) -> list[dict[str, Any]]:
    """Candidats classés par l'API. La recherche amont est floue : comparer les noms ensuite."""
    return transport.get_json(url_recherche(nom, departement), ttl=transport.JOUR)
