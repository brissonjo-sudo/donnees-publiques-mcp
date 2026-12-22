# Données personnelles

- **Aucune conservation persistante** : rien n'est écrit sur disque ni en base.
- **Cache en mémoire** : les réponses des sources et les adresses de requête qui leur
  servent de clé (elles contiennent le SIREN, le SIRET, la dénomination ou le code de
  commune saisi) restent en mémoire 24 heures pour les communes et statistiques, 1 heure
  pour les entreprises, puis sont périmées. L'éviction a lieu à la lecture suivante, au
  dépassement du plafond (256 entrées, 8 Mo) ou au redémarrage.
- **Aucun compte, aucune clé, aucun identifiant d'utilisateur.**
- **Journaux** : hôte, chemin, code d'erreur et pseudonyme salé de la requête. Jamais de
  SIREN ni de SIRET en clair, jamais de réponse.
- **Hébergeur** : Render, région de Francfort. Il journalise de son côté les connexions
  (adresse IP, date).
- **Destinataires** : la saisie (nom de commune, SIREN, SIRET, dénomination) est
  transmise à l'API publique correspondante (Etalab, DINUM ou Insee).
- **Personnes physiques** : un entrepreneur individuel est une personne physique. La
  réponse porte alors `personne_physique: true` et demande un cadrage par le délégué à la
  protection des données avant toute réutilisation. Les dirigeants ne sont pas demandés à
  la source. Les informations masquées (diffusion partielle) ne sont pas reconstituées.
