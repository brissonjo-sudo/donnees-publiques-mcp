"""Transport HTTP JSON en bibliothèque standard.

Adapté de `skill/scripts/droit_francais/transport.py` du dépôt `droit-francais-skill`
(reprise bornée, respect de `Retry-After`, message public stable, détail au journal).

Les journaux ne portent jamais l'URL : un paramètre peut contenir le SIRET d'une
personne physique.
"""

from __future__ import annotations

import email.utils
import gzip
import http.client
import io
import json
import logging
import math
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from mcp_server import VERSION, contrat
from mcp_server.cache import Cache
from mcp_server.journal import pseudonyme
from mcp_server.limiteur import Limiteur

DELAI_S = 15
#: Tentatives au plus, première comprise : deux reprises, jamais davantage.
TENTATIVES_MAX = 3
BUDGET_REPRISE_S = 8.0
RECUL_S = 0.5
STATUTS_REJOUES = frozenset({429, 500, 502, 503, 504})
#: Plafonds d'une réponse amont, décompressée. Décodée, elle pèse environ 9 fois plus.
#: Appels ordinaires : le plus gros mesuré pèse 500 Ko. Gros fichiers, par hôte : liste
#: des communes 3 Mo, listes de modalités Melodi jusqu'à 13 Mo.
TAILLE_AMONT_MAX = 2 * 1024 * 1024
TAILLE_GROS_MAX = {"geo.api.gouv.fr": 8 * 1024 * 1024, "api.insee.fr": 20 * 1024 * 1024}
#: Un refus 400 ne sert qu'à citer sa première phrase.
TAILLE_REFUS_MAX = 64 * 1024

LOGGER = logging.getLogger("donnees_publiques.transport")

#: Liste fermée des hôtes appelés, avec leur plafond en requêtes par seconde. Limites
#: relevées au lot L0 : Melodi 20, Recherche d'entreprises 7 (30 par ASN), découpage
#: administratif non documentée. Chaque plafond garde une marge.
HOTES: dict[str, int] = {
    "geo.api.gouv.fr": 10,
    "api.insee.fr": 10,
    "recherche-entreprises.api.gouv.fr": 5,
}

CACHE = Cache()
LIMITEUR = Limiteur(HOTES)
#: Les gros fichiers (modalités, catalogue, liste des communes) sont traités un par un et
#: par hôte : en parallèle, un appelant anonyme épuiserait la mémoire du service, et une
#: file unique ferait attendre la recherche de commune derrière les fichiers Melodi.
VERROUS_GROS = {hote: threading.Lock() for hote in HOTES}
ATTENTE_GROS_S = 30.0
#: Plafond global des appels amont en cours, pour borner la mémoire du service.
APPELS_EN_COURS_MAX = 8
EN_COURS = threading.BoundedSemaphore(APPELS_EN_COURS_MAX)
ATTENTE_APPEL_S = 10.0
OCCUPE = "Service occupé, réessayer dans quelques secondes."


def _verifier_hote(url: str) -> str:
    morceaux = urllib.parse.urlsplit(url)
    hote = morceaux.hostname or ""
    if morceaux.scheme != "https" or hote not in HOTES or morceaux.port not in (None, 443):
        LOGGER.error("hote refuse hote=%s", hote)
        raise ErreurSource("Hôte non autorisé.")
    return hote


class _Redirections(urllib.request.HTTPRedirectHandler):
    """Une redirection ne doit pas sortir de la liste fermée."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _verifier_hote(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


#: Indirections pour les tests : aucun appel réseau ni attente réelle.
_ouvrir = urllib.request.build_opener(_Redirections).open
_dormir = time.sleep


class ErreurSource(Exception):
    """Échec amont. `str()` est un message public, sans URL ni corps de réponse."""

    def __init__(self, message: str, *, statut: int | None = None, corps: str = "") -> None:
        super().__init__(message)
        self.statut = statut
        #: Début du corps d'un refus 400, que Melodi rédige en texte clair.
        self.corps = corps


def _retry_after(entetes: Any) -> float | None:
    brut = entetes.get("Retry-After") if entetes is not None else None
    if brut is None:
        return None
    texte = str(brut).strip()
    try:
        secondes = float(texte)
    except ValueError:
        try:
            quand = email.utils.parsedate_to_datetime(texte)
        except (TypeError, ValueError):
            return None
        if quand.tzinfo is None:
            quand = quand.replace(tzinfo=timezone.utc)
        return max(0.0, (quand - datetime.now(timezone.utc)).total_seconds())
    return secondes if math.isfinite(secondes) and secondes >= 0 else None


def message_quota(hote: str, secondes: float | None) -> str:
    if secondes is None:
        delai = "dans quelques minutes"
    elif secondes < 60:
        delai = f"dans {max(1, math.ceil(secondes))} secondes"
    else:
        delai = f"dans {math.ceil(secondes / 60)} minutes"
    return f"Quota de la source atteint ({hote}), réessayer {delai}."


def _delai_reprise(entetes: Any, tentative: int, debut: float) -> float | None:
    """Attente avant la prochaine tentative, ou None pour abandonner."""
    if tentative >= TENTATIVES_MAX:
        return None
    restant = BUDGET_REPRISE_S - (time.monotonic() - debut)
    annonce = _retry_after(entetes)
    delai = annonce if annonce is not None else RECUL_S * 2 ** (tentative - 1) * (1 + random.random() / 2)
    return delai if delai <= restant else None


def _corps_refus(exc: urllib.error.HTTPError) -> str:
    """Début du corps d'un refus. Melodi le compresse aussi."""
    try:
        brut = exc.read(4096)
        if exc.headers is not None and exc.headers.get("Content-Encoding") == "gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(brut)) as flux:
                brut = flux.read(TAILLE_REFUS_MAX)
    except (OSError, EOFError):
        return ""
    return " ".join(brut.decode("utf-8", "replace").split())[:200]


