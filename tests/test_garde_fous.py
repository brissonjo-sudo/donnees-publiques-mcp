import unittest
import urllib.request

from mcp_server import transport
from mcp_server.limiteur import Limiteur
from tests.outillage import Base, refus

URL = "https://recherche-entreprises.api.gouv.fr/search?q=00000001800010"


class GardeFous(Base):
    def test_429_message_clair_sans_boucle(self):
        self.routes = {"search?": refus(429, entetes={"Retry-After": "120"})}
        with self.assertRaisesRegex(transport.ErreurSource, "dans 2 minutes"):
            transport.get_json(URL)
        self.assertEqual(len(self.appels), 1)
        with self.assertRaisesRegex(transport.ErreurSource, "Quota de la source atteint"):
            transport.get_json(URL + "&autre=1")
        self.assertEqual(len(self.appels), 1, "la source bloquée ne doit plus être appelée")

    def test_reprise_bornee(self):
        self.routes = {"search?": refus(503)}
        with self.assertRaises(transport.ErreurSource):
            transport.get_json(URL)
        self.assertEqual(len(self.appels), transport.TENTATIVES_MAX)

    def test_pas_de_reprise_sur_400(self):
        self.routes = {"search?": refus(400)}
        with self.assertRaises(transport.ErreurSource):
            transport.get_json(URL)
        self.assertEqual(len(self.appels), 1)

    def test_hotes_fermes(self):
        for url in ("https://exemple.org/", "http://api.insee.fr/", "https://api.insee.fr:8443/",
                    "https://api.insee.fr@exemple.org/", "file:///etc/passwd"):
            with self.subTest(url), self.assertRaises(transport.ErreurSource):
                transport.get_json(url)
        self.assertEqual(self.appels, [])

    def test_redirection_hors_liste_refusee(self):
        requete = urllib.request.Request("https://api.insee.fr/x")
        with self.assertRaises(transport.ErreurSource):
            transport._Redirections().redirect_request(
                requete, None, 302, "Found", {}, "https://exemple.org/y"
            )

    def test_cache(self):
        self.routes = {"search?": {"results": []}}
        transport.get_json(URL, ttl=transport.HEURE)
        transport.get_json(URL, ttl=transport.HEURE)
        self.assertEqual(len(self.appels), 1)

    def test_journal_sans_numero(self):
        self.routes = {"search?": refus(503)}
        with self.assertLogs("donnees_publiques", "DEBUG") as journal:
            with self.assertRaises(transport.ErreurSource) as erreur:
                transport.get_json(URL)
        self.assertNotIn("00000001800010", "\n".join(journal.output) + str(erreur.exception))

    def test_plafond_par_seconde(self):
        horloge = [100.0]
        limiteur = Limiteur({"h": 2}, horloge=lambda: horloge[0])
        self.assertEqual([limiteur.reserver("h"), limiteur.reserver("h")], [0.0, 0.0])
        self.assertEqual(limiteur.reserver("h"), 1.0)
        limiteur.reserver("h")
        limiteur.reserver("h")
        limiteur.reserver("h")
        self.assertIsNone(limiteur.reserver("h"), "au-delà de l'attente maximale, refuser")


if __name__ == "__main__":
    unittest.main()
