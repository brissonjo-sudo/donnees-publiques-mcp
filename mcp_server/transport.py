"""Transport HTTP JSON en bibliothèque standard.

Adapté de `skill/scripts/droit_francais/transport.py` du dépôt `droit-francais-skill`
(reprise bornée, respect de `Retry-After`, message public stable, détail au journal).

Les journaux ne portent jamais l'URL : un paramètre peut contenir le SIRET d'une
personne physique.
"""

from __future__ import annotations

import email.utils
import gzip
import json
import logging
import math
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from mcp_server import VERSION

DELAI_S = 15
#: Tentatives au plus, première comprise : deux reprises, jamais davantage.
TENTATIVES_MAX = 3
BUDGET_REPRISE_S = 8.0
RECUL_S = 0.5
STATUTS_REJOUES = frozenset({429, 500, 502, 503, 504})
#: La liste des modalités d'un jeu Melodi pèse environ 13 Mo.
TAILLE_AMONT_MAX = 40 * 1024 * 1024

LOGGER = logging.getLogger("donnees_publiques.transport")

#: Indirections pour les tests : aucun appel réseau ni attente réelle.
_ouvrir = urllib.request.urlopen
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


def _erreur_http(exc: urllib.error.HTTPError, hote: str) -> ErreurSource:
    corps = ""
    if exc.code == 400:
        corps = " ".join(exc.read(500).decode("utf-8", "replace").split())[:200]
    if exc.code == 429:
        message = message_quota(hote, _retry_after(exc.headers))
    elif exc.code == 404:
        message = f"Introuvable sur {hote}."
    elif exc.code >= 500:
        message = f"Source indisponible ({hote}, HTTP {exc.code}), réessayer plus tard."
    else:
        message = f"Requête refusée par {hote} (HTTP {exc.code})."
    return ErreurSource(message, statut=exc.code, corps=corps)


def get_json(url: str) -> Any:
    """GET puis décodage JSON, avec au plus deux reprises sur 429 ou 5xx."""
    morceaux = urllib.parse.urlsplit(url)
    hote, chemin = morceaux.hostname or "", morceaux.path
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
        try:
            with _ouvrir(requete, timeout=DELAI_S) as reponse:
                brut = reponse.read(TAILLE_AMONT_MAX + 1)
                if reponse.headers.get("Content-Encoding") == "gzip":
                    brut = gzip.decompress(brut)
            if len(brut) > TAILLE_AMONT_MAX:
                raise ErreurSource(f"Réponse trop volumineuse de {hote}.")
            return json.loads(brut.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            delai = _delai_reprise(exc.headers, tentative, debut) if exc.code in STATUTS_REJOUES else None
            if delai is None:
                LOGGER.warning("echec hote=%s chemin=%s statut=%s", hote, _chemin_sur(chemin), exc.code)
                raise _erreur_http(exc, hote) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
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
