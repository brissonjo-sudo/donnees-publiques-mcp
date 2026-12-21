"""Outil `statistique_locale` : catalogue Melodi puis interrogation ciblée d'un territoire."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

from mcp_server import contrat, populations, transport
from mcp_server.outils import commune
from mcp_server.sources import melodi
from mcp_server.sources.geo import normaliser

JEU = re.compile(r"^[A-Z0-9_]{3,80}$")
GEO = re.compile(r"^[A-Z][A-Z0-9_]{1,14}-[0-9A-Z_]{1,9}$")
DIMENSION = re.compile(r"^[A-Z][A-Z0-9_]{0,40}$")
MODALITE = re.compile(r"^[A-Za-z0-9_+.-]{1,30}$")
JEUX_MAX = 6
LIGNES_MAX = 12
MODALITES_MAX = 6
FILTRES_MAX = 6


def _source(url: str) -> dict[str, str]:
    return contrat.source(melodi.PRODUCTEUR, "API Melodi", url)


def _ajuster(
    cle: str, elements: list, construire: Callable[[list], dict], origine: dict, *,
    millesime=None, alertes: list[str], total: int | None = None,
    conseil: str = "Préciser la recherche.", total_partiel: bool = False,
) -> str:
    """Retire des éléments tant que la réponse dépasse le plafond.

    `construire` rebâtit les données pour les seuls éléments gardés, libellés compris.
    """
    total = len(elements) if total is None else total
    garde = len(elements)
    while True:
        notes = list(alertes)
        if garde < total:
            sur = f"au moins {total}" if total_partiel else str(total)
            notes.insert(0, f"{garde} éléments affichés sur {sur}. {conseil}")
        donnees = construire(elements[:garde])
        essai = contrat.reponse(donnees, origine, millesime=millesime, alertes=notes)
        complet = json.loads(essai)["donnees"] == donnees
        if complet or garde <= 1:
            return essai
        garde -= 1


def _catalogue(recherche: str) -> str:
    mots = normaliser(recherche).split()
    if not mots:
        raise ValueError("Indiquer des mots-clés (recherche) ou un identifiant de jeu (jeu).")
    trouves = [
        j for j in melodi.catalogue()
        if all(m in normaliser(f"{j['id']} {j['titre']} {j['sous_titre']}") for m in mots)
    ]
    jeux = [
        {"jeu": j["id"], "titre": j["titre"][:110], "periode": f"{j['debut']}-{j['fin']}"}
        for j in trouves[:JEUX_MAX]
    ]
    alertes = ["Catalogue : pas de millésime."]
    if not jeux:
        alertes.append("Aucun jeu trouvé : essayer un autre mot-clé.")
    elif len(trouves) > len(jeux):
        alertes.append(f"{len(trouves)} jeux correspondent, {JEUX_MAX} au plus affichés.")
    return _ajuster("jeux", jeux, lambda garde: {"jeux": garde},
                    _source(f"{melodi.BASE}/catalog/all"), alertes=alertes)


def _dimensions(jeu: str, recherche: str) -> str:
    """Structure du jeu. `recherche` restreint aux modalités dont le libellé correspond."""
    mots = normaliser(recherche).split()
    dimensions = []
    for code, bloc in melodi.modalites(jeu).items():
        if code in ("FREQ", "OBS_STATUS"):
            continue
        valeurs = [(c, l) for c, l in bloc["modalites"].items()
                   if all(m in normaliser(l) for m in mots)]
        if not valeurs:
            continue
        maximum = MODALITES_MAX * (2 if mots else 1)
        entree = {"filtre": code, "libelle": bloc["libelle"],
                  "modalites": {c: l[:40] for c, l in valeurs[:maximum]}}
        if len(valeurs) > maximum:
            entree["total"] = len(valeurs)
        dimensions.append(entree)
    alertes = ["Structure du jeu : pas de millésime.",
               "Interroger avec code_geo et filtres={dimension: code}. Autres modalités : "
               "jeu + recherche=mot du libellé."]
    return _ajuster("dimensions", dimensions, lambda garde: {"jeu": jeu, "dimensions": garde},
                    _source(f"{melodi.BASE}/range/{jeu}"), alertes=alertes)


def _geo(code_geo: str) -> str:
    code_geo = code_geo.strip().upper()
    if re.match(r"^([0-9]{5}|2[AB][0-9]{3})$", code_geo):
        code_geo = f"{'ARM' if code_geo in populations.CODES_ARRONDISSEMENTS else 'COM'}-{code_geo}"
    if not GEO.match(code_geo):
        raise ValueError("code_geo attendu : code INSEE de commune, ou COM-, ARM-, EPCI-, DEP-, REG- "
                         "suivi du code (exemple DEP-93).")
    return code_geo


def _alertes_population(jeu: str, geo: str, millesime: str | None) -> list[str]:
    """Une population ne se lit pas sans son entrée en vigueur."""
    if jeu == "DS_ESTIMATION_POPULATION":
        return ["Estimations : ce ne sont pas les populations de référence officielles."]
    if not jeu.startswith("DS_POPULATIONS_"):
        return []
    alertes = []
    connu = populations.MILLESIMES.get(millesime or "")
    jour = contrat.maintenant().date()
    if millesime is None:
        pass  # extrait tronqué ou sans période : ne rien dire d'un millésime non établi
    elif jeu != melodi.JEU_REFERENCE:
        alertes.append("Série recalculée en géographie récente : chiffres non authentifiés.")
    elif connu and connu["vigueur"] <= jour and not connu["authentification"]:
        alertes.append(commune.alerte_decret(millesime))
    if jeu == melodi.JEU_REFERENCE and connu and connu["vigueur"] > jour:
        alertes.append(f"Le millésime {millesime} n'entre en vigueur qu'au "
                       f"{commune._date_fr(connu['vigueur'])}.")
    elif millesime is not None and millesime != populations.millesime_en_vigueur(jour):
        alertes.append(f"Millésime {millesime} : ce n'est pas forcément celui en vigueur.")
    if geo.startswith(("COM-", "ARM-")):
        alertes.append("Pour la population en vigueur d'une commune, utiliser l'outil commune.")
    alertes.append(commune.ALERTE_DGF)
    return alertes


def _interroger(jeu: str, code_geo: str, filtres: dict[str, str]) -> str:
    geo = _geo(code_geo)
    observations, incomplet = melodi.donnees(jeu, geo, filtres)
    url = melodi.url_donnees(jeu, geo, filtres)
    if not observations:
        return contrat.reponse({"jeu": jeu, "observations": []}, _source(url),
                               alertes=["Aucune donnée pour ce territoire et ces filtres.",
                                        "Pas de millésime."])

    # Copie triée (la liste vient du cache) : période récente puis totaux d'abord.
    observations = sorted(observations, key=lambda o: json.dumps(o["dimensions"], sort_keys=True))
    observations.sort(
        key=lambda o: (o["dimensions"].get("TIME_PERIOD", ""),
                       sum(v == "_T" for v in o["dimensions"].values())),
        reverse=True,
    )
    cles = [c for c in observations[0]["dimensions"] if c != "FREQ"]
    fixes = {}
    for cle in cles:
        valeurs = {o["dimensions"].get(cle) for o in observations}
        if len(valeurs) == 1:
            fixes[cle] = valeurs.pop()
    modalites = melodi.modalites(jeu)
    fiche = next((j for j in melodi.catalogue() if j["id"] == jeu), {})

    lignes = []
    for o in observations[:LIGNES_MAX]:
        ligne = {c: o["dimensions"][c] for c in cles if c not in fixes and c in o["dimensions"]}
        ligne["valeur"] = None if o["valeur"] is None else round(o["valeur"], 1)
        if "statut" in o:
            statuts = modalites.get("OBS_STATUS", {}).get("modalites", {})
            ligne["statut"] = statuts.get(o["statut"], o["statut"])
        lignes.append(ligne)

    def construire(garde: list[dict]) -> dict:
        libelles: dict[str, dict[str, str]] = {}
        for ligne in [fixes, *garde]:
            for cle, code in ligne.items():
                if cle in ("GEO", "TIME_PERIOD", "valeur", "statut"):
                    continue
                libelle = modalites.get(cle, {}).get("modalites", {}).get(code)
                if libelle:
                    libelles.setdefault(cle, {})[code] = libelle[:60]
        unite = ", ".join(libelles.get("UNIT_MEASURE", {}).values()) or (
            f"unité statistique : {fiche.get('unite') or 'non précisée par la source'}")
        preuve = {}
        if jeu.startswith("DS_POPULATIONS_"):
            officiel = jeu == melodi.JEU_REFERENCE and not incomplet
            preuve["authentification"] = (populations.authentification(millesime)
                                          if officiel else None)
        return {"jeu": jeu, "territoire": geo, "unite": unite, **preuve, "commun": fixes,
                "libelles": libelles, "observations": garde}

    periodes = [o["dimensions"]["TIME_PERIOD"] for o in observations if "TIME_PERIOD" in o["dimensions"]]
    # La période la plus récente d'un extrait tronqué n'est pas forcément celle du jeu.
    millesime = max(periodes) if periodes and not incomplet else None
    variables = [c for c in cles if c not in fixes]
    alertes = _alertes_population(jeu, geo, millesime)
    if incomplet:
        alertes.append(f"Résultat tronqué par la source à {len(observations)} observations : "
                       "total et millésime inconnus, ajouter des filtres.")
    elif millesime is None:
        alertes.append("La source ne donne pas de millésime.")
    geographie = observations[0]["dimensions"].get("GEO", "")
    if geographie[:4].isdigit():
        alertes.append(f"Périmètres géographiques au 1er janvier {geographie[:4]}.")
    return _ajuster("observations", lignes, construire, _source(url), millesime=millesime,
                    alertes=alertes, total=len(observations), total_partiel=incomplet,
                    conseil=f"Période récente et totaux d'abord. Filtrer sur : {', '.join(variables)}.")


def statistique_locale(
    recherche: str | None = None,
    jeu: str | None = None,
    code_geo: str | None = None,
    filtres: dict[str, str] | None = None,
) -> str:
    jeu = (jeu or "").strip().upper()
    if not jeu:
        return _catalogue((recherche or "")[:100])
    if not JEU.match(jeu):
        raise ValueError("Identifiant de jeu invalide (exemple : DS_RP_POPULATION_PRINC).")
    filtres = filtres or {}
    if len(filtres) > FILTRES_MAX:
        raise ValueError(f"{FILTRES_MAX} filtres au plus.")
    for cle, valeur in filtres.items():
        if cle in ("GEO", "maxResult") or not DIMENSION.match(cle) or not MODALITE.match(str(valeur)):
            raise ValueError("Filtre invalide : {DIMENSION: code}, sans GEO (utiliser code_geo).")
    try:
        if code_geo:
            return _interroger(jeu, code_geo, filtres)
        return _dimensions(jeu, (recherche or "")[:100])
    except transport.ErreurSource as exc:
        # Melodi explique ses refus en une phrase : jeu, dimension ou territoire inconnu.
        if exc.statut == 400 and exc.corps:
            raise ValueError(f"Melodi : {exc.corps}") from None
        raise
