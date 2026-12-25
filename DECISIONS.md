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
8. Diffusion partielle : fixture construite d'après la spécification, avec alerte. Un cas
   réel (société civile) a été observé le 22/12/2026 : l'alerte de masquage suffit,
   `personne_physique` suit la catégorie 1000, comme le demande la passation.

## 21/12/2026, corrections après les commentaires de PR (plan approuvé par Jo)

9. Une date d'entrée en vigueur ne vaut pas authentification. Si le décret d'un millésime
   en vigueur n'est pas vérifié, la réponse garde le millésime, porte
   `authentification: null` et le signale.
10. Lot L6 : la passation réserve l'ADR 0044, mais 0044 et 0045 sont pris par des PR
    ouvertes de `collectivite-territoriale` (52 et 53). Prendre le numéro libre suivant
    (0047 au 22/12/2026 : 0046 est pris aussi).
11. Lot L6 : ne pas mêler ce serveur à la version 1.5.5, gelée pour la mesure, sans
    arbitrage de Jo.

## 22/12/2026, déploiement (demandé par Jo)

12. Déployer depuis `fix/relecture` sans attendre la fusion, donc sans `checks` vert. Après la fusion, basculer
    le Blueprint et le service sur `main` avant de supprimer la branche (fusion et bascule
    demandées par Jo le 22/12/2026).

## 22/12/2026, lot L6 (lancé par Jo)

13. Périmètre : s'arrêter aux PR en brouillon. Rien n'est fusionné, étiqueté, mesuré ni
    réépinglé ; versions, contrat v4, PR 52 et 53 et harnais de mesure restent intacts.
14. Consigne des skills en paragraphe « Données publiques », et non en bloc `BASCULE` : ce
    bloc arrête le volet du skill, alors que la donnée doit être exploitée. Écart à la
    passation, à confirmer par Jo dans l'ADR 0047.
15. L'ADR 0047 garde le statut « proposée » : hébergement, cadrage `dpo-ct`, harnais et cas
    de mesure sont à trancher par Jo.
16. Render : déploiement à la main uniquement ; les notes d'exploitation restent hors du
    dépôt (`exploitation.local.md`, non versionné).

## 22/12/2026, publication du dépôt (décidée par Jo)

17. Dépôt public, pour que les vérifications GitHub tournent sans facturation. Audit de
    l'historique, des PR et des commentaires avant publication : aucun secret, aucune donnée
    de la mairie, entreprises de test factices.
18. Diffusion partielle : indicateur distinct `diffusion_partielle`, et alerte imposée qui
    demande le cadrage `dpo-ct`. `personne_physique` reste réservé à la catégorie 1000, ou à
    une catégorie masquée.

## 26/12/2026, réponses longues

19. Une réserve sur un chiffre n'est jamais raccourcie. Pour lui faire de la place, `commune`
    retire d'abord les codes postaux et la région (motif : la région se déduit du département,
    et couper les textes tronquait aussi le statut et le décret des populations).
20. L'ADR du lot L6 passe du numéro 0047 au 0048 : 0047 a été pris par la mesure de la 1.5.5
    dans `collectivite-territoriale`. Les points 10, 14 et 15 désignent cette même ADR.
