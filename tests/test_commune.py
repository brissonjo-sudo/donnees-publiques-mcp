import unittest
from unittest import mock

from mcp_server import populations
from mcp_server.outils.commune import ALERTE_DGF, commune
from tests.outillage import Base, fixture, refus


class Commune(Base):
    def setUp(self):
        super().setUp()
        self.routes = {
            "communes/93070?": "geo_93070",
            "communes/75056?": "geo_75056",
            "communes/97611?": "geo_97611",
            "communes?nom=": "geo_saint_ouen",
            "GEO=COM-93070": "melodi_ref_93070",
            "GEO=COM-75056": "melodi_ref_75056",
            "GEO=COM-97611": "melodi_ref_97611",
            "DS_POPULATIONS_HISTORIQUES": {"observations": []},
        }

    def test_deux_millesimes_dates(self):
        r = self.lire(commune(code="93070"))
        vigueur, avenir = r["donnees"]["populations"]
        self.assertEqual(
            (vigueur["millesime"], vigueur["municipale"], vigueur["totale"], vigueur["statut"]),
            ("2023", 53615, 53747, "en vigueur"),
        )
        self.assertEqual(
            (avenir["millesime"], avenir["municipale"], avenir["totale"], avenir["vigueur"]),
            ("2025", 58020, 58149, "2027-01-01"),
        )
        self.assertEqual(r["millesime"], "2023")
        self.assertIn(ALERTE_DGF, r["alertes"])
        self.assertTrue(any("1er janvier 2027" in a for a in r["alertes"]))

    def test_provenance_et_authentification_par_valeur(self):
        r = self.lire(commune(code="93070"))
        vigueur, avenir = r["donnees"]["populations"]
        self.assertEqual((vigueur["origine"], vigueur["authentification"]),
                         ("fichier_2023", "décret n° 2025-1362 du 26 décembre 2025, valeurs non comparées"))
        self.assertEqual((avenir["origine"], avenir["authentification"]),
                         ("melodi_reference", None))
        self.assertIn("donnees_communes.csv", r["source"]["url"])
        self.assertIn("Copie datagouv ; API Melodi", r["source"]["service"])

    def test_extrait_tronque_sans_millesime(self):
        tronque = fixture("melodi_ref_93070")
        tronque["paging"] = {"isLast": False}
        self.routes["GEO=COM-93070"] = tronque
        r = self.lire(commune(code="93070"))
        self.assertIsNone(r["millesime"])
        self.assertTrue(any("tronqué" in a for a in r["alertes"]), r["alertes"])

    def test_nom_exact(self):
        r = self.lire(commune(nom="saint ouen sur seine"))
        self.assertEqual(r["donnees"]["code"], "93070")

    def test_homonymes_sans_choix(self):
        r = self.lire(commune(nom="Saint-Ouen"))
        codes = [c["code"] for c in r["donnees"]["communes"]]
        self.assertIn("41226", codes)
        self.assertIn("80711", codes)
        self.assertNotIn("93070", codes)
        self.assertFalse(any("GEO=" in a for a in self.appels))

    def test_homonymes_evinces_de_la_recherche_floue(self):
        self.routes["communes?nom=Mont&"] = []
        r = self.lire(commune(nom="Mont"))
        self.assertEqual(len(r["donnees"]["communes"]), 3)

    def test_paris_additionne_les_arrondissements(self):
        r = self.lire(commune(code="75056"))
        self.assertEqual(r["donnees"]["populations"][0]["totale"], 2119412)

    def test_territoire_non_couvert(self):
        r = self.lire(commune(code="97611"))
        self.assertIsNone(r["millesime"])
        self.assertIsNone(r["donnees"]["populations"][0]["millesime"])

    def test_code_inconnu(self):
        self.routes = {"communes/99999?": refus(404)}
        self.assertFalse(self.lire(commune(code="99999"))["donnees"]["trouve"])

    def test_entrees_refusees_sans_appel(self):
        for arguments in ({}, {"code": "934000"}, {"code": "93/70"}, {"nom": "x", "departement": "abc"}):
            with self.subTest(arguments), self.assertRaises(ValueError):
                commune(**arguments)
        self.assertEqual(self.appels, [])


class Fenetre(Base):
    def test_perimetre_modifie(self):
        recalculee = fixture("melodi_ref_93070")
        recalculee["observations"] = [
            {"dimensions": {"TIME_PERIOD": "2023", "POPREF_MEASURE": "PMUN"},
             "measures": {"OBS_VALUE_NIVEAU": {"value": 60000.0}}}
        ]
        self.routes = {
            "communes/93070?": "geo_93070",
            "DS_POPULATIONS_REFERENCE": "melodi_ref_93070",
            "DS_POPULATIONS_HISTORIQUES": recalculee,
        }
        r = self.lire(commune(code="93070"))
        self.assertIsNone(r["millesime"])
        self.assertTrue(any("Périmètre modifié" in a for a in r["alertes"]))

    def test_commune_absente_du_fichier_authentifie(self):
        recalculee = fixture("melodi_ref_93070")
        recalculee["observations"] = [
            {"dimensions": {"TIME_PERIOD": "2023", "POPREF_MEASURE": "PMUN"},
             "measures": {"OBS_VALUE_NIVEAU": {"value": 1000.0}}}
        ]
        self.routes = {
            "communes/93070?": "geo_93070",
            "DS_POPULATIONS_REFERENCE": "melodi_ref_93070",
            "DS_POPULATIONS_HISTORIQUES": recalculee,
        }
        with mock.patch.object(populations, "du_fichier", lambda millesime, code: None):
            r = self.lire(commune(code="93070"))
        self.assertIsNone(r["millesime"])
        self.assertEqual(r["donnees"]["populations"][0]["statut"], "recalculée")

    def test_territoire_inconnu_de_melodi(self):
        self.routes = {
            "communes/97611?": "geo_97611",
            "GEO=COM-97611": refus(400, "Aucun territoire trouvé pour COM-97611-2026".encode()),
        }
        r = self.lire(commune(code="97611"))
        self.assertIsNone(r["millesime"])
        self.assertIn("geo.api.gouv.fr", r["source"]["url"])


