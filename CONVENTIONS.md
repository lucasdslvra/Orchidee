# Conventions de code — L'Orchidée

Ce document fixe les règles d'écriture du code et de travail dans le dépôt. Il s'applique à tout le monde, à chaque pull request. Les outils, langages et versions sont décrits dans la **solution technique** ; les règles qualité Q1 à Q16 dans le **plan qualité** ; les choix techniques et leurs raisons dans `docs/decisions/`. Ce fichier ne les répète pas : il dit comment les appliquer au quotidien.

| Version | Date | Auteur | Modification |
| --- | --- | --- | --- |
| 1.0 | 25/11/2026 | Lucas (Lead dev) | Création |
| 1.1 | 26/11/2026 | Lucas (Lead dev) | Alignement sur le socle technique (décision 0001) : nommage des branches, dépendances, configuration, client d'API, tests du front, commandes et CI ; ajout des règles sur les migrations à plusieurs |
| 1.2 | 26/11/2026 | Lucas (Lead dev) | Messages de commit et pull requests en français |
| 1.3 | 26/11/2026 | Lucas (Lead dev) | Flux de livraison : branche `develop`, recette depuis `main`, branches de release, correctif urgent ; mode de fusion selon la cible ; workflow Release |
| 1.4 | 30/11/2026 | Lucas (Lead dev) | Hooks Git (pre-commit) : installation, détection des secrets au commit, au push et dans la CI, interdiction de `--no-verify` ; commandes `make` et job `pre-commit` de la CI ajoutés ; lignes vides rétablies |

**Statut** : brouillon, à relire (Q2) et à valider par le MOE.

---

## 1. Règles communes

- **Code en anglais** : noms de variables, fonctions, classes, fichiers, branches et commentaires.
- **Français pour tout ce qui se lit hors du code** : messages de commit, pull requests, README, guides, textes affichés à l'utilisateur, `verbose_name` de Django.
- Encodage UTF-8, fins de ligne LF, une ligne vide en fin de fichier, indentation en espaces. Le fichier `.editorconfig` à la racine les applique.
- Un commentaire explique **pourquoi**, pas **quoi**. Un code qui a besoin d'un commentaire pour dire ce qu'il fait doit d'abord être renommé ou découpé.
- Pas de code mort ni de code commenté dans une pull request : Git garde l'historique.
- Les `TODO` citent une tâche Coda : `# TODO(T1234): handle cancelled projects`.

Fichier `.editorconfig` à la racine du dépôt :

```ini
root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
indent_style = space
indent_size = 2

[*.py]
indent_size = 4

[Makefile]
indent_style = tab
```

## 2. Organisation du dépôt

Le dépôt est unique (Q6). Il contient les dossiers prévus par la solution technique (§11) :

```
.
├── backend/          API Django : config/ (réglages, routes techniques) et apps/ (une app par module)
├── frontend/         Application React (PWA)
├── infra/            Docker Compose, Caddy, scripts de déploiement et de sauvegarde
├── docs/             Documentation technique et d'exploitation
│   └── decisions/    Décisions techniques numérotées (0001-socle-technique.md…)
├── .github/          Intégration continue, modèle de pull request, CODEOWNERS
├── .env.example      Variables d'environnement attendues, sans valeur réelle
├── .nvmrc            Version de Node
├── Makefile          Commandes communes
└── CONVENTIONS.md
```

Les modules de la solution technique (§4) deviennent des apps Django et des dossiers du front, **nommés en anglais** :

| Module (solution technique) | App Django / dossier front |
| --- | --- |
| comptes | `accounts` |
| personnes | `people` |
| projets | `projects` |
| commissions | `committees` |
| frais | `expenses` |
| documents | `documents` |
| adhesions | `memberships` |
| communication | `communication` |
| notifications | `notifications` |
| pilotage | `dashboards` |
| rgpd | `gdpr` |

