# ADR 0001 : sources de données et vérifications préalables (lot L0)

Date : 21/12/2026. Statut : **acceptée** (arbitrages de Jo du 21/12/2026, fin de document).
Origine : [passation du 21/12/2026](../passation-2026-12-21.md) et ADR 0043 du dépôt `collectivite-territoriale`
(serveur séparé, sans authentification, en lecture seule, données et non règles).

Aucun code dans ce lot. Tous les appels datent du 21/12/2026, entre 15:50 et 16:10 UTC,
en lecture seule, sans clé ni en-tête d'authentification. Les identifiants cités
désignent des personnes morales. Relecture par un agent Opus le même jour, remarques
intégrées.

## Synthèse

| Source | Sans clé | Limite de débit | Verdict |
|---|---|---|---|
| API Découpage administratif (`geo.api.gouv.fr`) | Oui | Non documentée | Retenue pour l'identité de la commune. Ne donne pas le millésime. |
| API Melodi (Insee) | Oui | 20 requêtes par seconde | Retenue : population avec millésime, et `statistique_locale`. |
| API Recherche d'entreprises | Oui | 7 par seconde par adresse IP, 30 par seconde par ASN | Retenue, diffusion partielle non vérifiée. |
| Dépôt `decp-mcp` | sans objet | sans objet | Non embryonnaire : arbitrage demandé. |

## 1. API Découpage administratif

- Appel : `https://geo.api.gouv.fr/communes?nom=Saint-Ouen-sur-Seine&fields=code,nom,siren,codeEpci,epci,codeDepartement,codeRegion,population,codesPostaux,surface`
  : HTTP 200.
- Les dix champs demandés sont présents. `surface` est en hectares, `epci` est un objet
  `{code, nom}`, `codesPostaux` un tableau.
- La recherche par nom est floue et classée par score : « Saint-Ouen » place
  Sainte-Ouenne en tête. Le serveur doit comparer les noms lui-même et proposer la liste
  des homonymes. Le filtre `codeDepartement` fonctionne.
- `population` est la population municipale : la définition de l'API l'écrit
  (dépôt `etalab/api-geo`, `definition.yml`).