class Apres2027(Commune.__bases__[0]):
    JOUR = "2027-01-02"

    def test_un_seul_millesime_en_vigueur(self):
        self.routes = {"communes/93070?": "geo_93070", "GEO=COM-93070": "melodi_ref_93070"}
        r = self.lire(commune(code="93070"))
        self.assertEqual(r["millesime"], "2025")
        self.assertEqual([p["municipale"] for p in r["donnees"]["populations"]], [58020])
        self.assertIsNone(r["donnees"]["populations"][0]["authentification"])
        self.assertTrue(any("non vérifié" in a for a in r["alertes"]), r["alertes"])
        self.assertIn("melodi/data", r["source"]["url"])


class SourceEnRetard(Base):
    """Après le 1er janvier 2027, Melodi ne renvoie encore que le millésime 2023."""

    JOUR = "2027-01-02"

    def routes_avec(self, historique: list[dict]):
        ancien = fixture("melodi_ref_93070")
        for observation in ancien["observations"]:
            observation["dimensions"]["TIME_PERIOD"] = "2023"
        self.routes = {
            "communes/93070?": "geo_93070",
            "DS_POPULATIONS_REFERENCE": ancien,
            "DS_POPULATIONS_HISTORIQUES": {"observations": historique},
        }

    def test_historique_seul_jamais_en_vigueur_ni_a_venir(self):
        self.routes_avec([{"dimensions": {"TIME_PERIOD": "2025", "POPREF_MEASURE": "PMUN"},
                           "measures": {"OBS_VALUE_NIVEAU": {"value": 58020.0}}}])
        r = self.lire(commune(code="93070"))
        statuts = [p["statut"] for p in r["donnees"]["populations"]]
        self.assertEqual(statuts, ["recalculée", "ancienne"])
        self.assertTrue(any("Source en retard" in a for a in r["alertes"]), r["alertes"])
        self.assertFalse(any("n'entre en vigueur" in a for a in r["alertes"]))
        self.assertEqual(r["millesime"], "2025")
        self.assertTrue(any("en vigueur : 2025" in a and "non authentifiée" in a
                            for a in r["alertes"]), r["alertes"])

    def test_source_en_retard_garde_les_donnees_d_une_fiche_longue(self):
        self.routes_avec([{"dimensions": {"TIME_PERIOD": "2025", "POPREF_MEASURE": "PMUN"},
                           "measures": {"OBS_VALUE_NIVEAU": {"value": 58020.0}}}])
        fiche = fixture("geo_93070")
        fiche["nom"] = "Saint-Remy-en-Bouzemont-Saint-Genest-et-Isson"
        fiche["epci"]["nom"] = "CC Perthois-Bocage et Der et autres communes associées du territoire"
        fiche["codesPostaux"] = ["93400", "93401", "93402", "93403", "93404", "93405"]
        self.routes["communes/93070?"] = fiche
        texte = commune(code="93070")
        r = self.lire(texte)
        self.assertLessEqual(len(texte), 1500)
        self.assertIn(ALERTE_DGF, r["alertes"])
        self.assertEqual([p["municipale"] for p in r["donnees"]["populations"]][0], 58020)
        self.assertEqual(r["donnees"]["populations"][0]["statut"], "recalculée")

    def test_sans_valeur_en_vigueur_pas_de_millesime(self):
        self.routes_avec([])
        r = self.lire(commune(code="93070"))
        self.assertIsNone(r["millesime"])
        self.assertEqual([p["statut"] for p in r["donnees"]["populations"]], ["ancienne"])
        self.assertFalse(any("créée ou modifiée" in a for a in r["alertes"]), r["alertes"])


class TableDesMillesimes(Base):
    def test_un_fichier_embarque_cite_sa_source(self):
        for millesime, ligne in populations.MILLESIMES.items():
            if ligne["fichier"]:
                with self.subTest(millesime=millesime):
                    self.assertTrue(ligne.get("url_fichier", "").startswith("https://"))


class MillesimeInconnu(Base):
    JOUR = "2028-01-02"

    def test_ne_pretend_pas_savoir_ce_qui_est_en_vigueur(self):
        futur = fixture("melodi_ref_93070")
        for observation in futur["observations"]:
            observation["dimensions"]["TIME_PERIOD"] = "2026"
        historique = fixture("melodi_ref_93070")
        historique["observations"] = [
            {"dimensions": {"TIME_PERIOD": "2025", "POPREF_MEASURE": "PMUN"},
             "measures": {"OBS_VALUE_NIVEAU": {"value": 58020.0}}}
        ]
        self.routes = {
            "communes/93070?": "geo_93070",
            "DS_POPULATIONS_REFERENCE": futur,
            "DS_POPULATIONS_HISTORIQUES": historique,
        }
        r = self.lire(commune(code="93070"))
        self.assertIsNone(r["millesime"])
        self.assertEqual(r["donnees"]["populations"][0]["statut"], "à confirmer")
        self.assertIsNone(r["donnees"]["populations"][1]["vigueur"])


if __name__ == "__main__":
    unittest.main()
