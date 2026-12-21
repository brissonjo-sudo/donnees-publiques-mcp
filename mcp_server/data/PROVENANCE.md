# Données embarquées

| Fichier | Origine | Version | Licence |
|---|---|---|---|
| `populations_2023.csv` | `datagouv/decoupage-administratif`, `sources/donnees_communes.csv` (données Insee, millésime 2023) | commit `f50febe` du 19/01/2026 | Licence Ouverte |
| `natures_juridiques.json` | `annuaire-entreprises-data-gouv-fr/search-api`, `app/labels/` | commit `b85b033` du 25/08/2026 | MIT, Copyright (c) 2025 DINUM |
| `tranches_effectifs.json` | idem | idem | idem |

Le fichier des populations est réduit à trois colonnes (code, municipale, totale). Il ne
contient pas Paris, Lyon et Marseille comme communes (seulement leurs arrondissements),
ni Mayotte, Saint-Pierre-et-Miquelon, Saint-Barthélemy, Saint-Martin et les collectivités
du Pacifique.
