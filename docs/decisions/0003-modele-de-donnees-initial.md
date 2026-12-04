# 0003 — Modèle de données initial, compte utilisateur et chiffrement des champs protégés

| Statut | Date | Auteur |
| --- | --- | --- |
| Proposée | 04/12/2026 | Lead dev |

## Contexte

Chaque app numérote ses migrations dans l'ordre. Si plusieurs développeurs créent des tables en parallèle dans la même app, leurs migrations entrent en conflit (CONVENTIONS.md, « Migrations à plusieurs »). Les conventions demandent donc de créer les modèles principaux du MCD en une fois, avant le développement des fonctionnalités.

Plusieurs choix n'étaient pas encore faits :

- le modèle utilisateur, qui doit être fixé avant la première migration ;
- l'emplacement du « module commun » cité par les conventions (champs chiffrés, empreintes) ;
- l'algorithme de chiffrement des champs protégés ;
- l'arrivée de django-rules et de django-simple-history, que la décision 0001 reportait « au premier modèle concerné ».

La référence est le **MLD v10** (38 tables), relu lors du CR du 27/11 sur les spécifications Fiche personne (F1.3) et Authentification (F1.1).

## Décision

| Sujet | Choix | Justification |
| --- | --- | --- |
| Modèle utilisateur | `people.Person` (`AUTH_USER_MODEL`), basé sur `AbstractBaseUser`, sans `PermissionsMixin` | Le MLD v10 fusionne le compte de connexion dans `personne`. Les droits passent par les tables `role`, `permission` et `droit_accorde`, pas par les groupes et permissions de Django. |
| Identifiant de connexion | `email_hash` : empreinte HMAC de l'e-mail normalisé, unique | L'e-mail est chiffré, donc impossible à rechercher. La connexion retrouve la personne par son empreinte. |
| Module commun | Paquet `backend/shared/` : `crypto.py` (chiffrement, empreintes, normalisation) et `fields.py` (types de champs) | Ce n'est pas une app Django : pas de modèle, pas de migration. Il ne contient que ce que plusieurs apps doivent partager à l'identique. Ce n'est pas un fourre-tout `core` ou `common`. |
| Chiffrement | AES-256-GCM (bibliothèque `cryptography`), nonce aléatoire par valeur, format `v1:<base64>` | Algorithme retenu par le MLD v10. GCM détecte toute altération. Le préfixe de version permettra un changement de clé. |
| Empreintes | HMAC-SHA256 avec une clé **distincte** de celle du chiffrement | Imposé par le MLD v10. Les réglages de production refusent deux clés identiques. |
| Clés | `DJANGO_FIELD_ENCRYPTION_KEY` et `DJANGO_FIELD_HMAC_KEY`, phrases secrètes ramenées à 32 octets par SHA-256 | Même forme que `DJANGO_SECRET_KEY`. La production refuse les valeurs « change-me ». |
| Recherche sur un champ chiffré | Refusée (`FieldError`), sauf `isnull` | Un filtre sur une valeur chiffrée ne trouverait jamais rien : mieux vaut une erreur qu'une liste vide silencieuse. |
| Recherche de doublons | `last_name` et `first_name` **en clair**, index GIN trigramme (`pg_trgm`) | Choix du MLD v10. L'extension est créée par la première migration de `people`, ajoutée à la main. |
| Historique | django-simple-history sur `Person`, champs chiffrés, empreintes et mot de passe exclus | Note « journal » du MLD v10. |
| Droits | django-rules installé, `rules.py` de chaque app chargé automatiquement | Remplace le report prévu par la décision 0001. |
| Tables d'association | Clé technique `id` et contrainte d'unicité sur le couple | Plus simple pour l'admin, DRF et les factories qu'une clé primaire composite. Le MLD est respecté par la contrainte. |
| Noms | Tables et champs en anglais (CONVENTIONS.md), `verbose_name` en français | Correspondance avec le MLD donnée ci-dessous. |

### Répartition des tables

