"""Outil `entreprise` : existence et état d'une unité légale ou d'un établissement."""

from __future__ import annotations

import re
from typing import Any

from mcp_server import contrat
from mcp_server.sources import entreprises as source

NUMERO = re.compile(r"^[0-9 .]+$")
ENTREPRENEUR_INDIVIDUEL = "1000"
RESULTATS_MAX = 5
SIREN_LA_POSTE = "356000000"

ALERTE_PERSONNE = (
    "Personne physique : traitement de données personnelles, cadrer avec dpo-ct avant "
    "réutilisation."
)
ALERTE_DIFFUSION = (
    "Diffusion partielle : informations masquées à la demande de l'intéressé, ne pas tenter de "
    "les reconstituer. Cadrer avec dpo-ct avant réutilisation."
)
IMPOSEES = (ALERTE_PERSONNE, ALERTE_DIFFUSION)
ALERTE_ABSENT = "Introuvable. Les entreprises non diffusibles ne sont pas accessibles."
ETATS = {"A": "actif", "C": "cessé"}
ETATS_ETABLISSEMENT = {"A": "ouvert", "F": "fermé"}


def luhn(chiffres: str) -> bool:
    total = 0
    for position, caractere in enumerate(reversed(chiffres)):
        n = int(caractere) * (2 if position % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def numero_valide(chiffres: str) -> bool:
    if len(chiffres) not in (9, 14):
        return False
    if chiffres.startswith(SIREN_LA_POSTE) and len(chiffres) == 14:
        # Les établissements de La Poste suivent une clé « somme multiple de 5 ».
        return luhn(chiffres) or sum(map(int, chiffres)) % 5 == 0
    return luhn(chiffres)


def _diffuse(valeur: Any) -> Any:
    """Remplace les marqueurs de masquage de Sirene par null."""
    if isinstance(valeur, str) and ("[ND]" in valeur or "NON-DIFFUSIBLE" in valeur.upper()):
        return None
    return valeur


def _partielle(*blocs: dict) -> bool:
    return any("P" in (b.get("statut_diffusion"), b.get("statut_diffusion_etablissement")) for b in blocs)


def _physique(nature: str | None, partielle: bool) -> bool:
    """Catégorie 1000 ; si la catégorie est masquée, la prudence impose le cadrage."""
    return nature == ENTREPRENEUR_INDIVIDUEL or (partielle and not _diffuse(nature))


def _etablissement(bloc: dict) -> dict[str, Any]:
    return {
        "siret": bloc.get("siret"),
        "etat": ETATS_ETABLISSEMENT.get(bloc.get("etat_administratif")),
        "date_fermeture": bloc.get("date_fermeture"),
        "siege": bool(bloc.get("est_siege")),
        "adresse": _diffuse(bloc.get("adresse")),
    }


def _source(url: str) -> dict[str, str]:
    return contrat.source("Insee (Sirene), via la DINUM", "API Recherche d'entreprises", url)


def _alertes_etablissement(unite: dict, etablissement: dict) -> list[str]:
    if etablissement.get("etat_administratif") != "F":
        return []
    alertes = []
    if unite.get("etat_administratif") == "A":
        alertes.append("Établissement demandé fermé, unité légale toujours active.")
    if not etablissement.get("date_fermeture"):
        alertes.append("Date de fermeture de l'établissement non renseignée par la source.")
    return alertes


def _fiche(unite: dict, numero: str, url: str) -> str:
    siege = unite.get("siege") or {}
    nature = unite.get("nature_juridique")
    tranche = unite.get("tranche_effectif_salarie")
    alertes: list[str] = []
    donnees: dict[str, Any] = {
        "siren": unite.get("siren"),
        "denomination": _diffuse(unite.get("nom_complet")),
        "etat": ETATS.get(unite.get("etat_administratif")),
        "date_cessation": unite.get("date_fermeture"),
        "categorie_juridique": {"code": nature, "libelle": source.libelle_nature_juridique(nature)},
        "effectif": {"code": tranche, "libelle": source.libelle_effectif(tranche),
                     "annee": unite.get("annee_tranche_effectif_salarie")},
        "siege": _etablissement(siege),
    }
    blocs = [unite, siege]
    if len(numero) == 14:
        trouves = [e for e in unite.get("matching_etablissements") or [] if e.get("siret") == numero]
        if not trouves and siege.get("siret") == numero:
            trouves = [siege]
        if trouves:
            blocs.append(trouves[0])
            donnees["etablissement_demande"] = _etablissement(trouves[0])
            alertes += _alertes_etablissement(unite, trouves[0])
        else:
            donnees["etablissement_demande"] = None
            alertes.append("SIRET absent de la réponse : établissement non vérifié.")

    if unite.get("etat_administratif") == "C":
        if not unite.get("date_fermeture"):
            alertes.append("Unité cessée, date de cessation non renseignée par la source.")
            if siege.get("date_fermeture"):
                alertes.append(f"Indice seulement : siège fermé le {siege['date_fermeture']}.")
        if siege.get("etat_administratif") == "A":
            alertes.append("Unité cessée mais siège encore marqué ouvert dans la source.")
    fermetures = [b.get("date_fermeture") for b in blocs]
    if any(jour and jour > contrat.maintenant().date().isoformat() for jour in fermetures):
        alertes.append("Date de cessation ou de fermeture à venir selon la source.")
    partielle = _partielle(*blocs)
    donnees["diffusion_partielle"] = partielle
    personne = _physique(nature, partielle)
    if personne:
        alertes.insert(0, ALERTE_PERSONNE)
    if partielle:
        alertes.append(ALERTE_DIFFUSION)
    maj = (unite.get("date_mise_a_jour_insee") or "")[:10]
    alertes.append(f"Pas de millésime : données Sirene, fiche mise à jour par l'Insee le {maj or 'date inconnue'}.")
    return contrat.reponse(donnees, _source(url), alertes=alertes, personne_physique=personne,
                           imposees=IMPOSEES)


def _par_nom(nom: str) -> str:
    brut = source.rechercher(nom, RESULTATS_MAX)
    url = source.url_recherche(nom, RESULTATS_MAX)
    resultats, personne, partielle = [], False, False
    for unite in brut.get("results", [])[:RESULTATS_MAX]:
        siege = unite.get("siege") or {}
        masquee = _partielle(unite, siege)
        nature = unite.get("nature_juridique")
        physique = _physique(nature, masquee)
        personne = personne or physique
        partielle = partielle or masquee
        resultats.append({
            "siren": unite.get("siren"),
            "denomination": (_diffuse(unite.get("nom_complet")) or "")[:80] or None,
            "etat": ETATS.get(unite.get("etat_administratif")),
            "categorie": unite.get("nature_juridique"),
            "commune": _diffuse(siege.get("libelle_commune")),
            "personne_physique": physique,
            "diffusion_partielle": masquee,
        })
    alertes = ([ALERTE_PERSONNE] if personne else []) + ([ALERTE_DIFFUSION] if partielle else [])
    alertes.append("Recherche par nom : vérifier par SIREN avant de conclure." if resultats
                   else ALERTE_ABSENT)
    alertes.append("Pas de millésime.")
    return contrat.ajuster(resultats, lambda garde: {"resultats": garde}, _source(url),
                           alertes=alertes, total=brut.get("total_results"),
                           conseil="Préciser le nom.", personne_physique=personne, imposees=IMPOSEES)


def entreprise(recherche: str) -> str:
    recherche = (recherche or "").strip()
    if not NUMERO.match(recherche):
        if not 3 <= len(recherche) <= 100:
            raise ValueError("Indiquer un SIREN, un SIRET ou une dénomination de 3 à 100 caractères.")
        return _par_nom(recherche)

    numero = re.sub(r"[ .]", "", recherche)
    if not numero_valide(numero):
        raise ValueError("Numéro invalide : SIREN de 9 chiffres ou SIRET de 14 chiffres, clé de "
                         "contrôle comprise. Aucun appel n'a été fait.")
    brut = source.rechercher(numero)
    url = source.url_recherche(numero)
    resultats = brut.get("results") or []
    if not resultats or resultats[0].get("siren") != numero[:9]:
        return contrat.reponse({"trouve": False}, _source(url),
                               alertes=[ALERTE_ABSENT, "Pas de millésime."])
    return _fiche(resultats[0], numero, url)