- **Millésime : absent de la réponse, des en-têtes et de la documentation de l'API.** Il
  se déduit seulement du dépôt de données `datagouv/decoupage-administratif` (commit du
  19/01/2026, « Update pop 2023 and EPT to 2025 ») : millésime 2023, en vigueur au
  1er janvier 2026 (https://www.insee.fr/fr/statistiques/8680726?sommaire=8681011),
  authentifié par le décret n° 2025-1362 du 26 décembre 2025 (vérifié sur Légifrance).
- Aucune limite de débit documentée ni en-tête de débit. `Cache-Control: max-age=3600`.
- Licence : Licence Ouverte (README du dépôt de données).

## 2. API Melodi (Insee)

- `https://api.insee.fr/melodi/catalog/all` : HTTP 200, 1,5 Mo, 167 jeux, avec titre,
  identifiant, période couverte et date de modification.
- `https://api.insee.fr/melodi/data/<jeu>?GEO=COM-93070` : HTTP 200, réponse compacte,
  `TIME_PERIOD` explicite.
- `https://api.insee.fr/melodi/range/<jeu>` : libellés des modalités, HTTP 200, mais
  10,8 Mo pour `DS_POPULATIONS_REFERENCE` (35 355 codes géographiques). À mettre en
  cache et à ne jamais renvoyer tel quel.
- Territoire inconnu : réponse en texte brut (« Aucun territoire trouvé pour
  COM-75101-2026 »), pas en JSON. Territoire non couvert : `observations` vide.
- Ne jamais lire la période dans les titres ou les descriptions du catalogue, qui se
  contredisent : seulement `temporal` ou `TIME_PERIOD`.
- Conditions d'utilisation, version du 09/07/2024, lues dans le navigateur
  (https://portail-api.insee.fr/catalog/api/a890b735-159c-4c91-90b7-35159c7c9126/doc?page=e58bbbe2-e906-4ac9-8bbb-e2e9069ac9d9) :
  « L'usage d'API Melodi est soumis à une limite de 20 interrogations par seconde dans
  le cadre d'une navigation sans identification » ; l'Insee peut changer cette limite ;
  réutilisation sous « Licence Ouverte / Open Licence version 2.0 ».

### Constat majeur : deux populations municipales coexistent

Saint-Ouen-sur-Seine (93070), population municipale :

| Millésime | Valeur | Jeu | Statut au 21/12/2026 |
|---|---|---|---|
| 2023 | 53 615 | `DS_POPULATIONS_HISTORIQUES`, et `geo.api.gouv.fr` | En vigueur depuis le 1er janvier 2026 |
| 2024 | 56 409 | `DS_POPULATIONS_HISTORIQUES` | Série historique |
| 2025 | 58 020 (totale : 58 149) | `DS_POPULATIONS_REFERENCE` et `DS_POPULATIONS_HISTORIQUES` | Publié par l'Insee, prend effet au 1er janvier 2027, décret à vérifier |

L'Insee indique qu'à partir de fin 2026 la date de référence est avancée d'un an : les
populations diffusées fin 2026 décrivent la situation au 1er janvier 2025 et prennent
effet au 1er janvier 2027. Que le millésime 2024 ne prenne jamais effet est une
inférence de notre part.

Conséquences :

- `DS_POPULATIONS_REFERENCE` ne contient que le dernier millésime publié (PMUN, PCAP,
  PTOT). Chaque année, il précède le millésime en vigueur pendant environ un mois
  (publié début décembre), puis les deux coïncident.
- `DS_POPULATIONS_HISTORIQUES` ne donne que la population municipale, recalculée dans la
  géographie au 1er janvier 2026. Après une fusion, ses valeurs peuvent différer des
  chiffres authentifiés.
- `geo.api.gouv.fr` restera probablement au millésime 2023 après le 1er janvier 2027 :
  la mise à jour précédente date du 19 janvier.
- Entre millésimes 2019 à 2029, l'Insee demande de ne comparer que des millésimes
  distants d'au moins six ans.

### Population totale

L'article R. 2151-2 du code général des collectivités territoriales (en vigueur, vérifié
sur Légifrance le 21/12/2026) dispose que, sous réserve des articles R. 2151-3 et
R. 2151-4, la population qui sert à l'application de ce code est la **population
totale** ; pour l'article L. 1621-2 et le chapitre III du titre II du livre Ier de la
deuxième partie, c'est la population totale prise en compte lors du dernier
renouvellement intégral du conseil municipal. La passation ne prévoit que la population
municipale.

### Territoires et cas particuliers

- Melodi couvre la « France hors Mayotte » et n'a aucun code 975 à 978. `geo.api` renvoie
  pourtant une population pour Mayotte (Mamoudzou : 71 437, origine non confirmée).
  Selon la relecture, 111 communes de `geo.api` sont absentes de Melodi : ne jamais leur
  attribuer le millésime 2023, mais renvoyer `millesime: null` avec une alerte.
- Arrondissements de Paris, Lyon et Marseille : Melodi les expose en `ARM-` (75101 :
  14 383 au millésime 2025) et non en `COM-` ; `geo.api` accepte `/communes/75101`.
- Communes créées ou modifiées après les limites territoriales du millésime :
  `millesime: null` avec une alerte.

## 3. API Recherche d'entreprises

- `https://recherche-entreprises.api.gouv.fr/search?q=<SIREN ou SIRET>` : HTTP 200.
  Un SIREN ou un SIRET dans `q` déclenche une recherche directe, les autres filtres
  sont ignorés. Exemples testés : `q=441639465` (SIREN), `q=44163946500026` (SIRET d'un
  établissement non siège fermé), `q=60203475300015` (SIRET d'une unité cessée).
- Spécification : `https://recherche-entreprises.api.gouv.fr/openapi.json`.
  Limite : 7 requêtes par seconde par adresse IP et 30 par seconde par ASN, HTTP 429
  avec `Retry-After`. La limite par ASN concerne un hébergement mutualisé.
- Recherche par dénomination : `per_page` de 1 à 25 (26 renvoie HTTP 400).
- SIRET : l'établissement demandé, siège ou non, est dans `matching_etablissements`, et
  le siège reste dans `siege`. SIREN : `matching_etablissements` est vide.
- État : `etat_administratif` vaut `A` ou `C` pour l'unité légale, `A` ou `F` pour un
  établissement.
- Cessation : `date_fermeture`. Renseignée sur 50 unités cessées testées
  (`?etat_administratif=C&nature_juridique=5710` puis `5499`), mais `null` sur une unité
  fermée en 1990 : prévoir l'alerte.
- Sur les 25 sociétés par actions simplifiées cessées, une a un siège encore marqué
  actif : renvoyer les deux états sans les déduire l'un de l'autre.
- `nature_juridique` et `tranche_effectif_salarie` sont des codes **sans libellé**. Les
  tables sont dans le dépôt `annuaire-entreprises-data-gouv-fr/search-api`
  (`app/labels/`, licence MIT).
- Les entreprises non diffusibles ne sont pas accessibles (spécification).
- **Non confirmé : diffusion partielle.** `statut_diffusion` vaut `O` ou `P`. Aucune
  unité `P` observée sur deux passes de 75 et 200 réponses « entrepreneur individuel »,
  qui peuvent se recouvrir (seuls les statuts ont été comptés). La liste des champs
  masqués n'est pas documentée.
- Licence : la base Sirene est publiée sous Licence Ouverte 2.0 (identifiant `lov2` sur
  data.gouv.fr). L'API elle-même n'annonce pas de licence pour ses réponses. Service
  produit par la direction interministérielle du numérique, données Sirene de l'Insee.

## 4. Dépôt `decp-mcp`

État au 21/12/2026 : privé, un seul commit (29/11/2026), **version 0.1.0 complète et non
déployée** : trois outils en lecture seule, client avec cache et garde de quota, tests
hors réseau, Dockerfile, ADR propre. Même SDK que prévu ici (`mcp==2.3.0`). Son ADR 0001
retient Scaleway Serverless Containers (décision de Jo du 29/11/2026), alors que la
passation prévoit Render. Rien n'a été modifié ni archivé.

## 5. Protection de `main`

Le dépôt est privé et vide. La protection est disponible sur les dépôts privés du
compte : `my-personal-digital-space` (privé) répond HTTP 200 sur
`branches/main/protection`, et `Korpus-PM` (privé) a une règle active. Elle sera posée
dès que `main` existera.

## Arbitrages de Jo du 21/12/2026

1. **Population** : « Les deux, datés ». `commune` renvoie le millésime en vigueur et le
   dernier publié, population municipale et totale, chacun avec sa date d'entrée en
   vigueur. `geo.api.gouv.fr` ne sert qu'à l'identité. La population totale 2023, absente
   des deux API, vient du fichier `sources/donnees_communes.csv` de
   `datagouv/decoupage-administratif`. Une table « millésime, entrée en vigueur,
   géographie, décret » est complétée chaque année.
2. **`decp-mcp`** : « Les reprendre ici ». Le code rejoint ce dépôt au lot DECP ;
   `decp-mcp` sera archivé à ce moment, avec l'accord écrit de Jo, pas avant.
3. **Hébergeur** : « Render ».
4. **Diffusion partielle** : « Fixture d'après la doc », avec une alerte de comportement
   non confirmé.

## Périmètre qui en découle

`commune`, `entreprise` et `statistique_locale` sont réalisables sans clé. Aucune source
à clé privée n'est nécessaire.
