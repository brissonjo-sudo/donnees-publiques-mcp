"""Reconstruit `mcp_server/data/populations_<millésime>.csv` depuis la source épinglée.

Sources, avec empreintes dans `mcp_server/data/PROVENANCE.md` :
- 2023 : `datagouv/decoupage-administratif`, `sources/donnees_communes.csv`, au commit indiqué
  (Licence Ouverte) ;
- 2025 : Insee, archive « Populations de référence 2025 » (`ensemble.zip`), fichier
  `donnees_communes.csv` à extraire avant la conversion (données publiques, Insee à citer).

Usage : python -I outils_donnees/populations.py <donnees_communes.csv> <sortie.csv>
"""

from __future__ import annotations

import csv
import sys


def convertir(entree: str, sortie: str) -> int:
    """Garde code, population municipale et totale, dans l'ordre de la source."""
    with open(entree, encoding="utf-8-sig", newline="") as flux:
        lignes = [(l["COM"], int(l["PMUN"]), int(l["PTOT"]))
                  for l in csv.DictReader(flux, delimiter=";")]
    with open(sortie, "w", encoding="utf-8", newline="") as flux:
        ecrivain = csv.writer(flux, delimiter=";", lineterminator="\n")
        ecrivain.writerow(("code", "municipale", "totale"))
        ecrivain.writerows(lignes)
    return len(lignes)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(f"{convertir(sys.argv[1], sys.argv[2])} communes écrites")
