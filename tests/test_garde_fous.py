import unittest
import urllib.request
from datetime import timedelta
from unittest import mock

from mcp_server import contrat, transport
from mcp_server.cache import Cache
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

    def test_429_court_reprise_puis_abandon(self):
        self.routes = {"search?": refus(429, entetes={"Retry-After": "1"})}
        with self.assertRaisesRegex(transport.ErreurSource, "réessayer dans 1 secondes"):
            transport.get_json(URL)
        self.assertEqual(len(self.appels), transport.TENTATIVES_MAX)
        self.assertEqual(self.attentes[:2], [1.0, 1.0])

    def test_refus_local_sans_parler_de_quota(self):
        self.routes = {"search?": {"results": []}}
        with self.assertRaisesRegex(transport.ErreurSource, "simultanés"):
            for n in range(40):
                transport.get_json(f"{URL}&n={n}")

    def test_cache_borne_en_volume(self):
        cache = Cache(volume_max=100)
        for n in range(20):
            cache.ecrire(str(n), "x" * 30, 60)
        self.assertLessEqual(cache.volume, 100)
        self.assertIsNone(cache.lire("0"))

    def test_reponse_amont_trop_grosse_une_fois_decompressee(self):
        import gzip

        with mock.patch.object(transport, "TAILLE_AMONT_MAX", 1000):
            with self.assertRaisesRegex(transport.ErreurSource, "volumineuse"):
                transport._decompresser(gzip.compress(b"0" * 100_000), "h")

    def test_la_liste_des_communes_n_attend_pas_melodi(self):
        self.routes = {"geo.api.gouv.fr": []}
        with mock.patch.object(transport, "ATTENTE_GROS_S", 0.01):
            with transport.VERROUS_GROS["api.insee.fr"]:
                self.assertEqual(
                    transport.get_json("https://geo.api.gouv.fr/departements", gros=True), [])
                with self.assertRaisesRegex(transport.ErreurSource, "occupé"):
                    transport.get_json("https://api.insee.fr/melodi/catalog/all", gros=True)

    def test_interroge_le_est_la_date_de_la_donnee_en_cache(self):
        self.routes = {"search?": {"results": []}}
        transport.get_json(URL, ttl=transport.HEURE)
        plus_tard = contrat.maintenant() + timedelta(hours=1)
        with mock.patch.object(contrat, "maintenant", lambda: plus_tard):
            contrat.oublier_interrogations()
            transport.get_json(URL, ttl=transport.HEURE)
            texte = contrat.reponse({}, contrat.source("p", "s", "u"), millesime="x")
        self.assertIn("T12:00:00", texte)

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
