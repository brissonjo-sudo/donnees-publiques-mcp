# Passation (23/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lots L0 à L5 faits et fusionnés dans `main` par la PR 5 ; L6 écrit, en PR brouillon.
Service en ligne : `https://donnees-publiques-mcp.onrender.com/mcp` (Render, offre gratuite,
branche `main`, déploiement à la main). 68 tests, vérification `checks` active.
Dépôt public depuis le 22/12/2026. Notes d'exploitation :
`exploitation.local.md` (non versionné, poste de travail).

## 3. Fichiers concernés
`mcp_server/`, `tests/`, `docs/`, `.github/workflows/`, `Dockerfile`, `render.yaml`.

## 4. Changements faits
PR 1 à 5 closes, leurs branches supprimées : tout est dans `main`.
Render : Blueprint et service `donnees-publiques-mcp` ; l'application GitHub de Render a
accès au dépôt. Variable de dépôt `SERVICE_URL` renseignée.
L6, PR en brouillon : `collectivite-territoriale` 55 (ADR 0047) et 56 (manifestes MCP,
empilée sur 55) ; `DCP-fpt` 29 (0.2.4), `DirFi-fpt` 13 (1.1.1), `Drh-fpt` 35 (0.9.1),
`Dpm-fpt` 18 (1.1.1). Consignes des quatre skills complétées le 23/12/2026 : cadrage
`dpo-ct` aussi pour `diffusion_partielle`, envoi limité au nécessaire avant l'appel, aucune
conclusion tirée d'une réponse douteuse ou d'un serveur en échec.

## 5. Tentatives ratées
- Push vers le premier dépôt : format SHA-256, incompatible avec le dépôt local.
- Suites de tests du plugin et de DCP lancées d'un bloc : trop longues. Les répartir par
  module, et par test pour les plus lents.

## 6. Prochaines étapes précises
1. Lire `exploitation.local.md` avant tout déploiement.
2. Ne redéployer qu'un commit testé, à la main, et seulement si le code du serveur change.
3. Sonder l'outil `entreprise` en ligne : son API publique était en panne le 22/12/2026,
   aucune réponse réelle n'a été contrôlée depuis le dernier déploiement.
4. Remarque ouverte de la PR 5 : garantir la réserve « non authentifiée » entière dans les
   réponses les plus longues.
5. L6 : traiter les remarques des PR 55 et 56, puis Jo tranche l'ADR 0047 et la publication
   des quatre skills sources. Ensuite, après la 1.5.5 : harnais, réépinglage, version fixée par Jo, cycle de mesure complet.
6. Vers le 1er janvier 2027 : vérifier le décret du millésime 2025.
