"""Faux réseau : sert les fixtures selon l'URL et compte les appels. Aucun accès réel."""

from __future__ import annotations

import io
import json
import unittest
import urllib.error
import urllib.parse
from datetime import datetime
from email.message import Message
from pathlib import Path
from unittest import mock

from mcp_server import contrat, transport
from mcp_server.sources import geo

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def fixture(nom: str):
    return json.loads((FIXTURES / f"{nom}.json").read_text(encoding="utf-8"))


class Reponse(io.BytesIO):
    def __init__(self, corps: bytes, entetes: dict | None = None) -> None:
        super().__init__(corps)
        self.headers = entetes or {}


def refus(statut: int, corps: bytes = b"", entetes: dict | None = None) -> urllib.error.HTTPError:
    message = Message()
    for cle, valeur in (entetes or {}).items():
        message[cle] = valeur
    return urllib.error.HTTPError("https://exemple", statut, "refus", message, io.BytesIO(corps))


class Base(unittest.TestCase):
    """`self.routes` associe un fragment d'URL à une fixture, une valeur ou une exception."""

    JOUR = "2026-12-21"

    def setUp(self) -> None:
        self.routes: dict[str, object] = {}
        self.appels: list[str] = []
        self.attentes: list[float] = []
        transport.CACHE.vider()
        contrat.oublier_interrogations()
        transport.LIMITEUR.reinitialiser()
        maintenant = datetime.fromisoformat(f"{self.JOUR}T12:00:00").replace(tzinfo=contrat.FUSEAU)
        for cible, nom, valeur in (
            (transport, "_ouvrir", self._ouvrir),
            (transport, "_dormir", self.attentes.append),
            (contrat, "maintenant", lambda: maintenant),
        ):
            correctif = mock.patch.object(cible, nom, valeur)
            correctif.start()
            self.addCleanup(correctif.stop)

    def _ouvrir(self, requete, timeout=None):
        url = urllib.parse.unquote(requete.full_url)
        self.appels.append(url)
        if url == urllib.parse.unquote(geo.URL_LISTE) and url not in self.routes:
            return Reponse(json.dumps(fixture("geo_liste")).encode("utf-8"))
        for fragment, valeur in self.routes.items():
            if fragment in url:
                if isinstance(valeur, BaseException):
                    raise valeur
                if isinstance(valeur, str):
                    valeur = fixture(valeur)
                return Reponse(json.dumps(valeur).encode("utf-8"))
        raise AssertionError(f"URL sans fixture : {url}")

    def lire(self, texte: str) -> dict:
        """Décode une réponse d'outil et contrôle le contrat commun."""
        self.assertLessEqual(len(texte), contrat.TAILLE_MAX, texte)
        reponse = json.loads(texte)
        self.assertEqual(
            set(reponse),
            {"donnees", "source", "millesime", "interroge_le", "alertes", "personne_physique"},
        )
        self.assertEqual(set(reponse["source"]), {"producteur", "service", "url", "licence"})
        if reponse["millesime"] is None:
            self.assertTrue(any("millésime" in a.lower() for a in reponse["alertes"]), reponse["alertes"])
        return reponse
