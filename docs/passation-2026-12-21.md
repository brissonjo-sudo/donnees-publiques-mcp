# Passation Claude Code : serveur MCP « données publiques » (INSEE, découpage administratif, entreprises)

Date : 21/12/2026. Commanditaire : Jo (brissonjo-sudo).
Dépôt à créer : **`brissonjo-sudo/donnees-publiques-mcp`** (privé au départ).
Dépôts touchés ensuite : `collectivite-territoriale`, puis les dépôts sources des skills
(`DCP-fpt`, `DirFi-fpt`, `Drh-fpt`, `Dpm-fpt`).

Communiquer en français. Pas de tiret cadratin dans les textes rédigés. Références
juridiques écrites en toutes lettres.

---

## 0. Décisions déjà prises (ne pas rediscuter)

1. **Option C retenue (Jo, 21/12/2026)** : l'accès aux données INSEE passe par des
   **outils MCP qui renvoient une sortie déjà normalisée et compacte**. Pas d'appels HTTP
   écrits dans chaque skill, pas de sous-agent (format propre à Claude Code, alors que le
   plugin vise aussi Codex et Antigravity).
2. **Serveur séparé, sans authentification, en lecture seule**, conformément à
   l'ADR 0043 du dépôt `collectivite-territoriale` (DECP). Le pont
   `droit-francais-pont` n'est **pas** modifié : OAuth imposé pour des données
   publiques et pont « droit » en migration (motifs de l'ADR 0043, point 4).
3. **Sources sans clé uniquement** dans cette version. La base Sirene complète (clé
   privée Insee, quota de 30 requêtes par minute, mots de passe à renouveler tous les
   90 jours) est **hors périmètre** : un serveur sans compte ne peut pas porter des
   clés par utilisateur, et une clé d'exploitant serait partagée par tous.
4. Le serveur **fournit des données, pas des règles** (principe de primarité de
   l'ADR 0043). Un seuil, une obligation ou un délai se vérifie toujours par
   `recherche-juridique` sur Légifrance.

## 1. Rituel avant planification (obligatoire)

Avant de découper le travail, vérifier et écrire en tête du plan :

| Lot | Parallélisable | Modèle | Isolation |
|---|---|---|---|
| L0 Vérifications préalables | Oui, 4 sondes indépendantes | Haiku (lecture de doc, appels de test) | Aucune écriture |
| L1 Socle serveur | Non (fonde la suite) | Sonnet | Branche `feat/socle` |
| L2 Outils | Oui, un sous-agent par outil après L1 | Sonnet | Un worktree par outil |
| L3 Garde-fous transverses | Après L2 | Sonnet | Branche `feat/garde-fous` |
| L4 Tests et CI | En parallèle de L3 | Sonnet | Worktree dédié |
| L5 Déploiement | Non | Sonnet, validation Jo | Aucune |
| L6 Intégration plugin et skills | Non, dépend de L5 | Opus pour l'ADR et les consignes de skills, Sonnet pour la mécanique | Un worktree par dépôt |
| Relecture finale | Non | Opus, agent neuf n'ayant pas vu le code | Lecture seule |

Mettre à jour le vault Obsidian et Graphify (index du nouveau dépôt) à la fin de L1 et
de L6.

## 2. Lot L0 : vérifications préalables (aucun code)

Consigner chaque résultat, avec date et URL, dans `docs/adr/0001-sources.md` du
nouveau dépôt. Si une vérification échoue, s'arrêter et demander à Jo.

1. **Dépôt `decp-mcp`** (privé, existant) : lire son état. S'il est vide ou embryonnaire,
   proposer à Jo de l'archiver et d'héberger les outils DECP dans `donnees-publiques-mcp`
   (un seul serveur open data, une seule entrée MCP dans le plugin). **Ne rien archiver
   ni déplacer sans accord écrit de Jo.**
2. **API Découpage administratif** (`geo.api.gouv.fr/communes`) : confirmer l'accès sans
   clé, les champs (`code`, `nom`, `siren`, `codeEpci`, `epci`, `codeDepartement`,
   `codeRegion`, `population`, `codesPostaux`, `surface`), et surtout **la source et le
   millésime de `population`** (FAQ, jeu de données lié). Relever les limites de débit.
3. **API Recherche d'entreprises** (`recherche-entreprises.api.gouv.fr`) : accès sans
   clé, limite de débit exacte, champs utiles (état administratif, date de cessation,
   catégorie juridique, tranche d'effectif, siège, établissements), recherche par SIREN
   et par SIRET, et ce qui est masqué pour les unités à diffusion partielle.
4. **API Melodi** (Insee) : déterminer le mode d'accès réel (sans clé, clé publique ou
   clé privée) par un appel de test. Si une clé privée est exigée, sortir Melodi du
   périmètre et le noter.

## 3. Lot L1 : socle du serveur

Reprendre les choix éprouvés de `droit-francais-skill/mcp_server` et
`skill/scripts/droit_francais/transport.py`, sans dépendre de ce dépôt (copie
adaptée, provenance citée en en-tête de fichier) :

- Python, SDK `mcp` **figé** à la même version que `droit-francais-skill`
  (`requirements-mcp.txt`), transport `streamable-http`, route `/health`.
- `catalog.py` : tuple `TOOL_NAMES`, source unique des noms d'outils, avec un test de
  protocole qui le compare aux outils réellement enregistrés.
- Transport HTTP en bibliothèque standard (`urllib`) : reprise bornée (au plus deux
  reprises sur 429 ou 5xx, respect de `Retry-After`), message public stable, détail
  réservé au journal.
- Annotations `READ_ONLY` sur tous les outils.
- Structure : `mcp_server/server.py` (enregistrement), `mcp_server/sources/` (un module
  par source amont : `geo.py`, `entreprises.py`, `melodi.py`, plus tard `decp.py`),
  `mcp_server/contrat.py` (construction de la sortie normalisée).
- Licence EUPL 1.2 (fichiers `LICENSE`, `LICENCE.fr.txt`), `README.md`, `SECURITY.md`,
  `PRIVACY.md`, `CHANGELOG.md`, `Dockerfile`.
- `main` protégée dès la création, toute modification par PR avec la vérification
  `checks`.

## 4. Lot L2 : outils

Noms et descriptions en français. **Les règles d'usage vivent dans la description de
l'outil** : c'est elle que lisent tous les skills, ce qui évite de les répéter.

### 4.1 Contrat de sortie commun

Chaque réponse, quel que soit l'outil :

```json
{
  "donnees": { "...": "champs propres à l'outil" },
  "source": { "producteur": "Insee", "service": "API Découpage administratif",
              "url": "https://...", "licence": "Licence Ouverte 2.0" },
  "millesime": "2023",
  "interroge_le": "2026-12-21T16:00:00+01:00",
  "alertes": ["..."],
  "personne_physique": false
}
```

- `millesime` : `null` si la source ne le donne pas, avec une alerte explicite. Ne
  jamais l'inventer ni le déduire de la date du jour.
- `alertes` : phrases courtes et actionnables (donnée absente, diffusion partielle,
  quota amont atteint, population à ne pas confondre avec la population DGF, etc.).
- Taille : viser moins de 1 500 caractères par réponse. Pas de JSON amont brut.

### 4.2 `commune`

- Entrée : code INSEE (5 caractères) **ou** nom plus département.
- Plusieurs homonymes : renvoyer la liste courte (code, nom, département) et
  demander de préciser, sans choisir.
- Sortie : code, nom, SIREN de la commune, EPCI (code et nom), département, région,
  population municipale avec millésime, codes postaux.
- Alerte permanente dans la description et dans `alertes` : « Population municipale
  Insee. La population DGF, utilisée pour les dotations, est publiée par la DGCL et
  diffère : ne pas les confondre. »

### 4.3 `entreprise`

- Entrée : SIREN (9 chiffres) ou SIRET (14 chiffres), contrôle de format et de clé de
  Luhn avant tout appel. Recherche par dénomination admise, limitée à 5 résultats.
- Sortie : dénomination, état administratif (actif ou cessé), date de cessation,
  catégorie juridique (code et libellé), tranche d'effectif, adresse du siège,
  établissement demandé (état, adresse).
- `personne_physique: true` si la catégorie juridique est 1000 (entrepreneur
  individuel). Alerte : « Personne physique : traitement de données personnelles,
  cadrer avec dpo-ct avant réutilisation. »
- Unité à diffusion partielle : renvoyer ce qui est diffusé, signaler le masquage,
  ne jamais tenter de le contourner.
- La description précise que l'outil **ne qualifie pas** la capacité d'un candidat ni
  la régularité d'une candidature : c'est le rôle de dcp-fpt.

### 4.4 `statistique_locale` (seulement si L0 a confirmé Melodi sans clé privée)

- Entrée : identifiant de jeu de données, code géographique, filtres.
- Deux temps : un outil ou un mode `catalogue` qui liste les jeux pertinents (titre,
  identifiant, période couverte), puis l'interrogation ciblée.
- Sortie : valeurs filtrées uniquement, avec unité, période et libellés des
  modalités.

### 4.5 DECP (lot ultérieur, hors de cette passation)

Si Jo valide le regroupement (L0, point 1), les outils DECP de l'ADR 0043 entrent dans
ce serveur dans un lot suivant, avec leurs propres contraintes (jeux valides et exclus,
jamais conclure « non publié »).

## 5. Lot L3 : garde-fous transverses

- **Liste fermée des hôtes** appelés (allowlist dans la configuration), refus de tout
  autre hôte.
- **Cache** en mémoire par clé de requête : 24 h pour `commune` et
  `statistique_locale`, 1 h pour `entreprise`. Le cache n'est jamais écrit sur disque.
- **Plafonds** : limiteur par source, calé sur les limites relevées en L0 avec une
  marge. Sur un 429 amont, message clair (« quota de la source atteint, réessayer dans
  N minutes ») et aucune nouvelle tentative au-delà de la reprise bornée.
- **Journaux** : jamais de SIREN ou SIRET de personne physique en clair (pseudonyme
  haché et salé, comme `_pseudonym` dans `droit-francais-skill`). Pas de journalisation
  des réponses.
- **Aucune donnée conservée** hors cache mémoire. Le dire dans `PRIVACY.md`.
- Mention « Source : Insee » (et producteur de chaque API) dans chaque réponse, au titre
  de la Licence Ouverte.

## 6. Lot L4 : tests et CI

- Tests unitaires hors réseau sur des **fixtures enregistrées** (réponses amont
  anonymisées) : normalisation, homonymes, SIRET invalide, entreprise cessée,
  entrepreneur individuel, diffusion partielle, 429, millésime absent.
- Test de protocole stdio : accord entre `TOOL_NAMES` et les outils enregistrés,
  présence des annotations `READ_ONLY`, taille maximale des réponses.
- Workflow `ci.yml` (vérification `checks`), et une sonde fonctionnelle planifiée sur le
  service déployé, sur le modèle de `sonde-fonctionnelle.yml`.

## 7. Lot L5 : déploiement

- Render, comme les autres services de Jo, avec `/health`. Le serveur ne détient aucun
  secret d'API dans cette version.
- **Point d'attention** : en offre gratuite, le service se met en veille ; le premier
  appel après inactivité est lent. Le signaler dans le README et dans la description
  d'outil si nécessaire.
- Mise en ligne **après accord de Jo**. Ne pas rendre le dépôt public sans son accord.

## 8. Lot L6 : intégration au plugin et aux skills

Respecter les règles du dépôt `collectivite-territoriale` : lire `AGENTS.md`
(contrôle Ponytail préalable), les skills sont des **copies figées** selon
`upstream.json`, et une consigne d'usage se modifie **à la source**, sans surcouche
(ADR 0029).

1. **ADR 0044** dans `collectivite-territoriale` : « Données publiques INSEE par un
   serveur MCP séparé ». Référencer l'ADR 0043 et cette passation.
2. **Manifestes MCP** : ajouter une seconde entrée, sans `oauth` :
   - `.mcp.json` (Claude Code, Codex) : `"donnees-publiques": { "type": "http", "url": "https://<service>.onrender.com/mcp" }`
   - `mcp_config.json` (Antigravity) : `"donnees-publiques": { "serverUrl": "https://<service>.onrender.com/mcp" }`
   L'entrée `droit-francais` reste inchangée.
3. **Consignes dans les dépôts sources**, 3 à 6 lignes chacune, sous forme d'un bloc de
   bascule homogène avec les blocs `BASCULE recherche-juridique` existants :
   - `DCP-fpt` : `entreprise` pour l'état d'un candidat, d'un titulaire ou d'un
     sous-traitant ; jamais de conclusion sur la capacité à partir de ce seul outil.
   - `DirFi-fpt` : `commune` pour la population municipale et le rattachement EPCI ;
     rappel population DGF publiée par la DGCL.
   - `Drh-fpt` : `commune` pour situer la strate démographique ; le seuil applicable se
     vérifie par `recherche-juridique`.
   - `Dpm-fpt` : `commune` et `statistique_locale` pour le contexte d'un diagnostic
     local ; les chiffres de délinquance relèvent du SSMSI, pas de ce serveur.
   - Règle commune : citer le millésime et la date d'interrogation, et si
     `personne_physique` vaut `true`, appliquer le cadrage dpo-ct.
4. **Synchronisation** : nouvelles versions des skills sources, mise à jour
   d'`upstream.json` par les scripts existants, puis version suivante du plugin (numéro
   fixé par Jo). Les trois manifestes (`.claude-plugin/plugin.json`,
   `.codex-plugin/plugin.json`, `plugin.json`) passent ensemble.
5. **Mesure** : la modification de `.mcp.json` change l'empreinte de configuration, donc
   **cycle complet obligatoire**. Proposer à Jo l'ajout de cas au contrat : un SIRET
   cessé, une demande de population pour la DGF, un entrepreneur individuel, une
   commune homonyme. Ne pas modifier le contrat v4 sans son accord.
6. **Documentation** : README (section « Données publiques », aucune action requise de
   l'utilisateur), `PRIVACY.md`, CHANGELOG.

## 9. Critères d'acceptation

- Un utilisateur du plugin, déjà installé, obtient les nouveaux outils **sans clé, sans
  compte et sans manipulation** au redémarrage de son client.
- « Population de Saint-Ouen-sur-Seine » renvoie la population municipale, le
  millésime, la source, et l'alerte DGF.
- « Vérifie ce SIRET » sur une entreprise cessée renvoie l'état et la date de
  cessation ; sur un entrepreneur individuel, `personne_physique: true` et l'alerte
  dpo-ct.
- Aucune réponse au-delà de la taille plafond ; aucun JSON amont brut.
- Un 429 amont produit un message clair, sans boucle de reprises.
- Tests et `checks` verts ; relecture finale par un agent neuf sans remarque bloquante.

## 10. STOP : décisions réservées à Jo

S'arrêter et demander avant de :

- archiver, renommer ou vider `decp-mcp` ;
- rendre un dépôt public ou déployer en production ;
- ajouter une source à clé privée (Sirene complète, Melodi si clé privée) ;
- modifier le contrat de mesure v4 ou fixer le numéro de version du plugin ;
- publier les nouvelles versions des skills sources.
