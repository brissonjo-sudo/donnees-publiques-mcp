"""Outil `commune` : identité (découpage administratif) et populations datées (Insee)."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from mcp_server import contrat, populations, transport
from mcp_server.sources import geo, melodi

CODE = re.compile(r"^([0-9]{5}|2[AB][0-9]{3})$")
DEPARTEMENT = re.compile(r"^([0-9]{2,3}|2[AB])$")
CANDIDATS_MAX = 10
POSTAUX_MAX = 5
#: Retirés en premier si la fiche dépasse le plafond : la région se déduit du département.
SECONDAIRES = ("codes_postaux", "codes_postaux_total", "region")

# Phrase imposée par la passation, à ne pas reformuler.
ALERTE_DGF = (
    "Population municipale Insee. La population DGF, utilisée pour les dotations, est "
    "publiée par la DGCL et diffère : ne pas les confondre."
)
ALERTE_TOTALE = (
    "Le code général des collectivités territoriales retient en principe la population "
    "totale (article R. 2151-2, exceptions) : vérifier par recherche-juridique."
)


MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre")


def _date_fr(jour: date) -> str:
    return f"{'1er' if jour.day == 1 else jour.day} {MOIS[jour.month - 1]} {jour.year}"


def _source(code: str, origines: list[str]) -> dict[str, str]:
    """Le service cite toutes les origines ; l'adresse suit la première population."""
    origine = origines[0]
    noms = [populations.MILLESIMES[o.removeprefix("fichier_")]["copie"]
            if o.startswith("fichier_") else "API Melodi" for o in origines]
    service = " ; ".join([*dict.fromkeys(noms), "API Découpage administratif"])
    if origine.startswith("fichier_"):
        url = populations.MILLESIMES[origine.removeprefix("fichier_")]["url_fichier"]
    else:
        jeu = melodi.JEU_HISTORIQUE if origine == "melodi_historique" else melodi.JEU_REFERENCE
        url = f"{melodi.BASE}/data/{jeu}?GEO={_geo_melodi(code)}"
    return contrat.source("Insee ; Etalab et DINUM (découpage)", service, url)


def _source_geo(url: str) -> dict[str, str]:
    return contrat.source("Etalab et DINUM, données Insee", "API Découpage administratif", url)


def _geo_melodi(code: str) -> str:
    return f"{'ARM' if code in populations.CODES_ARRONDISSEMENTS else 'COM'}-{code}"


def _entree(statut: str, millesime: str | None, municipale: int | None, totale: int | None,
            origine: str) -> dict[str, Any]:
    """`origine` : melodi_reference, melodi_historique, fichier_<millésime> ou api_decoupage.

    Seuls le dernier publié et le fichier se rattachent à un décret (sans comparaison au
    texte) : la série historique est recalculée par l'Insee.
    """
    connu = populations.MILLESIMES.get(millesime or "")
    officiel = origine == "melodi_reference" or origine.startswith("fichier_")
    return {
        "statut": statut,
        "millesime": millesime,
        "municipale": municipale,
        "totale": totale,
        "vigueur": connu["vigueur"].isoformat() if connu else None,
        "origine": origine,
        "authentification": populations.authentification(millesime) if officiel else None,
    }


def alerte_decret(millesime: str) -> str:
    return (f"Millésime {millesime} : décret d'authentification non vérifié par le serveur, "
            "à vérifier sur Légifrance.")


def calculer_populations(
    code: str, jour: date, population_geo: int | None
) -> tuple[list[dict], str | None, list[str]]:
    """(entrées, millésime en vigueur, alertes). Melodi fait foi sur le dernier publié."""
    publie = melodi.population_reference(_geo_melodi(code))
    if publie is None or publie["incomplet"]:
        entree = _entree("millésime inconnu", None, population_geo, None, "api_decoupage")
        motif = ("Extrait tronqué par Melodi : dernier millésime non établi" if publie else
                 "Territoire non couvert par Melodi (Mayotte, autres collectivités d'outre-mer "
                 "ou commune récente)")
        return [entree], None, [
            f"{motif} : population sans millésime, à ne pas citer comme officielle."
        ]

    millesime_publie = publie["millesime"]
    vigueur = populations.millesime_en_vigueur(jour)
    alertes: list[str] = []
    entrees: list[dict] = []
    # Un dernier publié antérieur à celui en vigueur trahit une source en retard.
    retard = bool(vigueur) and millesime_publie < vigueur
    inconnu = not retard and millesime_publie not in populations.MILLESIMES

    if millesime_publie == vigueur:
        entrees.append(_entree("en vigueur", millesime_publie, publie["municipale"],
                               publie["totale"], "melodi_reference"))
        if not populations.authentification(vigueur):
            alertes.append(alerte_decret(vigueur))
        return entrees, vigueur, alertes

    # Le dernier publié n'est pas celui en vigueur : retrouver ce dernier.
    if vigueur:
        statut = "à confirmer" if inconnu else "en vigueur"
        valeurs = populations.du_fichier(vigueur, code)
        if valeurs:
            # La série Insee est recalculée en géographie récente : un écart avec le
            # chiffre authentifié signale un changement de périmètre.
            try:
                recalculee = melodi.population_historique(_geo_melodi(code), vigueur)
            except transport.ErreurSource:
                recalculee = None  # le chiffre authentifié reste lisible sans la série
                alertes.append("Périmètre non vérifié : source indisponible.")
            if recalculee is not None and recalculee != valeurs[0]:
                statut = "périmètre modifié"
                inconnu = True
                alertes.append(f"Périmètre modifié depuis le millésime {vigueur} : le chiffre "
                               "authentifié ne couvre pas la commune actuelle.")
            entrees.append(_entree(statut, vigueur, *valeurs, f"fichier_{vigueur}"))
        else:
            municipale = melodi.population_historique(_geo_melodi(code), vigueur)
            if municipale is not None:
                # Série recalculée : jamais « en vigueur ». Si un fichier existe et que la
                # commune n'y est pas (créée depuis, ou territoire absent du fichier :
                # Saint-Barthélemy, Saint-Martin, Saint-Pierre-et-Miquelon), pas de millésime.
                statut = "à confirmer" if inconnu else "recalculée"
                if populations.MILLESIMES[vigueur]["fichier"]:
                    statut, inconnu = "recalculée", True
                entrees.append(_entree(statut, vigueur, municipale, None, "melodi_historique"))
                prefixe = "" if inconnu else f" Millésime en vigueur : {vigueur}."
                alertes.append("Population recalculée, non authentifiée, totale indisponible "
                               f"(Insee, géographie récente).{prefixe}")
            else:
                inconnu = True
                cause = "" if retard else " pour cette commune (créée ou modifiée depuis)"
                alertes.append(f"Millésime {vigueur} introuvable{cause}.")

    if retard:
        alertes.append(f"Source en retard : dernier millésime reçu {millesime_publie}. "
                       "Réessayer demain.")
        entrees.append(_entree("ancienne", millesime_publie, publie["municipale"],
                               publie["totale"], "melodi_reference"))
        trouve = entrees[0]["millesime"] == vigueur
        return entrees, vigueur if trouve and not inconnu else None, alertes

    connu = populations.MILLESIMES.get(millesime_publie)
    if connu:
        alertes.append(f"Le millésime {millesime_publie} n'entre en vigueur qu'au "
                       f"{_date_fr(connu['vigueur'])}.")
        entrees.append(_entree("publiée, à venir", millesime_publie,
                               publie["municipale"], publie["totale"], "melodi_reference"))
    else:
        alertes.append(f"Millésime {millesime_publie} publié : date d'entrée en vigueur inconnue "
                       "du serveur, à vérifier.")
        entrees.append(_entree("publiée", millesime_publie, publie["municipale"],
                               publie["totale"], "melodi_reference"))
    return entrees, None if inconnu else vigueur, alertes


