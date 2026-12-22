# Passation (21/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lots L0 à L4 écrits, relus et publiés en PR empilées 1 à 5 sur
`brissonjo-sudo/donnees-publiques-mcp`, aucune fusionnée. Tests verts en local, et dans l'image
Docker (construite et sondée le 21/12/2026). Blocage :
GitHub Actions ne démarre pas (facturation du compte), donc `checks` ne peut pas passer.
L5 (Render) attend l'accord de Jo ; L6 attend L5.

## 3. Fichiers concernés
`mcp_server/`, `tests/`, `docs/`, `.github/workflows/`, `Dockerfile`.

## 4. Changements faits
Branches `docs/l0-sources`, `feat/socle`, `feat/outils`, `feat/tests`, `fix/relecture`.
L'ancien dépôt SHA-256 vide est renommé `donnees-publiques-mcp-sha256` (à supprimer par
Jo). `decp-mcp` non modifié.

## 5. Tentatives ratées
- Push vers le premier dépôt : format SHA-256, incompatible avec le dépôt local.
- Diffusion partielle : aucune unité au statut `P` obtenue de l'API entreprises.

## 6. Prochaines étapes précises
1. Jo règle la facturation GitHub, puis diriger la PR 5 vers `main` et la fusionner seule
   par commit de fusion : elle contient les PR 1 à 4, encore réglées sur Python 3.12.
2. L5, accord de Jo reçu le 22/12/2026 (« Go ») : créer le Blueprint Render (`render.yaml`,
   voir le README), puis variable de dépôt `SERVICE_URL` (terminée par `/mcp`).
3. L6 : ADR 0046 (voir `DECISIONS.md`, points 10 et 11), manifestes MCP, consignes des
   skills sources.
