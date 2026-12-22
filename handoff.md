# Passation (22/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lots L0 à L5 faits, L6 écrit et en PR brouillon, rien de fusionné. Service en ligne : `https://donnees-publiques-mcp.onrender.com/mcp`
(Render, offre gratuite, commit `9f45606` de `fix/relecture`), sonde correcte sur les trois
outils le 22/12/2026. PR 1 à 5 empilées, aucune fusionnée. 68 tests verts en local.
Le cadrage `dpo-ct` de la diffusion partielle, corrigé ensuite, n'est **pas déployé**.
Dépôt public depuis le 22/12/2026. Déploiement Render à la main. Notes d'exploitation :
`exploitation.local.md` (non versionné, poste de travail).

## 3. Fichiers concernés
`mcp_server/`, `tests/`, `docs/`, `.github/workflows/`, `Dockerfile`, `render.yaml`.

## 4. Changements faits
Branches `docs/l0-sources`, `feat/socle`, `feat/outils`, `feat/tests`, `fix/relecture`.
Render : Blueprint et service `donnees-publiques-mcp` ; l'application GitHub de Render a
accès au dépôt. Variable de dépôt `SERVICE_URL` renseignée. `decp-mcp` non modifié.
L6, PR en brouillon : `collectivite-territoriale` 55 (ADR 0047) et 56 (manifestes MCP,
empilée sur 55) ; `DCP-fpt` 29 (0.2.4), `DirFi-fpt` 13 (1.1.1), `Drh-fpt` 35 (0.9.1),
`Dpm-fpt` 18 (1.1.1).

## 5. Tentatives ratées
- Push vers le premier dépôt : format SHA-256, incompatible avec le dépôt local.
- Suites de tests du plugin et de DCP lancées d'un bloc : trop longues. Les répartir par
  module, et par test pour les plus lents.

## 6. Prochaines étapes précises
1. Lire `exploitation.local.md` avant tout déploiement.
2. Une fois `checks` vert, diriger la PR 5 vers `main` et la fusionner seule
   par commit de fusion : elle contient les PR 1 à 4, encore réglées sur Python 3.12.
3. Après la fusion : basculer le Blueprint et le service sur `main`, avant de supprimer
   `fix/relecture`, puis lancer la sonde programmée à la main.
4. Redéployer à la main la version qui contient l'indicateur `diffusion_partielle`.
5. L6 : Jo tranche l'ADR 0047, puis la publication des quatre skills sources. Ensuite, après
   la 1.5.5 : harnais, réépinglage, version fixée par Jo, cycle de mesure complet.
6. Vers le 1er janvier 2027 : vérifier le décret du millésime 2025.
