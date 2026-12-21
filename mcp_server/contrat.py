"""Contrat de sortie commun : la seule façon de construire une réponse d'outil."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

#: Taille maximale d'une réponse, en caractères de JSON compact.
TAILLE_MAX = 1500
FUSEAU = ZoneInfo("Europe/Paris")
LICENCE_OUVERTE = "Licence Ouverte 2.0"


def maintenant() -> datetime:
    return datetime.now(FUSEAU)


def source(producteur: str, service: str, url: str) -> dict[str, str]:
    return {"producteur": producteur, "service": service, "url": url, "licence": LICENCE_OUVERTE}


def reponse(
    donnees: Any,
    origine: dict[str, str],
    *,
    millesime: str | None = None,
    alertes: list[str] | None = None,
    personne_physique: bool = False,
) -> str:
    """JSON compact : le texte renvoyé est ce que le modèle lit, sans indentation."""
    return json.dumps(
        {
            "donnees": donnees,
            "source": origine,
            "millesime": millesime,
            "interroge_le": maintenant().isoformat(timespec="seconds"),
            "alertes": alertes or [],
            "personne_physique": personne_physique,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
