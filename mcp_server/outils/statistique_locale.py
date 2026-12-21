"""Outil `statistique_locale` : catalogue Melodi puis interrogation ciblée d'un territoire."""

from __future__ import annotations

import json
import re
from typing import Any

from mcp_server import contrat, populations, transport
from mcp_server.sources import melodi
from mcp_server.sources.geo import normaliser

JEU = re.compile(r"^[A-Z0-9_]{3,80}$")
GEO = re.compile(r"^[A-Z][A-Z0-9_]{1,14}-[0-9A-Z_]{1,9}$")
DIMENSION = re.compile(r"^[A-Z][A-Z0-9_]{0,40}$")
MODALITE = re.compile(r"^[A-Za-z0-9_+.-]{1,30}$")
JEUX_MAX = 6
LIGNES_MAX = 12
MODALITES_MAX = 6


def _source(url: str) -> dict[str, str]:
    return contrat.source(melodi.PRODUCTEUR, "API Melodi", url)


def _ajuster(
    donnees: dict, cle: str, origine: dict, *, millesime=None, alertes: list[str],
    total: int | None = None, conseil: str = "Préciser la recherche.",
) -> str:
    """Retire des éléments de la liste `cle` tant que la réponse dépasse le plafond."""
    liste = donnees[cle]
    total = len(liste) if total is None else total
    while True:
        notes = list(alertes)
        if len(liste) < total:
            notes.insert(0, f"{len(liste)} éléments affichés sur {total}. {conseil}")
        texte = contrat.reponse(donnees, origine, millesime=millesime, alertes=notes)
        if len(texte) <= contrat.TAILLE_MAX or len(liste) <= 1:
            return texte
        liste.pop()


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
    return _ajuster({"jeux": jeux}, "jeux", _source(f"{melodi.BASE}/catalog/all"), alertes=alertes)


def _dimensions(jeu: str) -> str:
    dimensions = []
    for code, bloc in melodi.modalites(jeu).items():
        if code in ("FREQ", "OBS_STATUS"):
            continue
        valeurs = list(bloc["modalites"].items())
        entree = {"filtre": code, "libelle": bloc["libelle"],
                  "modalites": {c: l[:40] for c, l in valeurs[:MODALITES_MAX]}}
        if len(valeurs) > MODALITES_MAX:
            entree["total"] = len(valeurs)
        dimensions.append(entree)
    alertes = ["Structure du jeu : pas de millésime.",
               "Interroger avec code_geo, et au besoin filtres={dimension: code}."]
    return _ajuster({"jeu": jeu, "dimensions": dimensions}, "dimensions",
                    _source(f"{melodi.BASE}/range/{jeu}"), alertes=alertes)


def _geo(code_geo: str) -> str:
    code_geo = code_geo.strip().upper()
    if re.match(r"^(\d{5}|2[AB]\d{3})$", code_geo):
        code_geo = f"{'ARM' if code_geo in populations.CODES_ARRONDISSEMENTS else 'COM'}-{code_geo}"
    if not GEO.match(code_geo):
        raise ValueError("code_geo attendu : code INSEE de commune, ou COM-, ARM-, EPCI-, DEP-, REG- "
                         "suivi du code (exemple DEP-93).")
    return code_geo


def _interroger(jeu: str, code_geo: str, filtres: dict[str, str]) -> str:
    geo = _geo(code_geo)
    observations, incomplet = melodi.donnees(jeu, geo, filtres)
    url = melodi.url_donnees(jeu, geo, filtres)
    if not observations:
        return contrat.reponse({"jeu": jeu, "observations": []}, _source(url),
                               alertes=["Aucune donnée pour ce territoire et ces filtres.",
                                        "Pas de millésime."])

    observations.sort(key=lambda o: json.dumps(o.get("dimensions"), sort_keys=True))
    observations.sort(
        key=lambda o: (o["dimensions"].get("TIME_PERIOD", ""),
                       sum(v == "_T" for v in o["dimensions"].values())),
        reverse=True,
    )
    lignes, fixes, libelles = [], {}, {}
    cles = [c for c in observations[0]["dimensions"] if c != "FREQ"]
    for cle in cles:
        valeurs = {o["dimensions"].get(cle) for o in observations}
        if len(valeurs) == 1:
            fixes[cle] = valeurs.pop()

    modalites = melodi.modalites(jeu)

    def noter(cle: str, code: str) -> None:
        if cle in ("GEO", "TIME_PERIOD"):
            return
        libelle = modalites.get(cle, {}).get("modalites", {}).get(code)
        if libelle:
            libelles.setdefault(cle, {})[code] = libelle[:60]

    for cle, code in fixes.items():
        noter(cle, code)
    for o in observations[:LIGNES_MAX]:
        ligne = {c: o["dimensions"][c] for c in cles if c not in fixes and c in o["dimensions"]}
        for cle, code in ligne.items():
            noter(cle, code)
        valeur = melodi._valeur(o)
        ligne["valeur"] = None if valeur is None else round(valeur, 1)
        statut = (o.get("attributes") or {}).get("OBS_STATUS")
        if statut and statut != "A":
            ligne["statut"] = modalites.get("OBS_STATUS", {}).get("modalites", {}).get(statut, statut)
        lignes.append(ligne)

    unite = libelles.get("UNIT_MEASURE")
    if not unite:
        fiche = next((j for j in melodi.catalogue() if j["id"] == jeu), {})
        unite = f"unité statistique : {fiche.get('unite') or 'non précisée par la source'}"
    periodes = [o["dimensions"].get("TIME_PERIOD") for o in observations if o["dimensions"].get("TIME_PERIOD")]

    alertes = []
    variables = [c for c in cles if c not in fixes]
    if incomplet:
        alertes.append("La source a tronqué le résultat : ajouter des filtres.")
    geographie = observations[0]["dimensions"].get("GEO", "")
    if geographie[:4].isdigit():
        alertes.append(f"Périmètres géographiques au 1er janvier {geographie[:4]}.")
    donnees = {"jeu": jeu, "territoire": geo, "unite": unite, "commun": fixes,
               "libelles": libelles, "observations": lignes}
    return _ajuster(donnees, "observations", _source(url),
                    millesime=max(periodes) if periodes else None, alertes=alertes,
                    total=len(observations),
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
    for cle, valeur in filtres.items():
        if cle in ("GEO", "maxResult") or not DIMENSION.match(cle) or not MODALITE.match(str(valeur)):
            raise ValueError("Filtre invalide : {DIMENSION: code}, sans GEO (utiliser code_geo).")
    try:
        return _interroger(jeu, code_geo, filtres) if code_geo else _dimensions(jeu)
    except transport.ErreurSource as exc:
        # Melodi explique ses refus en une phrase : jeu, dimension ou territoire inconnu.
        if exc.statut == 400 and exc.corps:
            raise ValueError(f"Melodi : {exc.corps}") from None
        raise
