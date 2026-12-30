# Passation (26/12/2026)

## 1. Objectif
Serveur MCP « données publiques » (communes, entreprises, statistiques locales), sans
clé, en lecture seule, puis intégration au plugin `collectivite-territoriale`.
Cahier des charges : `docs/passation-2026-12-21.md`.

## 2. État actuel
- Serveur : lots L0 à L5 fusionnés dans `main`. 77 tests, vérification `checks` active.
- Version déployée : `967960a`. `commune` et `statistique_locale` y ont été contrôlés en
  ligne le 22/12/2026.
- **`entreprise` : non vérifié en conditions réelles sur cette version.** Le statut est levé
  quand le service déployé rend une réponse structurée complète, avec source, date
  d'interrogation, état administratif et réserves attendues. Un code HTTP 200 ne suffit pas.
  `tests/sonde.py` contrôle ces champs sur une personne morale entièrement diffusée. Les
  réserves propres aux personnes physiques et à la diffusion partielle ne sont testées que
  hors réseau, pour ne pas interroger une personne réelle.
- Intégration au plugin (lot L6) : proposée, ni fusionnée ni publiée.

## 3. Fichiers concernés
`mcp_server/`, `tests/`, `docs/`, `.github/workflows/`, `Dockerfile`, `render.yaml`.

## 4. Changements faits
Voir `CHANGELOG.md` pour le serveur et `DECISIONS.md` pour les choix structurants.
Le 23/12/2026, les consignes des skills sources ont été complétées : cadrage `dpo-ct` aussi
pour `diffusion_partielle`, envoi limité au nécessaire avant l'appel, aucune conclusion
tirée d'une réponse douteuse ou d'un serveur en échec.
Le 26/12/2026, réserves de population rendues entières (`contrat.reponse`, champs
`secondaires`). Simulation de 34 969 communes dans sept situations de source : aucune réserve
coupée, aucune fiche vidée. Reste une commune au nom d'EPCI très long : si son périmètre
avait changé, la mention du décret serait raccourcie, pas l'alerte.

## 5. Tentatives ratées
- Push vers le premier dépôt : format SHA-256, incompatible avec le dépôt local.
- Suites de tests longues lancées d'un bloc : les répartir par module, et par test pour les
  plus lents.

## 6. Prochaines étapes précises
1. Faire relire et fusionner la garantie des réserves dans les réponses longues, puis
   redéployer ce commit : la version en ligne peut encore les raccourcir.
2. Dès que le service répond, contrôler `entreprise` en ligne avec
   `python -m tests.sonde <adresse>/mcp`, selon le critère de la section 2. Ce contrôle est
   distinct du point précédent.
3. Lot L6 : traiter les remarques de relecture, puis faire trancher l'ADR 0048 avant toute
   intégration.
4. Millésime 2025 : décret n° 2026-1319 du 28 décembre 2026 inscrit le 30/12/2026, texte
   intégral non lu. Reste à embarquer `populations_2025.csv` (source Insee) : sans lui,
   si Melodi annonce encore 2023 après le 1er janvier 2027, seule la série recalculée (non
   authentifiée, sans total) est disponible.
5. Lot distinct : si Melodi est absent ou tronqué, `calculer_populations` sort avant de lire
   le fichier embarqué. Faire servir le fichier dans ce cas.
6. Ne redéployer qu'un commit testé, et seulement si le code du serveur change.
