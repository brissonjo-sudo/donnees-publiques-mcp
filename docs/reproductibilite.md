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
| Réponse amont ordinaire | 4 Mo (compressée comme décompressée) |
| Gros fichier (catalogue, modalités, liste des communes) | 40 Mo, un seul à la fois par hôte |
| Cache | 256 entrées, 8 Mo de JSON |

Pire cas en octets bruts : 2 gros fichiers et 6 appels ordinaires, soit environ 104 Mo
avant décodage ; les objets Python décodés pèsent plusieurs fois cette taille. Ce pire cas
théorique n'a pas été éprouvé. Mesure faite : conteneur limité à 512 Mo, cinq appels réels
simultanés dont trois listes de modalités, pic à 144 Mo, pas d'arrêt pour mémoire. La
mémoire réellement offerte par Render reste à vérifier au lot L5.