| App | Tables du MLD (nom du modèle) |
| --- | --- |
| `people` | personne (`Person`), type_personne (`PersonType`), categorisation (`Categorization`), tag (`Tag`), etiquetage_personne (`PersonTag`), representation_legale (`LegalRepresentation`) |
| `accounts` | role (`Role`), permission (`Permission`), role_permission (`RolePermission`), detention_role (`RoleAssignment`), droit_accorde (`GrantedPermission`) |
| `projects` | projet (`Project`), type_projet (`ProjectType`), projet_collectif (`CollectiveProject`), projet_individuel (`IndividualProject`), etape (`Step`), role_projet (`ProjectRole`), participation (`Participation`), invitation (`Invitation`), etiquetage_projet (`ProjectTag`) |
| `committees` | commission (`Committee`), appartenance_commission (`CommitteeMembership`), note_commission (`CommitteeNote`) |
| `expenses` | categorie_depense (`ExpenseCategory`), depense (`Expense`) |
| `documents` | document (`Document`) |
| `memberships` | recette (`Income`), import_helloasso (`HelloAssoImport`) |
| `communication` | modele (`MessageTemplate`), envoi (`Message`), reception (`Delivery`), publication (`Publication`), illustration (`Illustration`) |
| `notifications` | type_alerte (`AlertType`), alerte (`Alert`), abonnement_alerte (`AlertSubscription`), destination_alerte (`AlertRecipientRole`) |
| `gdpr` | journal (`AuditLog`) |

## Alternatives écartées

- **`accounts.User` séparé de `Person`** : contredit le MLD v10, qui fusionne le compte dans la personne.
- **Bibliothèque de champs chiffrés tierce** (django-fernet-fields, django-cryptography…) : peu maintenues, Fernet (AES-128-CBC) au lieu d'AES-256-GCM, et pas d'empreinte de recherche.
- **Chiffrement par PostgreSQL (pgcrypto)** : la clé circulerait dans les requêtes SQL et pourrait apparaître dans les journaux de la base.
- **Clé primaire composite** (Django 5.2) : pas de clé étrangère possible vers ces tables, prise en charge partielle par l'admin et DRF.

## Conséquences

- **Écart avec CONVENTIONS.md §4** : les conventions rangent le nom et le prénom parmi les champs protégés à chiffrer. Le MLD v10 les garde en clair pour la recherche de doublons. Les conventions sont à mettre à jour si le MOE valide ce choix.
- **Bases locales à recréer** : le changement de modèle utilisateur ne s'applique pas sur une base déjà migrée. Chacun repart d'une base vide : `docker compose -f infra/docker-compose.dev.yml down -v`.
- **Nouvelles variables** dans `.env` : `DJANGO_FIELD_ENCRYPTION_KEY` et `DJANGO_FIELD_HMAC_KEY` (voir `.env.example`). Hors développement, ces clés se sauvegardent : perdre la clé de chiffrement rend les données protégées illisibles.
- **Changement de clé** : non outillé pour l'instant. Changer la clé HMAC demande de recalculer `email_hash` et `uniqueness_key` (note du MLD v10). Changer la clé de chiffrement demande de rechiffrer les colonnes.
- **Admin Django fermé** : `Person.is_staff` vaut toujours faux tant que l'accès à l'admin n'est pas rattaché à un rôle. `createsuperuser` n'est pas disponible.
- **`TrigramExtension` ajoutée à la main** dans `people/migrations/0001_initial.py` : un `make redo-migrations` sur cette branche la ferait disparaître. Elle est à remettre si la migration est régénérée avant la fusion.
- **Valeurs des champs de statut, de canal ou de nature** (`status`, `channel`, `nature`…) : texte libre pour l'instant, sauf `Participation.status` (inscrit, en attente, retiré), donné par le MCD. Les autres `TextChoices` arriveront avec les fonctionnalités, quand les valeurs seront connues.
- **Clés étrangères** : obligatoires ou facultatives selon les cardinalités du MCD v7 (1,1 obligatoire, 0,1 facultative). Une clé obligatoire vers une personne est en `PROTECT` : une personne s'anonymise plutôt que de se supprimer. Les tables liées à l'enfant sont en `CASCADE` (note « Décès » du MCD).
- **Contraintes du MCD reprises en base** : un document a exactement un propriétaire (projet, personne, commission ou dépense) ; une édition de projet collectif a au plus une édition suivante ; une invitation vise un projet collectif.
- **Règles du MCD laissées aux services** : un projet individuel n'a qu'un participant de rôle enfant (le MCD prévoit un trigger) ; une personne a au moins une catégorisation ; un envoi a au moins un destinataire ; un identifiant n'est attribué qu'à une personne qui a un rôle.
