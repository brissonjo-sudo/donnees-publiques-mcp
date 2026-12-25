"""Contrat de sortie commun : la seule façon de construire une réponse d'outil."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextvars import ContextVar
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

#: Taille maximale d'une réponse, en caractères de JSON compact.
TAILLE_MAX = 1500
#: Longueurs essayées dans l'ordre pour tenir sous le plafond : (données, alertes).
COUPES = ((None, None), (90, None), (60, None), (60, 120), (60, 90), (40, 90), (40, 60), (25, 60),
          (25, 40))
#: Longueurs d'alerte essayées une fois les données retirées.
COUPES_ALERTES = (None, 90, 60, 40, 25)
RACCOURCI = "Textes raccourcis (…) pour tenir dans la limite."
RETIRES = "Champs retirés (limite)"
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
    secondaires: tuple[str, ...] = (),
) -> str:
    """JSON compact, jamais plus long que `TAILLE_MAX`.

    `secondaires` : champs des données retirés d'abord, en le disant, pour garder entiers
    les chiffres et leurs réserves.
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
    retires = [cle for cle in secondaires if cle in donnees]
    if retires and len(_serialiser(enveloppe)) > TAILLE_MAX:
        donnees = {cle: v for cle, v in donnees.items() if cle not in retires}
        notes.append(f"{RETIRES} : {', '.join(retires)}.")

    for pour_donnees, pour_alertes in COUPES:
        enveloppe["donnees"] = _couper(donnees, pour_donnees)
        enveloppe["alertes"] = _couper_alertes(notes, pour_alertes, imposees)
        if enveloppe["donnees"] != donnees or enveloppe["alertes"] != notes:
            enveloppe["alertes"].append(RACCOURCI)
        texte = _serialiser(enveloppe)
        if len(texte) <= TAILLE_MAX:
            return texte

    enveloppe["donnees"] = None
    enveloppe["source"] = {**origine, "url": origine["url"].split("?")[0]}
    for longueur in COUPES_ALERTES:
        enveloppe["alertes"] = [TROP_LONGUE] + _couper_alertes(notes, longueur, imposees)
        texte = _serialiser(enveloppe)
        if len(texte) <= TAILLE_MAX:
            return texte

    # Plus rien ne tient : enveloppe minimale, de longueur fixe ou presque.
    enveloppe["source"] = {**enveloppe["source"], **_couper(enveloppe["source"], 100)}
    enveloppe["millesime"] = _couper(millesime, 25)
    enveloppe["alertes"] = ([TROP_LONGUE] + [n for n in dict.fromkeys(notes) if n in imposees]
                            + (["Pas de millésime."] if millesime is None else []))
    return _serialiser(enveloppe)


def ajuster(
    elements: list, construire: Callable[[list], dict], origine: dict, *,
    alertes: list[str], total: int | None = None, conseil: str = "Préciser la recherche.",
    total_partiel: bool = False, **options: Any,
) -> str:
    """Retire des éléments tant que la réponse dépasse le plafond.

    `construire` rebâtit les données pour les seuls éléments gardés, libellés compris.
    `options` est transmis à `reponse`.
    """
    total = len(elements) if total is None else total
    garde = len(elements)
    while True:
        notes = list(alertes)
        if garde < total:
            sur = f"au moins {total}" if total_partiel else str(total)
            notes.insert(0, f"{garde} éléments affichés sur {sur}. {conseil}")
        donnees = construire(elements[:garde])
        essai = reponse(donnees, origine, alertes=notes, **options)
        if garde <= 1 or json.loads(essai)["donnees"] == donnees:
            return essai
        garde -= 1


def _serialiser(enveloppe: dict) -> str:
    return json.dumps(enveloppe, ensure_ascii=False, separators=(",", ":"))
