# Passation (22/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lots L0 à L5 faits. Service en ligne : `https://donnees-publiques-mcp.onrender.com/mcp`
(Render, offre gratuite, commit `f5f50e9` de `fix/relecture`), sonde correcte sur les trois
outils le 22/12/2026. PR 1 à 5 empilées, aucune fusionnée. 62 tests verts en local ; image
Docker non reconstruite depuis les deux derniers commits de code et de Blueprint.
Blocage : GitHub Actions ne démarre pas (facturation du compte), donc `checks` ne peut pas
passer, Render ne redéploie pas seul et la sonde programmée ne tourne pas.

## 3. Fichiers concernés
`mcp_server/`, `tests/`, `docs/`, `.github/workflows/`, `Dockerfile`, `render.yaml`.

## 4. Changements faits
Branches `docs/l0-sources`, `feat/socle`, `feat/outils`, `feat/tests`, `fix/relecture`.
Render : Blueprint et service `donnees-publiques-mcp` ; l'application GitHub de Render a
accès au dépôt. Variable de dépôt `SERVICE_URL` renseignée. L'ancien dépôt SHA-256 vide est
renommé `donnees-publiques-mcp-sha256` (à supprimer par Jo). `decp-mcp` non modifié.

## 5. Tentatives ratées
- Push vers le premier dépôt : format SHA-256, incompatible avec le dépôt local.
- Diffusion partielle : aucune unité au statut `P` obtenue de l'API entreprises.
- Mémoire sur Render : métriques réservées aux offres payantes.

## 6. Prochaines étapes précises
1. Faire relire `470d20d..HEAD` par un agent neuf : non relu, exigé avant le lot L6.
2. Jo règle la facturation GitHub, puis diriger la PR 5 vers `main` et la fusionner seule
   par commit de fusion : elle contient les PR 1 à 4, encore réglées sur Python 3.12.
3. Après la fusion : basculer le Blueprint et le service sur `main`, avant de supprimer
   `fix/relecture`, puis lancer la sonde programmée à la main.
4. L6 : ADR 0046 (voir `DECISIONS.md`, points 10 et 11), manifestes MCP, consignes des
   skills sources.
5. Vers le 1er janvier 2027 : vérifier le décret du millésime 2025.