*Correspondance proposée, à valider par le MOE. Un nouveau module prend un nom en anglais, au pluriel, et s'ajoute à ce tableau.*

- Une route technique qui n'appartient à aucun module, comme `/api/v1/health/`, vit dans `backend/config/`. On ne crée pas d'app `core` ou `common` fourre-tout.
- Tout choix technique structurant (nouvelle bibliothèque, changement d'outil, écart à la solution technique) est consigné dans `docs/decisions/NNNN-titre.md` : le contexte, le choix retenu et les options écartées. Une décision n'est jamais réécrite : si elle change, une nouvelle décision la remplace et le dit.

## 3. Git et GitHub

### Branches

- Trois branches permanentes ou de livraison, sans trigramme :
  - `develop` reçoit le travail terminé et testé ;
  - `main` reçoit `develop` et part en recette ;
  - `release/vX.Y.Z` fige la version validée en recette, puis livrée en production.
- `develop` et `main` sont protégées : aucun push direct, fusion uniquement par pull request relue avec le contrôle `CI OK` au vert (Q6). En local, le hook `no-commit-to-branch` refuse aussi tout commit sur ces deux branches.
- Une branche de travail par tâche, courte (quelques jours au plus), créée depuis `develop` et supprimée après la fusion. Seule exception : le correctif urgent, créé depuis sa branche de release.
- Nom : `<type>/<trigramme>-<description>-T<numéro>`, tout en minuscules sauf le `T` du ticket, mots séparés par des tirets, description en anglais.
- Le trigramme est celui de la personne qui crée la branche (première lettre du prénom et deux premières du nom : Lucas Da Silveira → `lda`). Pour une tâche en binôme, l'autre reprend la branche telle quelle.

Exemples :

```
feature/lda-helloasso-connection-T1234
fix/lda-expense-total-rounding-T1240
docs/lda-deployment-guide-T1251
```

| Préfixe de branche | Type de commit | Usage |
| --- | --- | --- |
| `feature/` | `feat` | Nouvelle fonctionnalité |
| `fix/` | `fix` | Correction d'anomalie |
| `refactor/` | `refactor` | Restructuration sans changement de comportement |
| `test/` | `test` | Ajout ou correction de tests seuls |
| `docs/` | `docs` | Documentation |
| `chore/` | `chore` | Maintenance, dépendances, configuration |
| `ci/` | `ci` | Intégration continue |

*Le préfixe de branche reprend le type du commit, en toutes lettres pour les fonctionnalités.*

### Commits

Format [Conventional Commits](https://www.conventionalcommits.org/fr/), avec la partie du dépôt en portée :

```
<type>(<portée>): <résumé en français, verbe à l'infinitif, sans majuscule ni point final>
```

Le type et la portée restent des mots-clés anglais (`feat`, `fix`… et `back`, `front`…) ; le résumé et le corps du message sont en français, accents compris.

Portées : `back`, `front`, `infra`, `docs`, `ci`. Exemples :

```
feat(back): ajouter les empreintes de début de mot pour la recherche par nom
fix(front): conserver les filtres au retour sur la liste des projets
chore(back): mettre à jour django en 5.2.9
```

Un changement qui casse la compatibilité de l'API ajoute `!` après la portée (`feat(back)!: ...`) et l'explique dans le corps du message.

### Pull requests

- **Titre** au format d'un commit, en français : il devient le message du commit final.
- Description en français.
- Une pull request correspond à une tâche. Au-delà d'environ 400 lignes modifiées (hors fichiers générés, fichiers de verrouillage et migrations), on la découpe.
- L'auteur ne fusionne pas sa pull request sans l'approbation d'une autre personne.
- La description suit le modèle `.github/pull_request_template.md` et contient (plan qualité §09) :
  - le changement et la tâche Coda liée ;
  - les tests réalisés ;
  - l'impact sur la base de données (migration ou non) ;
  - l'impact sur la sécurité et les droits ;
  - une capture pour toute modification visible, **avec des données fictives uniquement**.

Le mode de fusion dépend de la cible :

| Pull request | Mode de fusion |
| --- | --- |
| Branche de travail → `develop` | Squash : un commit par tâche |
| `develop` → `main` | Commit de fusion (merge commit) |
| Correctif urgent → `release/vX.Y.Z` | Squash |
| `release/vX.Y.Z` → `develop`, retour d'un correctif urgent | Commit de fusion (merge commit) |

*Un squash de `develop` vers `main` ferait diverger les deux branches : la pull request suivante afficherait des conflits et des changements déjà livrés.*

- Une fonctionnalité n'est fusionnée sur `develop` que terminée et testée : un correctif de recette part de `develop` et emporte tout ce qui s'y trouve.

### Livraison

Versionnage sémantique, étiquettes `vMAJEUR.MINEUR.CORRECTIF` (ex. `v1.2.0`). Le cycle d'une version :

```
branche de travail ──squash──→ develop ──merge commit──→ main ──vX.Y.Z-rc.N──→ recette
                                  ↑                                     │
                                  └──── recette refusée : correctif ────┤
                                                                        │ recette validée
                                                                        ↓
                                  release/vX.Y.Z (commit de la rc) ──vX.Y.Z──→ production
```

- **Recette** : l'étiquette `vX.Y.Z-rc.N` est posée sur un commit de `main`. Le workflow Release vérifie, construit puis déploie en recette.
- **Recette refusée** : on corrige sur une branche de travail fusionnée dans `develop`, puis `develop` est fusionnée dans `main` et une nouvelle étiquette `vX.Y.Z-rc.N+1` est posée. On ne corrige jamais directement sur `main`.
- **Recette validée** : `release/vX.Y.Z` est créée depuis le commit de la dernière étiquette rc, et l'étiquette `vX.Y.Z` est posée sur ce même commit. Le workflow refuse une étiquette de production qui ne pointe pas sur une rc : la production reçoit exactement ce qui a été recetté.
- Seuls le Lead dev et le MOE posent les étiquettes `v*`. Le déploiement en production attend en plus la validation d'un relecteur de l'environnement GitHub `production`.
- `main` doit toujours pouvoir partir en recette ; la production correspond toujours à la dernière étiquette `vX.Y.Z`.

### Correctif urgent

Quand la production doit être corrigée alors que `develop` contient du travail non livré :

- créer `release/vX.Y.(Z+1)` depuis l'étiquette en production `vX.Y.Z` ;
- corriger sur une branche `fix/…` créée depuis cette branche de release, fusionnée en squash ;
- poser `vX.Y.(Z+1)-rc.N` sur la branche de release pour la recette, puis `vX.Y.(Z+1)` sur le même commit ;
- **ramener le correctif le jour même** par une pull request de `release/vX.Y.(Z+1)` vers `develop`, en commit de fusion. Il rejoindra `main` au cycle suivant ; sans ce retour, il disparaîtrait à la prochaine version.

## 4. Back-end (Python / Django)

### Style

- Python 3.12. **ruff** formate et contrôle le code ; ses réglages dans `backend/pyproject.toml` font foi.
- Annotations de type sur les fonctions des services et des utilitaires.
- Docstring sur toute fonction publique d'un service.

Réglages de ruff dans `backend/pyproject.toml` :

```toml
[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
# E/W/F : erreurs de base, I : tri des imports, B : bugs courants,
# UP : syntaxe moderne, N : nommage, DJ : bonnes pratiques Django, S : sécurité
select = ["E", "W", "F", "I", "B", "UP", "N", "DJ", "S"]

[tool.ruff.lint.per-file-ignores]
"**/tests/**" = ["S101"]  # assert autorisé dans les tests
```

### Dépendances et configuration

- Les dépendances sont gérées avec **uv** : `uv add <paquet>`, ou `uv add --dev <paquet>` pour un outil, jamais `pip install`. `pyproject.toml` et `uv.lock` sont committés ensemble.
- La version de Python est fixée par `backend/.python-version`. Les commandes passent par le conteneur `api` (voir « Commandes et intégration continue ») : Python n'est pas nécessaire sur la machine.
- Les réglages sont séparés en `config/settings/base.py`, `dev.py`, `test.py` et `prod.py`.
- Tout ce qui varie d'un environnement à l'autre (secrets, base, domaine, mode debug) est lu dans les variables d'environnement avec django-environ. Une nouvelle variable s'ajoute à `.env.example` **dans la même pull request**, avec un commentaire et sans valeur réelle.
- Aucune valeur sensible par défaut dans le code : les réglages de production refusent de démarrer avec la clé d'exemple.

### Nommage

| Élément | Convention | Exemple |
| --- | --- | --- |
| Modules, fonctions, variables, champs | `snake_case` | `approval_date`, `get_visible_people()` |
| Classes, modèles | `PascalCase`, modèle au singulier | `Person`, `Participation` |
| Constantes | `UPPER_SNAKE_CASE` | `MAX_UPLOAD_SIZE` |
| Booléens | préfixe `is_`, `has_`, `can_` | `is_volunteer`, `has_consent` |
| Choix | `TextChoices`, valeur en anglais, libellé en français | `CANCELLED = "cancelled", "Annulé"` |

### Structure d'une app

```
backend/apps/projects/
├── models.py          Modèles et choix
├── serializers.py     Entrées et sorties de l'API, aucune règle métier
├── views.py           ViewSets : orchestration seulement
├── urls.py
├── rules.py           Règles de droits (django-rules)
├── services.py        Règles métier
├── tasks.py           Traitements de fond (django-q2)
├── admin.py
├── migrations/
└── tests/
    ├── factories.py
    ├── test_rules.py
    ├── test_services.py
    └── test_api.py
```

- **La règle métier vit dans `services.py`**, jamais dans une vue, un serializer ou un signal. Une vue lit la requête, appelle un service, renvoie la réponse.
- Les tâches de fond appellent des services ; elles ne contiennent pas de logique propre.
- Pas de signal Django pour une règle métier : l'appel explicite d'un service est plus facile à suivre et à tester.

### Modèles et base de données

- Montants en `DecimalField`, jamais en `float`.
- Dates et heures avec fuseau (`USE_TZ = True`), stockées en UTC, affichées en heure de Paris.
- Les champs protégés (nom, prénom, coordonnées, date de naissance, mobilité, représentants légaux) utilisent **uniquement** les types de champs chiffrés du module commun. Personne ne réécrit le chiffrement ou les empreintes de recherche dans une app.
- Aucun champ médical, même en texte libre : ni diagnostic, ni pathologie, ni traitement, ni établissement de soins. La seule donnée de santé est la mobilité de l'enfant.
- Les modèles suivis par l'historique déclarent `HistoricalRecords()` (django-simple-history).
- **Migrations** : générées avec `makemigrations`, relues dans la pull request, jamais modifiées une fois fusionnées. Une migration de données est séparée d'une migration de schéma.
- Pas de SQL brut sans relecture du MOE.

### Migrations à plusieurs

Chaque app numérote ses migrations dans l'ordre. Si deux personnes partent du même `develop` et modifient la même app, elles créent chacune une migration `0005` : chaque pull request passe seule, mais Django refuse de migrer une fois les deux fusionnées. Ces règles l'évitent :

- Les modèles principaux du MCD sont créés en une fois, avant le développement des fonctionnalités. Ensuite, on ajoute des champs à des modèles existants plutôt que de créer des tables en parallèle.
- Chaque app a un responsable déclaré dans `.github/CODEOWNERS`, demandé automatiquement en relecture sur ses modèles et ses migrations.
- La migration se génère **juste avant la fusion**, pas au début de la tâche. Si `develop` a avancé, on supprime sa migration, on rebase sur `develop` et on relance `makemigrations`. `make redo-migrations` supprime et régénère les migrations de la branche une fois celle-ci à jour. Pas de `makemigrations --merge`.
- Une pull request qui touche un modèle reste petite et se fusionne vite. Si une fonctionnalité a besoin d'un nouveau champ, on peut fusionner ce champ seul, d'abord.
- Une clé étrangère vers une autre app s'écrit sous forme de chaîne, sans importer le modèle : `models.ForeignKey("people.Person", ...)`.
- Quand une migration ne peut pas s'appliquer sur les bases locales (changement du modèle utilisateur, par exemple), l'équipe est prévenue et chacun repart d'une base vide : `docker compose -f infra/docker-compose.dev.yml down -v`. Les bases locales ne contiennent que des données fictives.

### API

- Routes sous `/api/v1/`, ressources au pluriel en kebab-case : `/api/v1/people/`, `/api/v1/expense-reports/`.
- JSON en `snake_case` (format par défaut de DRF, repris tel quel par les types générés du front).
- Toute liste est paginée (50 par page) et filtrable.
- Chaque vue déclare ses `permission_classes`. Le réglage par défaut exige une connexion.
- `get_queryset()` filtre toujours selon le rattachement de l'utilisateur : on ne récupère jamais tous les objets pour filtrer ensuite.
- **Jamais `fields = "__all__"`** dans un serializer : chaque champ exposé est listé. Un champ protégé n'est envoyé qu'aux profils autorisés, par un serializer dédié.
- Chaque vue est documentée pour drf-spectacular (`@extend_schema` si l'inférence ne suffit pas). Le schéma `backend/openapi.yaml` et les types du front sont régénérés avec `make schema` et committés dans la même pull request que le changement d'API ; la CI vérifie qu'ils sont à jour.
- Le schéma est servi sur `/api/v1/schema/`, réservé aux administrateurs en production. Swagger n'existe qu'en développement.
- Un changement incompatible de l'API se signale par `!` dans le commit et se coordonne avec le front dans la même pull request.

### Journaux

- Aucune donnée protégée dans les logs, les messages d'erreur, les notifications ou GlitchTip : on journalise des identifiants, pas des noms.
- La mobilité n'apparaît jamais dans un mail, un SMS ou une notification.

### Tests

- **pytest-django**, fichiers `test_*.py` dans le dossier `tests/` de l'app, lancés dans le conteneur par `make test` avec les réglages `config.settings.test`.
- Les données de test viennent des factories : uniquement fictives, aucune copie de données réelles.
- **Chaque règle de droits a son test** (`test_rules.py`), y compris le cas refusé. L'échec d'un test de permission bloque la mise en production.
- Chaque export est testé, avec les mêmes règles de droits que l'affichage.
- Les appels à Brevo, HelloAsso et Mistral sont simulés : un test n'envoie jamais de vrai mail ni de vrai SMS.

## 5. Front-end (React / JavaScript)

### Style

- JavaScript (ES2022 et plus), modules ES, composants fonctionnels et hooks uniquement.
- Node 24, fixé par `.nvmrc` : `nvm use` à la racine du dépôt.
- **ESLint** contrôle le code (règles React, hooks et accessibilité `jsx-a11y`), **Prettier** le formate. Les réglages de `frontend/` font foi.
- Pas de `console.log` dans le code fusionné : la règle `no-console` d'ESLint le bloque.
- `npm install` enregistre la version exacte des paquets (`.npmrc`) ; `package-lock.json` est committé.

### Nommage

| Élément | Convention | Exemple |
| --- | --- | --- |
| Composants et leurs fichiers | `PascalCase.jsx` | `PersonCard.jsx` |
| Hooks | `useXxx.js` | `usePeopleSearch.js` |
| Autres fichiers, fonctions, variables | `camelCase` | `formatAmount.js` |
| Constantes | `UPPER_SNAKE_CASE` | `PAGE_SIZE` |
| Dossiers | `kebab-case` | `expense-reports/` |
| Gestionnaires d'événements | `handleXxx` dans le composant, `onXxx` en prop | `handleSubmit`, `onSubmit` |

### Structure

```
frontend/src/
├── api/
│   ├── client.js      Client d'API (openapi-fetch), seul point d'accès au réseau
│   ├── generated/     schema.d.ts : types générés depuis le schéma OpenAPI, ne jamais modifier
│   └── queries/       Hooks TanStack Query par module (useHealth, usePeople…)
├── app/               Routeur, providers, gestion du thème clair ou sombre
│   └── theme/         Thème Mantine ; couleurs regroupées dans colors.js
├── components/        Composants partagés entre modules
├── features/
│   └── projects/      Un dossier par module (mêmes noms que les apps Django)
│       ├── pages/
│       ├── components/
│       └── hooks/
├── lib/               Utilitaires sans React (formatage de dates, montants…)
├── test/              Configuration des tests et serveur MSW
└── main.jsx
```

- Un composant utilisé par un seul module reste dans ce module. Il remonte dans `components/` quand un deuxième module en a besoin.
- Un fichier, un composant exporté.

### Appels à l'API

- Les types de l'API sont générés dans `src/api/generated/schema.d.ts` à partir de `backend/openapi.yaml`. On ne modifie jamais ce fichier : on le régénère avec `make schema`.
- Les appels passent **uniquement** par le client de `src/api/client.js` (openapi-fetch), utilisé dans les hooks de `src/api/queries/`. ESLint interdit `fetch` en dehors de `src/api/`.
- `npm run check:api` contrôle les appels de `src/api/` contre le schéma : une route ou un paramètre qui n'existe plus fait échouer `make lint` et la CI.
- Exception à « pas de TypeScript » : le seul fichier TypeScript du projet est `schema.d.ts`, généré. Aucun fichier `.ts` n'est écrit à la main ; le paquet `typescript` ne sert qu'à la génération et à ce contrôle.
- Les clés de cache TanStack Query sont définies dans le module de requêtes, pas écrites à la main dans les composants.

### Formulaires

- Formulaires avec React Hook Form et les composants Mantine. Le front valide pour le confort ; **l'API reste seule juge** des données et des droits.
- Le front masque ce qui n'est pas accessible, mais ne remplace jamais une vérification de l'API.

### PWA et données sur l'appareil

- **Aucune donnée personnelle gardée sur l'appareil** : `localStorage`, `sessionStorage` et IndexedDB sont interdits par ESLint dans tout le front.
- Le choix du thème clair ou sombre est gardé en mémoire (`src/app/colorSchemeManager.js`). On ne réactive pas le gestionnaire par défaut de Mantine, qui l'écrit dans `localStorage`.
- Le service worker ne connaît qu'une route, le repli vers `index.html` ; `/api`, `/admin` et `/static` en sont exclus. On n'ajoute aucun cache sur les réponses de l'API.
- La session repose sur le cookie HttpOnly de l'API : aucun jeton d'authentification dans le code ou le stockage du navigateur. Seul le jeton CSRF est lu dans son cookie pour être renvoyé dans l'en-tête `X-CSRFToken`.

### Interface

- Mobile d'abord : chaque écran est conçu et testé sur téléphone avant l'ordinateur.
- Couleurs, espacements et typographie viennent du thème Mantine ; les couleurs sont définies dans `src/app/theme/colors.js` et nulle part ailleurs.
- Accessibilité (CTL-19) : chaque champ a un libellé, tout est utilisable au clavier, contrastes AA, images avec texte alternatif.
- Textes affichés en français, sans jargon technique.

### Tests

- **Vitest** et Testing Library, fichiers `Xxx.test.jsx` à côté du fichier testé.
- On teste le comportement visible par l'utilisateur, pas l'implémentation.
- Les appels à l'API sont simulés avec **MSW** (`src/test/server.js`) : le test passe par les vrais hooks et le vrai client, seule la réponse du réseau est simulée. On ne simule pas directement un hook.

## 6. Sécurité et confidentialité

Ces règles valent partout : code, commits, tickets, captures et journaux de la CI.

- **Aucun secret dans Git** : clés, mots de passe, jetons d'API. Les variables sont décrites dans `.env.example` sans valeur réelle ; les fichiers `.env` sont dans `.gitignore`.
- **Les hooks Git sont obligatoires** : chacun les installe avec `make install` (ou `make hooks`). gitleaks cherche les secrets dans les changements à chaque commit et dans tous les commits poussés à chaque push ; CI-Merge relance les mêmes contrôles et scanne tout l'historique.
- **On ne contourne jamais les hooks** (`git commit --no-verify`, `git push --no-verify`). Un faux positif de gitleaks se traite avec le Lead dev (règle d'exclusion relue en pull request), pas en désactivant le contrôle.
- **Aucune donnée réelle** hors production (Q8), même anonymisée à la main, même pour une capture.
- Un secret poussé par erreur est considéré comme compromis : on le révoque et on le remplace, supprimer le commit ne suffit pas. Le Lead dev et le MOE sont prévenus le jour même.
- Les fichiers déposés passent par le service commun de contrôle (type réel, taille, réencodage, nettoyage des PDF). Aucune app ne lit un fichier déposé autrement.

### Dépendances

- Les versions sont épinglées exactement : `uv.lock` côté back, `package-lock.json` et `.npmrc` côté front.
- Une version n'est retenue que si elle est publiée depuis **plus de deux semaines**, dépendances transitives comprises, pour PyPI, npm et les actions GitHub (`exclude-newer` côté uv, `npm install --before` côté npm). Exception : les versions correctives des images officielles (PostgreSQL, Python) sont prises dès leur sortie.
- Les actions GitHub sont épinglées par empreinte de commit (SHA), avec la version en commentaire.
- Toute dépendance ajoutée est justifiée dans la pull request ; un changement d'outil fait l'objet d'une décision dans `docs/decisions/`.
- La CI échoue sur toute vulnérabilité signalée par `pip-audit` ou par `npm audit` dans les dépendances livrées avec l'application ; pour les outils de développement, à partir de la gravité « high ».
- Les mises à jour proposées par Dependabot sont relues comme toute pull request.

## 7. Commandes et intégration continue

### Prérequis

Docker avec Docker Compose, Node 24 (`nvm install` puis `nvm use` lisent `.nvmrc`), make et **pre-commit 4.7.0** installé avec pipx (`pipx install pre-commit==4.7.0`, voir le README). Python ne sert qu'à pipx et pre-commit : les commandes du back tournent dans le conteneur `api`. Avant le premier lancement, copier `.env.example` en `.env`.

### Commandes

| Commande | Effet |
| --- | --- |
| `make install` | Installe les dépendances (images Docker et paquets du front) et les hooks Git |
| `make dev` | Démarre PostgreSQL, applique les migrations, lance l'API et le worker, puis le front sur `localhost:5173` (proxy `/api` vers Django) |
| `make down` | Arrête les conteneurs |
| `make logs` | Affiche les journaux des conteneurs |
| `make lint` | ruff, ESLint, Prettier et `check:api` |
| `make format` | ruff format, ruff check --fix et Prettier |
| `make test` | pytest dans le conteneur, puis Vitest |
| `make schema` | Régénère `backend/openapi.yaml` et les types du front |
| `make audit` | pip-audit et npm audit |
| `make hooks` | Installe les hooks Git (déjà fait par `make install`) |
| `make fix-generated` | Après un conflit de fusion : régénère les fichiers de verrouillage, le schéma OpenAPI et les types du front |
| `make redo-migrations` | Refait les migrations de la branche par-dessus `develop` (voir « Migrations à plusieurs ») |

`pre-commit run --all-files` lance tous les hooks à la main.

### Intégration continue

Le workflow **CI-Merge** (`.github/workflows/ci.yml`) tourne sur chaque pull request, quelle que soit sa cible, et après chaque fusion sur `develop` et `main` :

| Job | Quand | Contrôles |
| --- | --- | --- |
| `changes` | Toujours | Détecte les dossiers modifiés |
| `backend` | Si `backend/` change | ruff, pytest avec PostgreSQL, `check --deploy` sur les réglages de production |
| `migrations` | Si `backend/` change | Aucune migration manquante (`makemigrations --check`) |
| `backend-audit` | Si `backend/` change | pip-audit |
| `docker-api` | Si `backend/` change | Construction de l'image de production |
| `frontend` | Si `frontend/` change | ESLint, Prettier, `check:api`, Vitest, build |
| `frontend-audit` | Si `frontend/` change | npm audit |
| `schema` | Toujours | Schéma OpenAPI et types du front à jour |
| `pre-commit` | Toujours | Hooks pre-commit sur tous les fichiers (sauf Prettier et ESLint, faits par `frontend`) et secrets dans tout l'historique Git (gitleaks) |
| `ci-ok` | Toujours | Regroupe le résultat de tous les jobs |

Le contrôle `CI OK` (job `ci-ok`) est le seul rendu obligatoire dans la protection de `develop` et de `main` : une pull request avec un job en échec n'est pas fusionnable.

### Livraison automatisée

Le workflow **Release** (`.github/workflows/release.yml`) relance tous les contrôles de CI-Merge, construit l'image de l'API et le front, puis déploie selon l'événement :

| Événement | Condition vérifiée | Effet |
| --- | --- | --- |
| Étiquette `vX.Y.Z-rc.N` | Commit contenu dans `main`, ou branche de correctif urgent créée depuis `vX.Y.(Z-1)` | Déploiement en recette |
| Push sur `release/vX.Y.Z` | Nom de branche valide | Contrôles et construction |
| Étiquette `vX.Y.Z` | Sur `release/vX.Y.Z`, même commit qu'une étiquette `vX.Y.Z-rc.N` | Déploiement en production, après validation |

*Les règles sont dans `.github/scripts/check-release-ref.sh`. Un nom de branche ou d'étiquette mal formé fait échouer le workflow. Tant que l'étape infra n'est pas faite, les jobs de déploiement n'affichent qu'un avertissement et ne déploient rien.*

## 8. Checklist de relecture

Le relecteur vérifie, en plus de la lisibilité du code :

- [ ] La tâche Coda est citée et ses critères d'acceptation sont couverts.
- [ ] La pull request vise la bonne branche et sera fusionnée avec le bon mode (squash ou commit de fusion).
- [ ] Les conventions de nommage et de structure de ce document sont respectées.
- [ ] La règle métier est dans un service, pas dans une vue ou un serializer.
- [ ] Les droits sont vérifiés côté API et testés, cas refusé compris (Q10).
- [ ] Aucun champ protégé n'est exposé, journalisé ou envoyé à un profil non autorisé.
- [ ] Les migrations sont relues, générées sur une branche à jour avec `develop` et réversibles quand c'est possible.
- [ ] Le schéma OpenAPI et les types du front sont à jour.
- [ ] Toute nouvelle variable d'environnement figure dans `.env.example`.
- [ ] Toute dépendance ajoutée est justifiée et respecte la règle des deux semaines.
- [ ] Des tests pertinents sont ajoutés, ou leur absence est justifiée.
- [ ] Aucun secret, aucune donnée réelle (code, capture, description).
- [ ] La documentation est mise à jour si le comportement change.

## 9. Faire évoluer ces conventions

Une convention se change par une pull request sur ce fichier, relue par le Lead dev et le MOE, avec une ligne dans l'historique des versions en tête. Une règle qui n'est plus appliquée est retirée plutôt que laissée en place. Les conventions ne gardent que les règles de travail : les versions et les raisons d'un choix vont dans `docs/decisions/`.