def _liste(candidats: list[dict], message: str, url: str) -> str:
    courte = [
        {"code": c["code"], "nom": c["nom"], "departement": (c.get("departement") or {}).get("code")}
        for c in candidats[:CANDIDATS_MAX]
    ]
    alertes = [message, "Liste de communes : pas de millésime."]
    if len(candidats) > CANDIDATS_MAX:
        alertes.append(f"{len(candidats)} résultats, {CANDIDATS_MAX} affichés : préciser le département.")
    return contrat.reponse({"communes": courte}, _source_geo(url), alertes=alertes)


def commune(code: str | None = None, nom: str | None = None, departement: str | None = None) -> str:
    departement = (departement or "").strip().upper() or None
    if departement and not DEPARTEMENT.match(departement):
        raise ValueError("Département attendu sous forme de code, par exemple 93 ou 2A.")
    code = (code or "").strip().upper() or None
    nom = (nom or "").strip() or None

    if code is None:
        if not nom:
            raise ValueError("Indiquer le code INSEE (5 caractères) ou le nom de la commune.")
        if len(nom) > 80:
            raise ValueError("Nom de commune trop long.")
        candidats = geo.par_nom(nom, departement)
        exacts = geo.homonymes(nom, departement)
        url = geo.url_recherche(nom, departement)
        if len(exacts) > 1:
            return _liste(exacts, "Plusieurs communes portent ce nom : préciser le département ou "
                                  "le code. Aucune n'a été choisie.", url)
        if not exacts:
            message = ("Aucune commune de ce nom exact : noms proches, aucune n'a été choisie."
                       if candidats else "Aucune commune trouvée.")
            return _liste(candidats, message, url)
        code = exacts[0]["code"]
    elif not CODE.match(code):
        raise ValueError("Code INSEE attendu : 5 caractères (ce n'est pas un code postal).")

    fiche = geo.par_code(code)
    if fiche is None:
        return contrat.reponse(
            {"trouve": False}, _source_geo(geo.url_commune(code)),
            alertes=["Aucune commune pour ce code INSEE (un code postal n'est pas un code INSEE).",
                     "Pas de millésime."],
        )

    entrees, millesime, alertes = calculer_populations(
        code, contrat.maintenant().date(), fiche.get("population")
    )
    # Coupée, une réserve sur un chiffre pourrait le faire passer pour officiel.
    imposees = (*alertes, ALERTE_DGF, ALERTE_TOTALE)
    postaux = fiche.get("codesPostaux") or []
    provenance = entrees[0]["origine"]
    origine = (_source_geo(geo.url_commune(code)) if provenance == "api_decoupage"
               else _source(code, [e["origine"] for e in entrees]))
    if code in populations.CODES_ARRONDISSEMENTS:
        alertes.append("Arrondissement municipal, pas une commune.")
    donnees = {
        "code": fiche["code"],
        "nom": fiche["nom"],
        "siren": fiche.get("siren"),
        "epci": fiche.get("epci"),
        "departement": fiche.get("departement"),
        "region": fiche.get("region"),
        "codes_postaux": postaux[:POSTAUX_MAX],
        "populations": entrees,
    }
    if len(postaux) > POSTAUX_MAX:
        donnees["codes_postaux_total"] = len(postaux)
    if not fiche.get("epci"):
        alertes.append("Aucun EPCI renseigné pour cette commune.")
    alertes.append(ALERTE_DGF)
    alertes.append(ALERTE_TOTALE)
    return contrat.reponse(donnees, origine, millesime=millesime, alertes=alertes,
                           imposees=imposees, secondaires=SECONDAIRES)
