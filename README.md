# donnees-publiques-mcp

Serveur MCP en **lecture seule** sur des données publiques françaises. Sans clé, sans
compte, sans authentification. Aucune donnée d'utilisateur conservée.

## Outils

| Outil | Rôle | Source |
|---|---|---|
| `commune` | Code INSEE, SIREN, EPCI, département, région, codes postaux, populations municipale et totale datées | API Découpage administratif, API Melodi (Insee) |
| `entreprise` | État d'une unité légale ou d'un établissement, par SIREN, SIRET ou dénomination | API Recherche d'entreprises (données Sirene) |
| `statistique_locale` | Catalogue, dimensions puis valeurs des statistiques locales de l'Insee | API Melodi |

Chaque réponse porte la même structure (`donnees`, `source`, `millesime`,
`interroge_le`, `alertes`, `personne_physique`) et tient en moins de 1 500 caractères.
Une fiche `commune` trop longue perd d'abord ses codes postaux et sa région, et une alerte le dit.

## Limites à connaître

- **Des données, pas des règles.** Un seuil, une obligation ou un délai se vérifie sur
  Légifrance.
- **Population.** Deux millésimes peuvent coexister : celui en vigueur et le dernier
  publié. La population DGF (DGCL) est différente. Le code général des collectivités
  territoriales retient en principe la population totale (article R. 2151-2, avec des
  exceptions).
- **Territoires sans millésime** : Mayotte, les autres collectivités d'outre-mer non
  couvertes par Melodi et les communes plus récentes que le découpage du millésime.
- **Entreprises non diffusibles** : absentes de la source. Une unité à diffusion partielle
  est rendue sans ses champs masqués, avec une alerte.
- **Non couvert** : base Sirene complète, délinquance (SSMSI), marchés publics (DECP,
  lot ultérieur).
- **Premier appel lent** si l'hébergement met le service en veille (offre gratuite de
  Render) : compter jusqu'à une minute.

## Lancer

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-mcp.txt -c constraints-mcp.txt
.venv\Scripts\python -m mcp_server.server                              # stdio
.venv\Scripts\python -m mcp_server.server --transport streamable-http  # /mcp et /health
```

`MCP_HOST`, `PORT` et `MCP_LOG_LEVEL` : voir `.env.example`.

## Tester

```powershell
.venv\Scripts\python -m unittest discover -s tests -t .   # hors réseau
.venv\Scripts\python -m tests.sonde http://127.0.0.1:8000/mcp  # vrais appels
```

## Déployer (Render)

Service en ligne : `https://donnees-publiques-mcp.onrender.com/mcp` (santé : `/health`).
Adresse publique, sans authentification.

`render.yaml` décrit le service : image Docker, offre gratuite, région Francfort, contrôle
de santé `/health`. Le déploiement est manuel, depuis le tableau de bord.

Pour le recréer :

1. Autoriser l'application GitHub de Render à accéder à ce dépôt.
2. Dans le tableau de bord Render : New, Blueprint, choisir ce dépôt.
3. Choisir la branche qui contient `render.yaml` (`main` est présélectionnée).
4. Cliquer sur « Deploy Blueprint ». Aucune variable d'environnement ni secret à saisir.
5. Renseigner la variable de dépôt `SERVICE_URL` (adresse se terminant par `/mcp`). La
   sonde programmée ne s'exécute qu'une fois son workflow présent sur `main`.

## Entretien annuel (décembre)

À la publication des populations de référence par l'Insee : ajouter le millésime dans
`mcp_server/populations.py` (entrée en vigueur, géographie) et, si possible, le fichier
`mcp_server/data/populations_<millésime>.csv` (script `outils_donnees/populations.py`),
avec ses clés `url_fichier` (adresse de la source) et `copie` (son nom court). Le fichier du millésime en vigueur doit
être embarqué avant la publication du suivant : ensuite, seule une population municipale
recalculée reste disponible. Si un millésime publié manque à la table, le serveur signale
que sa date d'entrée en vigueur est inconnue. Il ne détecte pas l'oubli tant que la source
n'a rien publié de plus récent. `authentification` reste `None` tant que le
décret n'est pas identifié au Journal officiel. Elle précise « valeurs non comparées » tant que
les chiffres n'ont pas été confrontés au texte.

Versions, reproductibilité et mémoire : [`docs/reproductibilite.md`](docs/reproductibilite.md).

## Licence

[EUPL 1.2](LICENSE) ([version française](LICENCE.fr.txt)). Données embarquées :
[`mcp_server/data/PROVENANCE.md`](mcp_server/data/PROVENANCE.md). Données interrogées :
Licence Ouverte 2.0, source Insee et producteurs de chaque API.
