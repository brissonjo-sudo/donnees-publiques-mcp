# Décisions

## 21/12/2026, reprises de la passation (Jo, ne pas rediscuter)

1. **Option C** : l'accès aux données INSEE passe par des outils MCP qui renvoient une
   sortie déjà normalisée et compacte. Pas d'appels HTTP dans les skills, pas de
   sous-agent.
2. **Serveur séparé, sans authentification, en lecture seule** (ADR 0043 de
   `collectivite-territoriale`). Le pont `droit-francais-pont` n'est pas modifié.
3. **Sources sans clé uniquement**. La base Sirene complète est hors périmètre.
4. Le serveur **fournit des données, pas des règles** : un seuil, une obligation ou un
   délai se vérifie par `recherche-juridique` sur Légifrance.

## 21/12/2026, arbitrages de Jo après le lot L0

5. `commune` renvoie les populations municipale et totale, millésime en vigueur et
   dernier publié, datées (motif : deux millésimes coexistent, et l'article R. 2151-2 du
   code général des collectivités territoriales retient la population totale).
6. Les outils DECP de `decp-mcp` seront repris dans ce dépôt ; archivage seulement alors.
7. Hébergement sur Render (et non Scaleway).
8. Diffusion partielle : fixture construite d'après la spécification, avec alerte.
