# Passation (21/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
Lot L0 terminé et relu. Lot L1 en attente de quatre arbitrages de Jo, listés à la fin de
`docs/adr/0001-sources.md`. Dépôt GitHub privé créé, encore vide.

## 3. Fichiers concernés
`docs/adr/0001-sources.md`, `DECISIONS.md`, `ORCHESTRATION.md`, `.gitignore`.

## 4. Changements faits
Dépôt local initialisé sur la branche `docs/l0-sources`, remote `origin` ajouté. Aucun
commit, aucun push. Aucune modification de `decp-mcp` ni d'un autre dépôt.

## 5. Tentatives ratées
- Diffusion partielle : aucune unité au statut `P` obtenue de l'API entreprises.
- `get_text` sur le décret n° 2025-1362 : erreur du connecteur (identifiant de section) ;
  son existence et son titre sont confirmés par `search_texts`.
- Libellés Melodi : pas de route par dimension, seulement `/melodi/range/<jeu>` entier.

## 6. Prochaines étapes précises
1. Recueillir les arbitrages de Jo et les consigner dans `DECISIONS.md`.
2. Dans cet ordre : commit initial sur `main` avec un `ci.yml` minimal (job nommé
   `checks`, comme dans `droit-francais-skill`), push de `main`, protection de `main`
   exigeant `checks`, puis push de `docs/l0-sources` et PR.
3. L1 sur la branche `feat/socle` (`mcp==2.3.0`, modèle : `droit-francais-skill`).
4. Mettre à jour le vault Obsidian et Graphify à la fin de L1.
