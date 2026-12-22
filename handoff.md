# Passation (22/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lots L0 à L5 faits, L6 écrit et en PR brouillon, rien de fusionné. Service en ligne : `https://donnees-publiques-mcp.onrender.com/mcp`
(Render, offre gratuite, commit `f5f50e9` de `fix/relecture`), sonde correcte sur les trois
outils le 22/12/2026. PR 1 à 5 empilées, aucune fusionnée. 67 tests verts en local.
Les corrections du 22/12/2026 (après `f5f50e9`) ne sont **pas déployées** et l'image Docker
n'a pas été reconstruite avec elles.
Blocage : GitHub Actions ne démarre pas (facturation du compte), donc `checks` ne peut pas
passer, Render ne redéploie pas seul et la sonde programmée ne tourne pas.
Alerte : quota gratuit Render du mois presque épuisé le 22/12/2026 (725,92 heures sur 750,
trois services). Au-delà, tous les services gratuits sont suspendus jusqu'au mois suivant,
dont `droit-francais-pont`. Cause probable : le ping externe qui tient `droit-francais-skill`
éveillé (`docs/pieces-humaines.md`, point 11, de son dépôt).

## 3. Fichiers concernés
`mcp_server/`, `tests/`, `docs/`, `.github/workflows/`, `Dockerfile`, `render.yaml`.

## 4. Changements faits
Branches `docs/l0-sources`, `feat/socle`, `feat/outils`, `feat/tests`, `fix/relecture`.
Render : Blueprint et service `donnees-publiques-mcp` ; l'application GitHub de Render a
accès au dépôt. Variable de dépôt `SERVICE_URL` renseignée. L'ancien dépôt SHA-256 vide est
renommé `donnees-publiques-mcp-sha256` (à supprimer par Jo). `decp-mcp` non modifié.
L6, PR en brouillon : `collectivite-territoriale` 55 (ADR 0047) et 56 (manifestes MCP,
empilée sur 55) ; `DCP-fpt` 29 (0.2.4), `DirFi-fpt` 13 (1.1.1), `Drh-fpt` 35 (0.9.1),
`Dpm-fpt` 18 (1.1.1).

## 5. Tentatives ratées
- Push vers le premier dépôt : format SHA-256, incompatible avec le dépôt local.
- Mémoire sur Render : métriques réservées aux offres payantes.
- Suites de tests du plugin et de DCP lancées d'un bloc : trop longues. Les répartir par
  module, et par test pour les plus lents.

## 6. Prochaines étapes précises
1. Ping externe de `droit-francais-skill` (UptimeRobot) mis en pause le 22/12/2026 à la
   demande de Jo : relire le compteur d'heures dans Render (Billing) le 23/12/2026, puis
   décider en janvier s'il faut le reprendre. Workflow « Surveillance » du même dépôt suspendu
   le même jour : le réactiver à partir du 1er janvier 2027 par
   `gh workflow enable surveillance.yml -R brissonjo-sudo/droit-francais-skill`. Ne pas arrêter ce service : les versions du plugin jusqu'à la 1.5.3 l'utilisent.
2. Jo règle la facturation GitHub, puis diriger la PR 5 vers `main` et la fusionner seule
   par commit de fusion : elle contient les PR 1 à 4, encore réglées sur Python 3.12.
3. Après la fusion : basculer le Blueprint et le service sur `main`, avant de supprimer
   `fix/relecture`, puis lancer la sonde programmée à la main.
4. Redéployer la tête de `fix/relecture` (jamais `cf06879` seul, qui coupe la phrase DGF) avant le 1er janvier 2027 (accord de Jo requis).
5. L6 : Jo tranche l'ADR 0047, puis la publication des quatre skills sources. Ensuite, après
   la 1.5.5 : harnais, réépinglage, version fixée par Jo, cycle de mesure complet.
6. Vers le 1er janvier 2027 : vérifier le décret du millésime 2025.
