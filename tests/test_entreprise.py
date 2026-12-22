import unittest

from mcp_server import transport
from mcp_server.outils.entreprise import ALERTE_DIFFUSION, ALERTE_PERSONNE, entreprise, numero_valide
from tests.outillage import Base, fixture


class Entreprise(Base):
    def interroger(self, nom_fixture):
        siret = fixture(nom_fixture)["results"][0]["siege"]["siret"]
        self.routes = {"search?": nom_fixture}
        return siret, self.lire(entreprise(siret))

    def test_cessee(self):
        _, r = self.interroger("ent_cessee")
        self.assertEqual(r["donnees"]["etat"], "cessé")
        self.assertEqual(r["donnees"]["date_cessation"], "2024-03-31")
        self.assertEqual(r["donnees"]["etablissement_demande"]["etat"], "fermé")
        self.assertFalse(r["personne_physique"])

    def test_cessation_a_venir_signalee(self):
        fiche = fixture("ent_cessee")
        fiche["results"][0]["date_fermeture"] = "2999-12-31"
        self.routes = {"search?": fiche}
        r = self.lire(entreprise(fiche["results"][0]["siege"]["siret"]))
        self.assertTrue(any("à venir selon la source" in a for a in r["alertes"]), r["alertes"])

    def test_cessee_sans_date(self):
        _, r = self.interroger("ent_cessee_sans_date")
        self.assertIsNone(r["donnees"]["date_cessation"])
        self.assertTrue(any("non renseignée" in a for a in r["alertes"]))

    def test_entrepreneur_individuel(self):
        _, r = self.interroger("ent_individuelle")
        self.assertTrue(r["personne_physique"])
        self.assertIn(ALERTE_PERSONNE, r["alertes"])
        self.assertEqual(r["donnees"]["categorie_juridique"]["libelle"], "Entrepreneur individuel")

    def test_diffusion_partielle(self):
        _, r = self.interroger("ent_partielle")
        self.assertIsNone(r["donnees"]["siege"]["adresse"])
        self.assertIn(ALERTE_DIFFUSION, r["alertes"])

    def test_etablissement_ferme_d_une_unite_active(self):
        reponse = fixture("ent_individuelle")
        unite = reponse["results"][0]
        unite["nature_juridique"] = "5710"
        unite["matching_etablissements"] = [
            {**unite["siege"], "siret": "00000003400025", "etat_administratif": "F",
             "est_siege": False}
        ]
        self.routes = {"search?": reponse}
        r = self.lire(entreprise("00000003400025"))
        self.assertTrue(any("toujours active" in a for a in r["alertes"]))
        self.assertTrue(any("non renseignée" in a for a in r["alertes"]))

    def test_champs_tres_longs_sous_le_plafond(self):
        reponse = fixture("ent_partielle")
        unite = reponse["results"][0]
        unite["nom_complet"] = "DENOMINATION " * 60
        unite["siege"]["adresse"] = "ADRESSE " * 60
        unite["etat_administratif"] = "C"
        unite["matching_etablissements"] = [dict(unite["siege"])]
        self.routes = {"search?": reponse}
        r = self.lire(entreprise(unite["siege"]["siret"]))
        self.assertEqual(r["donnees"]["siren"], unite["siren"])

    def test_requete_sans_dirigeants(self):
        self.interroger("ent_cessee")
        self.assertIn("minimal=true", self.appels[0])
        self.assertNotIn("dirigeants", self.appels[0])

    def test_introuvable(self):
        self.routes = {"search?": {"results": [], "total_results": 0}}
        r = self.lire(entreprise("000000000"))
        self.assertFalse(r["donnees"]["trouve"])

    def test_siret_absent_de_la_reponse(self):
        self.routes = {"search?": "ent_cessee"}
        r = self.lire(entreprise("00000001800028"))
        self.assertIsNone(r["donnees"]["etablissement_demande"])

    def test_nom(self):
        unite = fixture("ent_individuelle")["results"][0]
        self.routes = {"search?": {"results": [unite] * 5, "total_results": 40}}
        r = self.lire(entreprise("entite factice"))
        self.assertLessEqual(len(r["donnees"]["resultats"]), 5)
        self.assertTrue(r["personne_physique"])
        self.assertIn("per_page=5", self.appels[0])

    def test_nom_avec_diffusion_partielle_garde_des_resultats(self):
        unite = fixture("ent_partielle")["results"][0]
        unite["nature_juridique"] = "6540"
        unite["nom_complet"] = "SOCIETE CIVILE IMMOBILIERE DU PARC DE LA VALLEE HAUTE (SCIPVH)"
        unite["siege"]["libelle_commune"] = "SAINT-REMY-EN-BOUZEMONT-SAINT-GENEST-ET-ISSON"
        self.routes = {"search?": {"results": [unite] * 5, "total_results": 5}}
        r = self.lire(entreprise("societe civile immobiliere du parc de la vallee haute"))
        self.assertTrue(r["donnees"]["resultats"][0]["siren"])
        self.assertIn(ALERTE_DIFFUSION, r["alertes"])
        self.assertFalse(r["personne_physique"])
        self.assertTrue(r["donnees"]["resultats"][0]["diffusion_partielle"])

    def test_diffusion_partielle_impose_le_cadrage(self):
        self.assertIn("dpo-ct", ALERTE_DIFFUSION)
        for nature, physique in (("6540", False), ("1000", True), (None, True), ("[ND]", True)):
            with self.subTest(nature=nature):
                reponse = fixture("ent_partielle")
                unite = reponse["results"][0]
                unite["nature_juridique"] = nature
                self.routes = {"search?": reponse}
                transport.CACHE.vider()
                r = self.lire(entreprise(unite["siege"]["siret"]))
                self.assertTrue(r["donnees"]["diffusion_partielle"])
                self.assertEqual(r["personne_physique"], physique)
                self.assertIn(ALERTE_DIFFUSION, r["alertes"])

    def test_numero_invalide_sans_appel(self):
        for saisie in ("123456789", "12345", "4416394650002", "ab"):
            with self.subTest(saisie), self.assertRaises(ValueError):
                entreprise(saisie)
        self.assertEqual(self.appels, [])

    def test_cle_de_controle(self):
        self.assertTrue(numero_valide("219300704"))
        self.assertTrue(numero_valide("35600000000048"))
        self.assertFalse(numero_valide("219300705"))


if __name__ == "__main__":
    unittest.main()
