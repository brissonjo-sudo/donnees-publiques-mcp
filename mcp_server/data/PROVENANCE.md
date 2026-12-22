# Données embarquées

| Fichier | Origine | Version | Licence |
|---|---|---|---|
| `populations_2023.csv` | `datagouv/decoupage-administratif`, `sources/donnees_communes.csv` (données Insee, millésime 2023) | commit `f50febe3321d04de6bc4cfd176aa4efed436165f` du 19/01/2026 | Licence Ouverte |
| `natures_juridiques.json` | `annuaire-entreprises-data-gouv-fr/search-api`, `app/labels/` | commit `b85b033689a6ad40b079791c3def9e7eff3af606` du 25/08/2026 | MIT, [notice complète](LICENCE-search-api.txt) |
| `tranches_effectifs.json` | idem | idem | idem |

## Fichier des populations

- Source : 2 167 955 octets, objet Git `e559e2ec6fc2bb4ccfc1404069ec6132a1f050a2`,
  SHA-256 `ccfe782e04ebde04a1706214157b288a0d055eb3ab913ff9f7bab5a3571f67ab`.
- Fichier embarqué : 34 900 communes et arrondissements, SHA-256
  `02175d2aadd5f534dab916c18c523e65537e99f1fcd6d577a68943fd28ca323c`.
- Transformation : trois colonnes (`COM`, `PMUN`, `PTOT`), sans autre filtre ni calcul,
  reproductible par `python -I outils_donnees/populations.py <source> <sortie>`. Sortie
  identique octet pour octet au fichier embarqué (contrôle du 21/12/2026).
- Paris, Lyon et Marseille n'y figurent que par leurs 45 arrondissements : le serveur les
  additionne. Mayotte, Saint-Pierre-et-Miquelon, Saint-Barthélemy, Saint-Martin et les
  collectivités du Pacifique sont absents.

## Ce qui est établi, et ce qui ne l'est pas

Le décret n° 2025-1362 du 26 décembre 2025 est identifié et en vigueur (Légifrance,
`LEGITEXT000053179793`, 21/12/2026). Son texte intégral n'a pas pu être lu par l'outil et
les valeurs du fichier n'ont pas été comparées à celles du décret.

## Champ `origine` des réponses

| Code | Valeur tirée de | Rattachée à un décret |
|---|---|---|
| `fichier_2023` | le fichier embarqué | oui, valeurs non comparées au texte |
| `melodi_reference` | API Melodi, populations de référence | selon `authentification` |
| `melodi_historique` | API Melodi, série recalculée en géographie récente | non |
| `api_decoupage` | API Découpage administratif, sans millésime | non |
