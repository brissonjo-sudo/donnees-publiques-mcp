# Données embarquées

| Fichier | Origine | Version | Licence |
|---|---|---|---|
| `populations_2023.csv` | `datagouv/decoupage-administratif`, `sources/donnees_communes.csv` (données Insee, millésime 2023) | commit `f50febe3321d04de6bc4cfd176aa4efed436165f` du 19/01/2026 | Licence Ouverte |
| `populations_2025.csv` | Insee, « Populations de référence 2025 », archive `ensemble.zip`, fichier `donnees_communes.csv` (https://www.insee.fr/fr/statistiques/9178186) | téléchargée le 30/12/2026 | données publiques Insee, source à citer |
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

## Fichier des populations 2025

- Archive : 1 116 997 octets, SHA-256 `a2a5ab6c70ec2bcc70dc634465ee8da5636e34b39909e4baa2f96bb284ae90d0`.
  `donnees_communes.csv` extrait : 2 168 273 octets, SHA-256
  `df417dd5ffdc90861665d24ee4bc33cdcf28a1c7c89048a14ab42b5f073a82a9`.
- Fichier embarqué : 34 900 communes et arrondissements, SHA-256
  `afbe3e5fc7676433d4433227d8d9dbeaea69c69b61c73c654264a176eb4e0551`, produit par le même script.
- Sondage du 30/12/2026 : quatre communes (01001, 2A004, 93070, 97411) identiques à l'API
  Melodi. Ce n'est pas une comparaison exhaustive.
- Mêmes absences que pour 2023. L'archive ne couvre pas Mayotte.
- Le décret n° 2026-1319 du 28 décembre 2026 est identifié ; son texte n'a pas été lu et les
  valeurs ne lui ont pas été comparées.

## Ce qui est établi, et ce qui ne l'est pas

Le décret n° 2025-1362 du 26 décembre 2025 est identifié et en vigueur (Légifrance,
`LEGITEXT000053179793`, 21/12/2026). Son texte intégral n'a pas pu être lu par l'outil et
les valeurs du fichier n'ont pas été comparées à celles du décret.

## Champ `origine` des réponses

| Code | Valeur tirée de | Rattachée à un décret |
|---|---|---|
| `fichier_2023`, `fichier_2025` | le fichier embarqué du millésime | oui, valeurs non comparées au texte |
| `melodi_reference` | API Melodi, populations de référence | selon `authentification` |
| `melodi_historique` | API Melodi, série recalculée en géographie récente | non |
| `api_decoupage` | API Découpage administratif, sans millésime | non |
