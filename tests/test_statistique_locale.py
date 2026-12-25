import unittest

from mcp_server import contrat
from mcp_server.outils.commune import ALERTE_DGF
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

    def test_population_non_en_vigueur_signalee(self):
        self.routes.update({
            "range/DS_POPULATIONS_REFERENCE": {"range": []},
            "data/DS_POPULATIONS_REFERENCE": "melodi_ref_93070",
        })
        r = self.lire(statistique_locale(jeu="DS_POPULATIONS_REFERENCE", code_geo="93070"))
        self.assertTrue(any("1er janvier 2027" in a for a in r["alertes"]), r["alertes"])
        self.assertTrue(any("DGF" in a for a in r["alertes"]))

    def test_reserves_de_population_entieres_sous_plafond(self):
        """Même quand les données ne tiennent pas, aucune réserve n'est raccourcie."""
        jeu = "DS_POPULATIONS_HISTORIQUES"
        dimensions = {f"DIMENSION_{n}": "C" * 60 for n in range(14)}
        self.routes.update({
            f"range/{jeu}": {"range": []},
            f"data/{jeu}": {"observations": [
                {"dimensions": {"TIME_PERIOD": "2023", **dimensions},
                 "measures": {"OBS_VALUE_NIVEAU": {"value": 1}}}]},
        })
        r = self.lire(statistique_locale(jeu=jeu, code_geo="93070"))
        self.assertTrue({contrat.RACCOURCI, contrat.TROP_LONGUE} & set(r["alertes"]))
        self.assertIn("Série recalculée en géographie récente : chiffres non authentifiés.",
                      r["alertes"])
        self.assertIn(ALERTE_DGF, r["alertes"])

    def test_plafond_avec_de_nombreuses_dimensions(self):
        dimensions = [f"DIMENSION_{n}" for n in range(8)]
        plage = {"range": [
            {"concept": {"code": d, "label": {"fr": d}},
             "values": [{"code": f"C{i}", "label": {"fr": "Libellé très long " * 4}} for i in range(20)]}
            for d in dimensions
        ]}
        donnees = {"observations": [
            {"dimensions": {"TIME_PERIOD": "2023", **{d: f"C{i}" for d in dimensions}},
             "measures": {"OBS_VALUE_NIVEAU": {"value": i}}}
            for i in range(20)
        ]}
        self.routes.update({f"range/{JEU}": plage, f"data/{JEU}": donnees})
        for arguments in ({"jeu": JEU}, {"jeu": JEU, "code_geo": "93070"}):
            with self.subTest(arguments):
                self.lire(statistique_locale(**arguments))

    def test_resultat_tronque_sans_page_suivante_annoncee(self):
        observation = {"dimensions": {"TIME_PERIOD": "2023", "AGE": "_T"},
                       "measures": {"OBS_VALUE_NIVEAU": {"value": 1}}}
        self.routes[f"data/{JEU}"] = {"observations": [observation] * 1000, "paging": {"first": "x"}}
        r = self.lire(statistique_locale(jeu=JEU, code_geo="93070"))
        self.assertIsNone(r["millesime"])
        self.assertTrue(any("tronqué" in a for a in r["alertes"]), r["alertes"])
        self.assertTrue(any("sur au moins 1000" in a for a in r["alertes"]), r["alertes"])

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