def _erreur_http(exc: urllib.error.HTTPError, hote: str) -> ErreurSource:
    corps = _corps_refus(exc) if exc.code == 400 else ""
    if exc.code == 429:
        message = message_quota(hote, _retry_after(exc.headers))
    elif exc.code == 404:
        message = f"Introuvable sur {hote}."
    elif exc.code >= 500:
        message = f"Source indisponible ({hote}, HTTP {exc.code}), réessayer plus tard."
    else:
        message = f"Requête refusée par {hote} (HTTP {exc.code})."
    return ErreurSource(message, statut=exc.code, corps=corps)


HEURE = 3600.0
JOUR = 24 * HEURE


def get_json(
    url: str,
    *,
    ttl: float = 0.0,
    extraire: Callable[[Any], Any] | None = None,
    gros: bool = False,
) -> Any:
    """GET puis décodage JSON, avec cache en mémoire, plafond et reprise bornée."""
    hote = _verifier_hote(url)
    entree = CACHE.lire(url)
    if entree is None:
        if gros:
            verrou = VERROUS_GROS[hote]
            if not verrou.acquire(timeout=ATTENTE_GROS_S):
                raise ErreurSource(OCCUPE)
            try:
                entree = CACHE.lire(url) or _charger(url, hote, ttl, extraire, TAILLE_GROS_MAX.get(hote, TAILLE_AMONT_MAX))
            finally:
                verrou.release()
        else:
            entree = _charger(url, hote, ttl, extraire, TAILLE_AMONT_MAX)
    instant, valeur = entree
    contrat.noter_interrogation(instant)
    return valeur


def _charger(url: str, hote: str, ttl: float, extraire: Callable[[Any], Any] | None,
             taille_max: int) -> tuple:
    if not EN_COURS.acquire(timeout=ATTENTE_APPEL_S):
        raise ErreurSource(OCCUPE)
    try:
        instant = contrat.maintenant()
        valeur = _appeler(url, hote, taille_max)
        if extraire:
            valeur = extraire(valeur)
    finally:
        EN_COURS.release()
    entree = (instant, valeur)
    CACHE.ecrire(url, entree, ttl)
    return entree


def _decompresser(brut: bytes, hote: str, taille_max: int) -> bytes:
    """Décompression bornée : la taille est contrôlée sans tout dérouler en mémoire."""
    with gzip.GzipFile(fileobj=io.BytesIO(brut)) as flux:
        clair = flux.read(taille_max + 1)
    if len(clair) > taille_max:
        raise ErreurSource(f"Réponse trop volumineuse de {hote}.")
    return clair


def _appeler(url: str, hote: str, taille_max: int) -> Any:
    chemin = urllib.parse.urlsplit(url).path
    requete = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"donnees-publiques-mcp/{VERSION}",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        },
    )
    debut = time.monotonic()
    tentative = 0
    while True:
        tentative += 1
        attente = LIMITEUR.reserver(hote)
        if attente is None:
            blocage = LIMITEUR.blocage(hote)
            message = (message_quota(hote, blocage) if blocage else
                       f"Trop d'appels simultanés vers {hote}, réessayer dans quelques secondes.")
            raise ErreurSource(message, statut=429)
        if attente:
            _dormir(attente)
        try:
            with _ouvrir(requete, timeout=DELAI_S) as reponse:
                brut = reponse.read(taille_max + 1)
                compresse = reponse.headers.get("Content-Encoding") == "gzip"
            if len(brut) > taille_max:
                raise ErreurSource(f"Réponse trop volumineuse de {hote}.")
            if compresse:
                brut = _decompresser(brut, hote, taille_max)
            return json.loads(brut.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            delai = _delai_reprise(exc.headers, tentative, debut) if exc.code in STATUTS_REJOUES else None
            if delai is None:
                LOGGER.warning("echec hote=%s chemin=%s statut=%s ref=%s", hote,
                               _chemin_sur(chemin), exc.code, pseudonyme(url))
                if exc.code == 429:
                    LIMITEUR.bloquer(hote, _retry_after(exc.headers))
                raise _erreur_http(exc, hote) from None
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            LOGGER.warning("echec hote=%s type=%s", hote, type(exc).__name__)
            raise ErreurSource(f"Échec réseau vers {hote}, réessayer plus tard.") from None
        except ValueError:
            LOGGER.warning("reponse illisible hote=%s", hote)
            raise ErreurSource(f"Réponse illisible de {hote} : source non vérifiée.") from None
        LOGGER.info("reprise hote=%s tentative=%d delai_s=%.2f", hote, tentative, delai)
        _dormir(delai)


def _chemin_sur(chemin: str) -> str:
    """Chemin sans les identifiants qu'il pourrait porter (ex. /communes/93070)."""
    return "/".join("*" if any(c.isdigit() for c in p) else p for p in chemin.split("/"))
