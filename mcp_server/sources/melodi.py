"""API Melodi de l'Insee : catalogue, modalités et observations, sans clé.

Particularités relevées au lot L0 :

* une erreur de requête est un HTTP 400 en texte brut, rédigé en français ;
* `/range/<jeu>` pèse jusqu'à 13 Mo (tous les codes géographiques) : seul l'extrait
  compact est conservé en cache ;
* les titres et descriptions se contredisent sur les périodes : ne lire que `temporal`
  et `TIME_PERIOD`.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from mcp_server import transport

BASE = "https://api.insee.fr/melodi"
JEU_REFERENCE = "DS_POPULATIONS_REFERENCE"
JEU_HISTORIQUE = "DS_POPULATIONS_HISTORIQUES"
PRODUCTEUR = "Insee"
MAX_OBSERVATIONS_AMONT = 1000


def url_donnees(jeu: str, geo: str, filtres: dict[str, str] | None = None) -> str:
    params = {"GEO": geo, **(filtres or {}), "maxResult": MAX_OBSERVATIONS_AMONT}
    return f"{BASE}/data/{jeu}?{urlencode(params)}"


def donnees(jeu: str, geo: str, filtres: dict[str, str] | None = None) -> tuple[list[dict], bool]:
    """(observations, liste incomplète ?). La liste vient du cache : ne pas la modifier."""
    return transport.get_json(url_donnees(jeu, geo, filtres), ttl=transport.JOUR, extraire=_compacter)


def _compacter(brut: Any) -> tuple[list[dict], bool]:
    """Ne garde que ce qui sert : dimensions, valeur et statut."""
    observations = []
    for o in brut.get("observations", []):
        compacte = {"dimensions": o["dimensions"], "valeur": _valeur(o)}
        statut = (o.get("attributes") or {}).get("OBS_STATUS")
        if statut and statut != "A":
            compacte["statut"] = statut
        observations.append(compacte)
    # Melodi n'annonce pas toujours la page suivante : un résultat plein est tenu pour tronqué.
    pagination = brut.get("paging") or {}
    incomplet = (len(observations) >= MAX_OBSERVATIONS_AMONT or "next" in pagination
                 or pagination.get("isLast") is False)
    return observations, incomplet


def _valeur(observation: dict) -> float | None:
    for mesure in (observation.get("measures") or {}).values():
        if "value" in mesure:
            return mesure["value"]
    return None


def _populations(jeu: str, geo: str) -> tuple[list[dict], bool]:
    try:
        return donnees(jeu, geo)
    except transport.ErreurSource as exc:
        if exc.statut == 400 and "Aucun territoire" in exc.corps:
            return [], False
        raise


def population_reference(geo: str) -> dict[str, Any] | None:
    """Dernier millésime publié : {millesime, municipale, totale, incomplet}, ou None si non
    couvert. Un extrait incomplet n'établit pas quel millésime est le dernier."""
    observations, incomplet = _populations(JEU_REFERENCE, geo)
    if not observations:
        return None
    millesime = max(o["dimensions"]["TIME_PERIOD"] for o in observations)
    valeurs = {
        o["dimensions"]["POPREF_MEASURE"]: o["valeur"]
        for o in observations
        if o["dimensions"]["TIME_PERIOD"] == millesime
    }
    return {
        "millesime": millesime,
        "municipale": _entier(valeurs.get("PMUN")),
        "totale": _entier(valeurs.get("PTOT")),
        "incomplet": incomplet,
    }


def population_historique(geo: str, millesime: str) -> int | None:
    """Population municipale d'un millésime passé, dans la géographie la plus récente."""
    observations, _ = _populations(JEU_HISTORIQUE, geo)  # valeur exacte : la troncature
    for o in observations:  # ne peut que la faire manquer, pas la fausser
        if o["dimensions"]["TIME_PERIOD"] == millesime and o["dimensions"].get("POPREF_MEASURE") == "PMUN":
            return _entier(o["valeur"])
    return None


def _entier(valeur: float | None) -> int | None:
    return None if valeur is None else round(valeur)


def _francais(champ: Any) -> str:
    """Libellé français d'un champ `[{lang, content}]`."""
    for element in champ or []:
        if element.get("lang") == "fr":
            return " ".join((element.get("content") or "").split())
    return ""


def _extraire_catalogue(brut: Any) -> list[dict[str, str]]:
    jeux = brut if isinstance(brut, list) else brut.get("datasets", [])
    extrait = []
    for jeu in jeux:
        periode = jeu.get("temporal") or {}
        unites = [_francais(u.get("label")) for u in jeu.get("statisticalUnit") or []]
        extrait.append(
            {
                "id": jeu.get("identifier", ""),
                "titre": _francais(jeu.get("title")),
                "sous_titre": _francais(jeu.get("subtitle")),
                "debut": (periode.get("startPeriod") or "")[:4],
                "fin": (periode.get("endPeriod") or "")[:4],
                "unite": ", ".join(u for u in unites if u),
                "maj": (jeu.get("modified") or "")[:10],
            }
        )
    return extrait


def catalogue() -> list[dict[str, str]]:
    return transport.get_json(f"{BASE}/catalog/all", ttl=transport.JOUR,
                              extraire=_extraire_catalogue, gros=True)


def _extraire_modalites(brut: Any) -> dict[str, dict[str, Any]]:
    dimensions = {}
    for bloc in brut.get("range", []):
        code = bloc["concept"]["code"]
        if code == "GEO":
            continue
        dimensions[code] = {
            "libelle": (bloc["concept"].get("label") or {}).get("fr", code).strip(),
            "modalites": {
                v["code"]: (v.get("label") or {}).get("fr", v["code"]) for v in bloc.get("values", [])
            },
        }
    return dimensions


def modalites(jeu: str) -> dict[str, dict[str, Any]]:
    """{dimension: {libelle, modalites: {code: libellé}}}, hors géographie."""
    return transport.get_json(f"{BASE}/range/{jeu}", ttl=transport.JOUR,
                              extraire=_extraire_modalites, gros=True)
