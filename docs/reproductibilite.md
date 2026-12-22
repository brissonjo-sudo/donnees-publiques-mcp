# Reproductibilité, dépendances et mémoire

État au 21/12/2026.

## Ce qui est figé

- Image de base : `python:3.15-alpine` désignée par condensat (Python 3.15.2).
- Dépendances Python, directes et transitives : `constraints-mcp.txt`, utilisé par le
  `Dockerfile` et par l'intégration continue.
- Données embarquées : voir `mcp_server/data/PROVENANCE.md`.

## Ce qui ne l'est pas

- `apk upgrade` dans le `Dockerfile` : il applique les correctifs de sécurité Alpine du
  jour de la construction. Deux constructions à des dates différentes peuvent différer.
- Les contraintes fixent les versions, pas les empreintes des paquets téléchargés.
- L'intégration continue tourne sur Ubuntu avec le dernier Python 3.15.

## Audit des dépendances

`pip-audit` 2.10.1 sur `constraints-mcp.txt`, le 21/12/2026 : aucune vulnérabilité connue.
Cet audit ne couvre pas les paquets Alpine de l'image. À rejouer avant le déploiement :

```powershell
pip-audit --no-deps --disable-pip -r constraints-mcp.txt
```

## Mémoire

Plafonds posés dans `mcp_server/transport.py` et `mcp_server/cache.py` :

| Objet | Plafond |
|---|---|
| Appels amont en cours | 8 |
| Réponse amont ordinaire, décompressée | 2 Mo |
| Gros fichier, un seul à la fois par hôte | 8 Mo (découpage), 20 Mo (Melodi) |
| Cache | 256 entrées, 8 Mo de JSON |

Une réponse décodée pèse environ 9 fois sa taille (27,5 Mo de JSON, pic à 236 Mo, mesure
du 21/12/2026). Pire cas estimé, à ces plafonds : 2 gros fichiers et 6 appels ordinaires,
soit environ 350 Mo, hors interpréteur et cache. C'est une estimation, non éprouvée.

Mesure faite avec ces plafonds : conteneur limité à 512 Mo, cinq appels réels simultanés
dont trois listes de modalités, pic à 212 Mo, pas d'arrêt pour mémoire.
Sur le service Render (offre gratuite, 22/12/2026) : cinq appels simultanés, dont quatre
listes de modalités, ont répondu en 0,7 à 5,9 s, certains sans doute depuis le cache. Aucun
redémarrage n'apparaît dans les événements. Le pic de mémoire n'y est pas mesurable : les
métriques applicatives demandent une offre payante.

Un appel garde son jeton pendant les attentes et les reprises : huit appels lents suffisent
à faire répondre « service occupé » aux suivants. C'est le prix du plafond.
