import unittest

from mcp_server.outils.statistique_locale import statistique_locale
from tests.outillage import Base, refus

JEU = "DS_RP_POPULATION_PRINC"


class Statistique(Base):
    def setUp(self):
        super().setUp()
        self.routes = {
            "catalog/all": "melodi_catalogue",
            f"range/{JEU}": "melodi_range_rp",
            f"data/{JEU}": "melodi_data_rp",
        }

    def test_catalogue(self):
        r = self.lire(statistique_locale(recherche="population"))
        self.assertIn(JEU, [j["jeu"] for j in r["donnees"]["jeux"]])

    def test_dimensions_sans_geographie(self):
        r = self.lire(statistique_locale(jeu=JEU))
        codes = [d["filtre"] for d in r["donnees"]["dimensions"]]
        self.assertIn("AGE", codes)
        self.assertNotIn("GEO", codes)

    def test_donnees_plafonnees_avec_libelles_unite_et_periode(self):
        r = self.lire(statistique_locale(jeu=JEU, code_geo="93070"))
        d = r["donnees"]
        self.assertEqual(r["millesime"], "2023")
        self.assertEqual(d["territoire"], "COM-93070")
        self.assertTrue(d["unite"])
        self.assertTrue(d["libelles"]["AGE"])
        self.assertLess(len(d["observations"]), 20)
        self.assertEqual(d["observations"][0]["TIME_PERIOD"], "2023")
        self.assertTrue(any("éléments affichés sur" in a for a in r["alertes"]))

    def test_refus_melodi_compresse(self):
        import gzip

        corps = gzip.compress("La DSD ne possède pas le composant XXX.".encode("utf-8"))
        self.routes = {f"data/{JEU}": refus(400, corps, {"Content-Encoding": "gzip"})}
        with self.assertRaisesRegex(ValueError, "composant XXX"):
            statistique_locale(jeu=JEU, code_geo="93070", filtres={"XXX": "1"})

    def test_entrees_refusees_sans_appel(self):
        cas = (
            {},
            {"jeu": "../catalog"},
            {"jeu": JEU, "code_geo": "93070&x=1"},
            {"jeu": JEU, "code_geo": "93070", "filtres": {"GEO": "COM-75056"}},
            {"jeu": JEU, "code_geo": "93070", "filtres": {"SEX": "a&b"}},
        )
        for arguments in cas:
            with self.subTest(arguments), self.assertRaises(ValueError):
                statistique_locale(**arguments)
        self.assertEqual(self.appels, [])


if __name__ == "__main__":
    unittest.main()
