# Historique

## Non publié

- Millésime 2025 : décret n° 2026-1319 du 28 décembre 2026 inscrit, valeurs non comparées au
  texte. À partir du 1er janvier 2027, `commune` et `statistique_locale` n'annoncent plus un
  décret non vérifié. **Change le
  serveur : redéploiement nécessaire.**
- Fichier de secours `populations_2025.csv` (Insee, 34 900 lignes) : si Melodi annonce encore
  2023 après le 1er janvier 2027, `commune` rend les populations municipale et totale 2025.
- `commune` : une panne de la série historique ne fait plus échouer la réponse tirée du
  fichier. En cas de panne ou de série sans valeur, le périmètre actuel est dit non vérifié.
- `statistique_locale` : aucun décret annoncé quand l'extrait mêle plusieurs millésimes.
- Réserves sur les populations (non authentifiée, périmètre modifié, source en retard, entrée
  en vigueur, décret non vérifié) : toujours rendues en entier par `commune` et
  `statistique_locale`. Une fiche `commune` trop longue perd d'abord ses codes postaux et sa
  région, avec une alerte qui le dit. **Change le serveur : redéploiement nécessaire.**
- Sonde : contrôle de la date d'interrogation pour les trois outils, des indicateurs et des
  réserves pour `entreprise`. Une réserve incomplète, une réponse `entreprise` raccourcie ou
  des alertes hors contrat sont refusées. Aucun changement du serveur.

## [0.1.0] - déployée sur Render le 22/12/2026

- Outils `commune`, `entreprise`, `statistique_locale`.
- Populations municipale et totale datées (millésime en vigueur et dernier publié).
- Garde-fous : liste fermée d'hôtes, cache en mémoire, plafond par source, journaux sans
  numéro Sirene.
- Tests hors réseau, intégration continue et sonde fonctionnelle.
- Corrections de la relecture du 21/12/2026 : entrée en vigueur signalée par
  `statistique_locale`, mémoire bornée, plafond de 1 500 caractères garanti, homonymes
  exacts complets, changement de périmètre détecté, établissement fermé signalé.
- Corrections après les commentaires de PR : origine et authentification de chaque
  population, plafond global de mémoire, raccourcissements signalés, sonde sur les champs,
  dépendances figées, notice MIT et fichier des populations reproductible.
- Corrections de la relecture du 22/12/2026, déployées le jour même : données gardées quand la source
  Insee est en retard, millésime en vigueur nommé quand la population est recalculée,
  cessation à venir signalée, alertes imposées (population DGF, personne physique) jamais
  raccourcies, recherche par nom qui ne se vide plus en présence d'une unité à diffusion
  partielle, `personne_physique` réservé à la catégorie 1000 ou à une catégorie masquée.
- Diffusion partielle : indicateur `diffusion_partielle` et cadrage `dpo-ct` dans l'alerte.
  Déploiement Render manuel.
