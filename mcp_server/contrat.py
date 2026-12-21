"""Contrat de sortie commun : la seule façon de construire une réponse d'outil."""

from __future__ import annotations

import json
from contextvars import ContextVar
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

#: Taille maximale d'une réponse, en caractères de JSON compact.
TAILLE_MAX = 1500
#: Longueurs de chaîne essayées, dans l'ordre, pour tenir sous le plafond.
COUPES = (None, 90, 60, 40, 25)
FUSEAU = ZoneInfo("Europe/Paris")
LICENCE_OUVERTE = "Licence Ouverte 2.0"

#: Date de la plus ancienne donnée amont utilisée par l'appel en cours (cache compris).
_PLUS_ANCIENNE: ContextVar[datetime | None] = ContextVar("plus_ancienne", default=None)


def maintenant() -> datetime:
    return datetime.now(FUSEAU)


def noter_interrogation(instant: datetime) -> None:
    precedent = _PLUS_ANCIENNE.get()
    if precedent is None or instant < precedent:
        _PLUS_ANCIENNE.set(instant)


def oublier_interrogations() -> None:
    _PLUS_ANCIENNE.set(None)


def source(producteur: str, service: str, url: str) -> dict[str, str]:
    return {"producteur": producteur, "service": service, "url": url, "licence": LICENCE_OUVERTE}


def _couper(valeur: Any, longueur: int | None) -> Any:
    if longueur is None:
        return valeur
    if isinstance(valeur, str):
        return valeur if len(valeur) <= longueur else valeur[: longueur - 1] + "…"
    if isinstance(valeur, dict):
        return {cle: _couper(v, longueur) for cle, v in valeur.items()}
    if isinstance(valeur, list):
        return [_couper(v, longueur) for v in valeur]
    return valeur


def reponse(
    donnees: Any,
    origine: dict[str, str],
    *,
    millesime: str | None = None,
    alertes: list[str] | None = None,
    personne_physique: bool = False,
) -> str:
    """JSON compact, jamais plus long que `TAILLE_MAX`.

    Si nécessaire, les chaînes des données sont raccourcies ; en dernier recours les
    données sont retirées et l'appelant est invité à préciser sa demande.
    """
    instant = _PLUS_ANCIENNE.get() or maintenant()
    enveloppe = {
        "donnees": donnees,
        "source": origine,
        "millesime": millesime,
        "interroge_le": instant.isoformat(timespec="seconds"),
        "alertes": list(alertes or []),
        "personne_physique": personne_physique,
    }
    for longueur in COUPES:
        enveloppe["donnees"] = _couper(donnees, longueur)
        texte = json.dumps(enveloppe, ensure_ascii=False, separators=(",", ":"))
        if len(texte) <= TAILLE_MAX:
            return texte
    enveloppe["donnees"] = None
    enveloppe["source"] = {**origine, "url": origine["url"].split("?")[0]}
    enveloppe["alertes"] = (["Réponse trop longue, données retirées : préciser la demande."]
                            + enveloppe["alertes"])[:3]
    return json.dumps(enveloppe, ensure_ascii=False, separators=(",", ":"))
