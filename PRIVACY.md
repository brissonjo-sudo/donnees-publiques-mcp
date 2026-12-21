# Données personnelles

- **Aucune conservation.** Les réponses des sources sont gardées en mémoire (24 heures
  pour les communes et statistiques, 1 heure pour les entreprises), jamais sur disque.
  Un redémarrage les efface.
- **Aucun compte, aucune clé, aucun identifiant d'utilisateur.**
- **Journaux** : hôte, chemin, code d'erreur et pseudonyme salé de la requête. Jamais de
  SIREN ni de SIRET en clair, jamais de réponse. L'hébergeur journalise de son côté les
  connexions (adresse IP, date).
- **Destinataires** : la saisie (nom de commune, SIREN, SIRET, dénomination) est
  transmise à l'API publique correspondante (Etalab, DINUM ou Insee).
- **Personnes physiques** : un entrepreneur individuel est une personne physique. La
  réponse porte alors `personne_physique: true` et demande un cadrage par le délégué à la
  protection des données avant toute réutilisation. Les dirigeants ne sont pas demandés à
  la source. Les informations masquées (diffusion partielle) ne sont pas reconstituées.
