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
#: Puis longueurs d'alerte essayées avant de renoncer aux données.
COUPES_ALERTES = (120, 90, 60)
RACCOURCI = "Textes raccourcis (…) pour tenir dans la limite."
TROP_LONGUE = "Réponse trop longue, données retirées : préciser la demande."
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


def _couper_alertes(notes: list[str], longueur: int | None, imposees: tuple[str, ...]) -> list[str]:
    """Une phrase imposée est rendue mot pour mot : tronquée, elle perdrait sa mise en garde."""
    return [n if n in imposees else _couper(n, longueur) for n in notes]


def reponse(
    donnees: Any,
    origine: dict[str, str],
    *,
    millesime: str | None = None,
    alertes: list[str] | None = None,
    personne_physique: bool = False,
    imposees: tuple[str, ...] = (),
) -> str:
    """JSON compact, jamais plus long que `TAILLE_MAX`.

    Si nécessaire, les chaînes des données sont raccourcies, puis les alertes, et une
    alerte le dit ; en dernier recours les données sont retirées, les alertes raccourcies
    mais conservées. Les alertes `imposees` ne sont jamais raccourcies.
    """
    instant = _PLUS_ANCIENNE.get() or maintenant()
    notes = list(alertes or [])
    enveloppe = {
        "donnees": donnees,
        "source": origine,
        "millesime": millesime,
        "interroge_le": instant.isoformat(timespec="seconds"),
        "alertes": notes,
        "personne_physique": personne_physique,
    }
    for longueur in COUPES:
        enveloppe["donnees"] = _couper(donnees, longueur)
        enveloppe["alertes"] = notes + [RACCOURCI] if enveloppe["donnees"] != donnees else notes
        texte = _serialiser(enveloppe)
        if len(texte) <= TAILLE_MAX:
            return texte

    # Des alertes raccourcies valent mieux que des données perdues.
    for longueur in COUPES_ALERTES:
        enveloppe["alertes"] = _couper_alertes(notes, longueur, imposees) + [RACCOURCI]
        texte = _serialiser(enveloppe)
        if len(texte) <= TAILLE_MAX:
            return texte

    enveloppe["donnees"] = None
    enveloppe["source"] = {**origine, "url": origine["url"].split("?")[0]}
    for longueur in COUPES:
        enveloppe["alertes"] = [TROP_LONGUE] + _couper_alertes(notes, longueur, imposees)
        texte = _serialiser(enveloppe)
        if len(texte) <= TAILLE_MAX:
            return texte

    # Plus rien ne tient : enveloppe minimale, de longueur fixe ou presque.
    enveloppe["source"] = {**enveloppe["source"], **_couper(enveloppe["source"], 100)}
    enveloppe["millesime"] = _couper(millesime, 25)
    enveloppe["alertes"] = ([TROP_LONGUE]
                            + (["Personne physique : cadrer avec dpo-ct."] if personne_physique else [])
                            + (["Pas de millésime."] if millesime is None else []))
    return _serialiser(enveloppe)


def _serialiser(enveloppe: dict) -> str:
    return json.dumps(enveloppe, ensure_ascii=False, separators=(",", ":"))
