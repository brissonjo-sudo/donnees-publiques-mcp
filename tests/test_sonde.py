import json
import unittest
from datetime import timedelta

from mcp_server import contrat
from mcp_server.outils.commune import ALERTE_DGF, commune
from mcp_server.outils.entreprise import ALERTE_DIFFUSION, ALERTE_PERSONNE, entreprise
from tests.outillage import Base
from tests.sonde import verifier


def il_y_a(**ecart):
    return (contrat.maintenant() - timedelta(**ecart)).isoformat(timespec="seconds")


def reponse(donnees, url, millesime="2023", alertes=(ALERTE_DGF,), **champs):
    return json.dumps({"donnees": donnees, "source": {"url": url}, "millesime": millesime,
                       "interroge_le": il_y_a(), "alertes": alertes,
                       "personne_physique": False, **champs})


INSEE = "https://api.insee.fr/melodi/data/X?GEO=COM-93070&q=219300704"
ENTREPRISES = "https://recherche-entreprises.api.gouv.fr/search?q=219300704"
COMMUNE = {"code": "93070", "siren": "219300704", "populations": [
    {"municipale": 53615, "statut": "en vigueur", "origine": "fichier_2023",
     "authentification": None}]}
ENTREPRISE = {"siren": "219300704", "etat": "actif", "diffusion_partielle": False}
DEBUT_RESERVE = "Pas de millésime : données Sirene, fiche mise à jour par l'Insee le "
RESERVE = DEBUT_RESERVE + "2026-12-04."
STATISTIQUE = {"territoire": "COM-93070", "observations": [{"valeur": 58020}]}


def fiche(donnees=ENTREPRISE, url=ENTREPRISES, **champs):
    return reponse(donnees, url, **{"millesime": None, "alertes": (RESERVE,), **champs})


class Sonde(unittest.TestCase):
    def test_reponses_correctes(self):
        for outil, texte in (("commune", reponse(COMMUNE, INSEE)),
                             ("entreprise", fiche()),
                             ("entreprise", fiche(interroge_le=il_y_a(hours=24))),
                             ("entreprise", fiche(alertes=[DEBUT_RESERVE + "date inconnue."])),
                             ("statistique_locale", reponse(STATISTIQUE, INSEE))):
            with self.subTest(outil):
                self.assertEqual(verifier(outil, texte), [])

    def test_date_d_interrogation(self):
        """Un seul défaut par cas : le motif attendu est le seul rendu."""
        sans_fuseau = contrat.maintenant().replace(tzinfo=None).isoformat()
        for valeur in (None, "", "hier", 20261223, sans_fuseau, il_y_a(hours=26), il_y_a(hours=-1)):
            for outil, texte in (("commune", reponse(COMMUNE, INSEE, interroge_le=valeur)),
                                 ("entreprise", fiche(interroge_le=valeur)),
                                 ("statistique_locale",
                                  reponse(STATISTIQUE, INSEE, interroge_le=valeur))):
                with self.subTest(outil=outil, valeur=valeur):
                    self.assertEqual(verifier(outil, texte),
                                     ["date d'interrogation absente ou hors limites"])

    def test_reserves_de_l_entreprise(self):
        sans_indicateur = {c: v for c, v in ENTREPRISE.items() if c != "diffusion_partielle"}
        contraire = "réserve contraire aux indicateurs"
        incomplete = "réserve sur le millésime absente ou incomplète"
        demain = (contrat.maintenant() + timedelta(days=1)).date().isoformat()
        for texte, motif in (
            (fiche(alertes=()), incomplete),
            (fiche(alertes=(DEBUT_RESERVE,)), incomplete),
            (fiche(alertes=(RESERVE[:-1],)), incomplete),
            (fiche(alertes=(DEBUT_RESERVE + "2026-13-45.",)), incomplete),
            (fiche(alertes=(DEBUT_RESERVE + demain + ".",)), incomplete),
            (fiche(alertes=(RESERVE + " Suite.",)), incomplete),
            (fiche(alertes=(RESERVE, contrat.RACCOURCI)), "réponse raccourcie"),
            (fiche({**ENTREPRISE, "denomination": "COMMUNE DE SAINT-OU…"}), "réponse raccourcie"),
            (fiche(millesime="2025"), "millésime inattendu"),
            (fiche(personne_physique=True), "indicateur personne_physique inattendu"),
            (fiche(personne_physique=None), "indicateur personne_physique inattendu"),
            (fiche({**ENTREPRISE, "diffusion_partielle": True}),
             "indicateur diffusion_partielle inattendu"),
            (fiche(sans_indicateur), "indicateur diffusion_partielle inattendu"),
            (fiche(alertes=(ALERTE_PERSONNE, RESERVE)), contraire),
            (fiche(alertes=(ALERTE_DIFFUSION, RESERVE)), contraire),
        ):
            with self.subTest(motif=motif, texte=texte[:200]):
                self.assertEqual(verifier("entreprise", texte), [motif])

    def test_alertes_hors_contrat(self):
        for alertes in (None, RESERVE, {"0": RESERVE}, [RESERVE, None], [[RESERVE]]):
            for outil, texte in (("commune", reponse(COMMUNE, INSEE, alertes=alertes)),
                                 ("entreprise", fiche(alertes=alertes)),
                                 ("statistique_locale",
                                  reponse(STATISTIQUE, INSEE, alertes=alertes))):
                with self.subTest(outil=outil, alertes=alertes):
                    self.assertEqual(verifier(outil, texte), ["alertes hors contrat"])

    def test_sans_alertes(self):
        texte = json.loads(fiche())
        del texte["alertes"]
        self.assertEqual(verifier("entreprise", json.dumps(texte)), ["réponse hors contrat"])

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
            ("entreprise", fiche({"trouve": False})),
            ("entreprise", fiche({**ENTREPRISE, "etat": "cessé"})),
            ("entreprise", fiche(url="https://exemple.org/219300704")),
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

    def test_la_fiche_de_l_outil_passe_la_sonde(self):
        self.routes = {"search?": {"total_results": 1, "results": [{
            "siren": "219300704", "etat_administratif": "A", "nature_juridique": "7210",
            "statut_diffusion": "O", "date_mise_a_jour_insee": "2026-12-04T00:00:00", "siege": {}}]}}
        self.assertEqual(verifier("entreprise", entreprise("219300704")), [])


if __name__ == "__main__":
    unittest.main()
