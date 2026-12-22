import json
import unittest

from mcp_server.outils.commune import ALERTE_DGF, commune
from tests.outillage import Base
from tests.sonde import verifier


def reponse(donnees, url, millesime="2023", alertes=(ALERTE_DGF,)):
    return json.dumps({"donnees": donnees, "source": {"url": url}, "millesime": millesime,
                       "alertes": list(alertes)})


INSEE = "https://api.insee.fr/melodi/data/X?GEO=COM-93070&q=219300704"
ENTREPRISES = "https://recherche-entreprises.api.gouv.fr/search?q=219300704"
COMMUNE = {"code": "93070", "siren": "219300704", "populations": [
    {"municipale": 53615, "statut": "en vigueur", "origine": "fichier_2023",
     "authentification": None}]}
ENTREPRISE = {"siren": "219300704", "etat": "actif"}
STATISTIQUE = {"territoire": "COM-93070", "observations": [{"valeur": 58020}]}


class Sonde(unittest.TestCase):
    def test_reponses_correctes(self):
        for outil, donnees, url in (("commune", COMMUNE, INSEE),
                                    ("entreprise", ENTREPRISE, ENTREPRISES),
                                    ("statistique_locale", STATISTIQUE, INSEE)):
            with self.subTest(outil):
                self.assertEqual(verifier(outil, reponse(donnees, url)), [])

    def test_reponses_fausses_refusees(self):
        cas = (
            ("commune", reponse({**COMMUNE, "populations": []}, INSEE)),
            ("commune", reponse({"trouve": False}, INSEE)),
            ("commune", reponse(COMMUNE, INSEE, millesime=None)),
            ("commune", reponse(None, INSEE)),
            ("commune", reponse(COMMUNE, INSEE, alertes=())),
            ("commune", reponse({**COMMUNE, "populations": [{"municipale": 53615}]}, INSEE)),
            ("commune", reponse({**COMMUNE, "populations": [
                *COMMUNE["populations"], {"municipale": 1, "statut": "ancienne"}]}, INSEE)),
            ("entreprise", reponse({"trouve": False}, ENTREPRISES)),
            ("entreprise", reponse({**ENTREPRISE, "etat": "cessé"}, ENTREPRISES)),
            ("entreprise", reponse(ENTREPRISE, "https://exemple.org/219300704")),
            # Le territoire figure dans l'adresse de la source, pas dans les données.
            ("statistique_locale", reponse({"observations": []}, INSEE)),
            ("statistique_locale", reponse({**STATISTIQUE, "observations": [{"valeur": None}]}, INSEE)),
            ("statistique_locale", "pas du JSON"),
            ("statistique_locale", reponse(STATISTIQUE, INSEE) + " " * 1500),
        )
        for outil, texte in cas:
            with self.subTest(outil=outil, texte=texte[:80]):
                self.assertTrue(verifier(outil, texte))


class SortieReelle(Base):
    def test_la_sortie_de_l_outil_passe_la_sonde(self):
        self.routes = {"communes/93070?": "geo_93070", "GEO=COM-93070": "melodi_ref_93070",
                       "DS_POPULATIONS_HISTORIQUES": {"observations": []}}
        self.assertEqual(verifier("commune", commune(code="93070")), [])


if __name__ == "__main__":
    unittest.main()
