"""Millésimes des populations de référence.

À compléter chaque année, en décembre, à la publication de l'Insee : une ligne par
millésime, et le fichier `data/populations_<millésime>.csv` s'il est disponible (seul
moyen d'obtenir la population totale d'un millésime remplacé dans Melodi). Un `fichier`
exige `url_fichier`, l'adresse de sa source, et `copie`, son nom court, cités dans les réponses.

`vigueur` est la date annoncée d'entrée en vigueur, `authentification` le décret identifié :
une date passée ne vaut pas authentification.

Décret n° 2025-1362 du 26 décembre 2025 : identifié et en vigueur sur Légifrance
(LEGITEXT000053179793, contrôle du 21/12/2026). Son texte intégral n'a pas pu être lu par
l'outil et les valeurs n'ont pas été comparées au texte.

Décret n° 2026-1319 du 28 décembre 2026 (JORFTEXT000055378039, Journal officiel du
30 décembre 2026) : numéro et objet relevés le 30/12/2026 dans l'index du Journal officiel
et dans la presse juridique. La fiche Légifrance n'a pas pu être lue, le connecteur ne
l'indexait pas encore, et les valeurs n'ont pas été comparées au texte.
"""

from __future__ import annotations

import csv
from datetime import date
from functools import lru_cache
from pathlib import Path

DONNEES = Path(__file__).resolve().parent / "data"

MILLESIMES: dict[str, dict] = {
    "2023": {
        "vigueur": date(2026, 1, 1),
        "geographie": "2025-01-01",
        "authentification": "décret n° 2025-1362 du 26 décembre 2025, valeurs non comparées",
        "fichier": "populations_2023.csv",
        "copie": "Copie datagouv",
        "url_fichier": ("https://github.com/datagouv/decoupage-administratif/blob/f50febe/"
                        "sources/donnees_communes.csv"),
    },
    "2025": {
        # Page Insee du catalogue Melodi : « entrent en vigueur au 1er janvier 2027 ».
        "vigueur": date(2027, 1, 1),
        "geographie": "2026-01-01",
        "authentification": "décret n° 2026-1319 du 28 décembre 2026, valeurs non comparées",
        "fichier": "populations_2025.csv",
        "copie": "Fichier Insee",
        "url_fichier": "https://www.insee.fr/fr/statistiques/fichier/9178186/ensemble.zip",
    },
}

#: Paris, Lyon, Marseille : le fichier ne porte que les arrondissements.
ARRONDISSEMENTS: dict[str, tuple[str, ...]] = {
    "75056": tuple(f"751{n:02d}" for n in range(1, 21)),
    "69123": tuple(f"693{n}" for n in range(81, 90)),
    "13055": tuple(f"132{n:02d}" for n in range(1, 17)),
}
CODES_ARRONDISSEMENTS = frozenset(c for codes in ARRONDISSEMENTS.values() for c in codes)


def millesime_en_vigueur(jour: date) -> str | None:
    passes = [m for m, v in MILLESIMES.items() if v["vigueur"] <= jour]
    return max(passes) if passes else None


def authentification(millesime: str | None) -> str | None:
    """Décret identifié pour le millésime, ou None."""
    return MILLESIMES.get(millesime or "", {}).get("authentification")


@lru_cache(maxsize=None)
def _lire(fichier: str) -> dict[str, tuple[int, int]]:
    with open(DONNEES / fichier, encoding="utf-8", newline="") as flux:
        table = {
            l["code"]: (int(l["municipale"]), int(l["totale"]))
            for l in csv.DictReader(flux, delimiter=";")
        }
    for commune, codes in ARRONDISSEMENTS.items():
        if all(c in table for c in codes):
            table[commune] = tuple(sum(table[c][i] for c in codes) for i in (0, 1))
    return table


def du_fichier(millesime: str, code: str) -> tuple[int, int] | None:
    """(municipale, totale) authentifiées, ou None."""
    fichier = MILLESIMES.get(millesime, {}).get("fichier")
    return _lire(fichier).get(code) if fichier else None
