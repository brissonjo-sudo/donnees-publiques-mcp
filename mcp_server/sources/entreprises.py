"""API Recherche d'entreprises (direction interministérielle du numérique, données Sirene).

`minimal=true` avec `include=siege,matching_etablissements` : les dirigeants et les
données financières ne sont pas demandés (minimisation).
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from mcp_server import transport

BASE = "https://recherche-entreprises.api.gouv.fr/search"
DONNEES = Path(__file__).resolve().parents[1] / "data"


def url_recherche(q: str, par_page: int = 1) -> str:
    params = {"q": q, "minimal": "true", "include": "siege,matching_etablissements", "per_page": par_page}
    return f"{BASE}?{urlencode(params)}"


def rechercher(q: str, par_page: int = 1) -> dict[str, Any]:
    return transport.get_json(url_recherche(q, par_page), ttl=transport.HEURE)


@lru_cache(maxsize=None)
def _table(nom: str) -> dict[str, str]:
    return json.loads((DONNEES / nom).read_text(encoding="utf-8"))


def libelle_nature_juridique(code: str | None) -> str | None:
    return (_table("natures_juridiques.json").get(code or "") or "").strip() or None


def libelle_effectif(code: str | None) -> str | None:
    return _table("tranches_effectifs.json").get(code or "")
