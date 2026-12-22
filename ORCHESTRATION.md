# Orchestration

Source : passation du 21/12/2026. Communiquer en français, sans tiret cadratin,
références juridiques en toutes lettres.

## Rituel d'ensemble

| Lot | Parallélisable | Modèle | Isolation |
|---|---|---|---|
| L0 Vérifications préalables | Oui, 4 sondes indépendantes | Haiku (lecture de doc, appels de test) | Aucune écriture |
| L1 Socle serveur | Non (fonde la suite) | Sonnet | Branche `feat/socle` |
| L2 Outils | Oui, un sous-agent par outil après L1 | Sonnet | Un worktree par outil |
| L3 Garde-fous transverses | Après L2 | Sonnet | Branche `feat/garde-fous` |
| L4 Tests et CI | En parallèle de L3 | Sonnet | Worktree dédié |
| L5 Déploiement | Non | Sonnet, validation Jo | Aucune |
| L6 Intégration plugin et skills | Non, dépend de L5 | Opus pour l'ADR et les consignes, Sonnet pour la mécanique | Un worktree par dépôt |
| Relecture finale | Non | Opus, agent neuf | Lecture seule |

Vault Obsidian et Graphify à mettre à jour à la fin de L1 et de L6.

## Journal

### L0, 21/12/2026

- Parallélisation : les sondes geo, entreprises et Melodi ne se lisent pas entre elles,
  lancées ensemble. La sonde `decp-mcp` (21 Ko) est faite par la session principale.
- Modèle : Haiku pour les trois sondes API, avec preuves brutes exigées.
- Isolation : chaque sonde écrit un seul fichier dans le dossier temporaire de session.
- Écart : la session principale tourne sur Sonnet, la relecture de L0 est confiée à un
  agent Opus.
- Retour des sondes : la sonde entreprises avait observé une date de fermeture nulle et
  n'avait pas testé la diffusion partielle, la sonde geo déduisait le millésime. Points
  recontrôlés par la session principale, qui a trouvé la coexistence des millésimes 2023
  et 2025.
- Livrable : `docs/adr/0001-sources.md`. Rien n'est commité ni poussé.
- Relecture Opus : deux points bloquants (géographie et millésime, population totale)
  et six corrections, intégrés après contrôle de l'article R. 2151-2 du code général des
  collectivités territoriales sur Légifrance.
- L0 terminé côté vérifications. L1 attend les arbitrages de Jo.

### L1 à L4, 21/12/2026

- Écart au rituel : lots écrits par la session principale (Sonnet), sans sous-agent ni
  worktree. Les outils partagent le client Melodi et les constats du lot L0 : les
  transmettre à trois sous-agents coûtait plus que les écrire. L2 et L3 sont réunis (même
  module de transport).
- Relecture Opus par un agent neuf : deux remarques bloquantes (population 2025 rendue
  sans son entrée en vigueur par `statistique_locale`, mémoire épuisable par un appelant
  anonyme), quatre « à corriger » et des mineurs, corrigés sur `fix/relecture`.
- GitHub Actions ne démarre pas (facturation du compte) : vérifications rejouées en local
  sous Python 3.13, image Docker non construite.
- Contre-relecture par le même agent : plus rien de bloquant. Trois points restants
  corrigés (résultat Melodi tronqué sans page annoncée, file unique des gros fichiers,
  commune absente du fichier authentifié). 49 tests verts, sonde locale correcte.
- Graphe de code et vault Obsidian générés en local (`graphify-out/`, non versionné).
- Image Docker construite et essayée le 21/12/2026 : conteneur sain, utilisateur non
  privilégié, sonde des trois outils correcte, 49 tests verts dans l'image (Python 3.15,
  sans réseau). L'intégration continue est passée de Python 3.12 à 3.15, la version de l'image.

### Commentaires de PR, 21/12/2026 (plan approuvé)

- Corrections écrites par la session principale, en séquentiel (fichiers partagés).
- Relecture Opus par un agent neuf sur `main..fix/relecture` : rien de bloquant ; trois
  points à corriger (pire cas mémoire sous-estimé, réserve sur le décret absente de la
  réponse, bloc `source` ne citant qu'une origine), corrigés, ainsi que deux mineurs.
  Restent tels quels, documentés : jeton gardé pendant les reprises, plafond global non
  éprouvé avec de vrais fils d'exécution par les tests, communes de Saint-Barthélemy,
  Saint-Martin et Saint-Pierre-et-Miquelon rendues « recalculée, non authentifiée ».

### L5, déploiement, 22/12/2026

- Session principale, en séquentiel, sans sous-agent : opérations dans le tableau de bord.
- Service créé par Blueprint depuis `fix/relecture` (commit `f5f50e9`), offre gratuite.
- Sonde correcte sur les trois outils en ligne ; bascule du 02/01/2027 rejouée en local avec
  les vraies sources ; aucune ligne applicative dans les journaux Render.
- Reste avant le lot L6 : relecture par un agent neuf de `470d20d..HEAD`, non relu.

### L6, 22/12/2026

- Parallélisation : relecture du serveur par un agent neuf (Opus) pendant l'écriture des
  consignes ; délais de connexion des clients cherchés par un second agent. Le reste en
  séquentiel, dans la session principale : l'ADR, les manifestes et les consignes se citent.
- Isolation : un clone par dépôt dans le dossier temporaire, une branche par dépôt.
- Relecture de `470d20d..fd17c9e` : rien de bloquant. Huit points corrigés dans `cf06879`,
  dont la perte des données quand la source Insee est en retard. Contrôle par simulation
  des 35 014 communes à cinq dates : aucune réponse vide. Défaut trouvé ensuite : la phrase
  DGF imposée était raccourcie (326 communes à la date du jour) ; corrigé.
- Plugin : 708 tests verts (barrière exclue), `check_sync.py` conforme.
- Relecture finale par un agent neuf (Opus) sur le serveur, les PR du plugin et les quatre
  consignes : rien de bloquant. Corrigés ensuite : recherche par nom vidée par une unité à
  diffusion partielle, réserves coupées, durée en mémoire et ADR du plugin. 67 tests verts ;
  ces dernières corrections sont contrôlées par simulation, pas par une nouvelle relecture.
- Réveil du service mesuré une fois : 28,7 s, puis 0,1 s.
