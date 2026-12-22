# Passation (22/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lots L0 à L5 faits, L6 écrit et en PR brouillon, rien de fusionné. Service en ligne : `https://donnees-publiques-mcp.onrender.com/mcp`
(Render, offre gratuite, commit `f5f50e9` de `fix/relecture`), sonde correcte sur les trois
outils le 22/12/2026. PR 1 à 5 empilées, aucune fusionnée. 65 tests verts en local.
Le correctif `cf06879` n'est **pas déployé** et l'image Docker n'a pas été reconstruite avec lui.
Blocage : GitHub Actions ne démarre pas (facturation du compte), donc `checks` ne peut pas
passer, Render ne redéploie pas seul et la sonde programmée ne tourne pas.
Alerte : quota gratuit Render du mois presque épuisé le 22/12/2026 (725,92 heures sur 750,
trois services). Au-delà, tous les services gratuits sont suspendus jusqu'au mois suivant,
dont `droit-francais-pont`.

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
- Diffusion partielle : aucune unité au statut `P` obtenue de l'API entreprises.
- Mémoire sur Render : métriques réservées aux offres payantes.
- Suites de tests du plugin et de DCP lancées d'un bloc : trop longues. Les répartir par
  module, et par test pour les plus lents.

## 6. Prochaines étapes précises
1. Jo décide de l'hébergement Render : offre payante, ou arrêt d'un des trois services.
2. Jo règle la facturation GitHub, puis diriger la PR 5 vers `main` et la fusionner seule
   par commit de fusion : elle contient les PR 1 à 4, encore réglées sur Python 3.12.
3. Après la fusion : basculer le Blueprint et le service sur `main`, avant de supprimer
   `fix/relecture`, puis lancer la sonde programmée à la main.
4. Redéployer le service avec `cf06879` avant le 1er janvier 2027 (accord de Jo requis).
5. L6 : Jo tranche l'ADR 0047, puis la publication des quatre skills sources. Ensuite, après
   la 1.5.5 : harnais, réépinglage, version fixée par Jo, cycle de mesure complet.
6. Vers le 1er janvier 2027 : vérifier le décret du millésime 2025.
