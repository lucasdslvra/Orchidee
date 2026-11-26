# 0001 — Socle technique de l'étape 1

| Statut | Date | Auteur |
| --- | --- | --- |
| Acceptée | 26/11/2026 | Lead dev |

## Contexte

L'étape 1 initialise le monorepo : une API Django et un front React qui démarrent, communiquent et passent le contrôle du style et les tests, sans fonctionnalité métier. La pile est imposée par la solution technique : Python 3.12, Django 5.2 LTS, DRF, drf-spectacular, PostgreSQL 17, django-q2, Gunicorn ; React avec Vite en JavaScript, Mantine, React Router, TanStack Query, React Hook Form, vite-plugin-pwa. Sont interdits : Redis, Celery, Nginx, TypeScript, toute bibliothèque d'état global en plus de TanStack Query et tout service externe non listé.

Ce document consigne les choix laissés ouverts et leur justification.

## Décisions

### Versions et chaîne d'approvisionnement

- **Versions épinglées exactement**, publiées depuis plus de deux semaines au moment du choix, pour les paquets PyPI et npm et pour les actions GitHub. Les versions correctives des images officielles Python et PostgreSQL ne sont pas soumises à ce délai : on prend la dernière (correctifs de sécurité).
- La règle couvre aussi les **dépendances transitives** :
  - côté Python, par `exclude-newer = "2 weeks"` dans `backend/pyproject.toml` (uv) ;
  - côté npm, en installant avec `npm install --before=<date>`.
- **Actions GitHub épinglées par empreinte de commit (SHA)**, l'étiquette en commentaire.
- La CI détecte les dossiers modifiés avec un simple `git diff`, **sans action tierce**.

### Back-end

| Sujet | Choix | Justification |
| --- | --- | --- |
| Lecture de l'environnement | django-environ 0.14.0 | Une seule dépendance, conversions typées (`env.bool`, `env.list`). |
| Connexion à la base | Variables `POSTGRES_*` séparées | Partagées avec le conteneur postgres : pas de doublon, pas de mot de passe à encoder dans une URL. |
| Gestion des dépendances | uv 0.13.7, fichier `uv.lock` | Verrou avec empreintes, rapide en CI et dans Docker, installe lui-même Python 3.12. |
| Serveur d'application | Gunicorn 26.2.0 | La 27.0.0 était une version majeure toute neuve, corrigée deux jours après sa sortie. |
| Pilote PostgreSQL | psycopg 3.3.8 (`binary`) | Aucune compilation dans l'image. |
| Swagger UI | drf-spectacular-sidecar | Fichiers servis par l'API elle-même, sans CDN (aucun service externe). |
| Route `/api/v1/health/` | Dans `backend/config/` | Plomberie technique : une app `core` ajouterait un module absent du tableau de CONVENTIONS.md. |
| Commandes du Makefile | Dans le conteneur `api` | Seuls Docker, Node et make sont nécessaires sur la machine. La CI exécute les mêmes cibles nativement avec uv (`BACKEND_RUN`). |
| Export du schéma | Réglages `test` | Sortie identique en local et en CI, indépendante du mode debug. |

Les fichiers `rules.py` des apps restent vides : django-rules et django-simple-history, cités par CONVENTIONS.md, arriveront avec la première règle ou le premier modèle concernés.

### Sécurité de l'API

- **Cookie de session** : HttpOnly, Secure (production), SameSite=Lax.
- **Cookie CSRF** : **lisible par JavaScript**, Secure (production), SameSite=Lax. Le front doit lire le jeton pour l'envoyer dans l'en-tête `X-CSRFToken` (django-allauth headless). Le rendre HttpOnly n'apporterait aucune protection, selon la documentation de Django.
- **Schéma OpenAPI** : public en développement, réservé aux administrateurs ailleurs.
- **HSTS** : un an, sans sous-domaines ni préchargement par défaut, réglable par l'environnement. Le préchargement est difficile à annuler et se décide avec le titulaire du domaine. Les avertissements `security.W021` et `security.W005` de `check --deploy` sont donc neutralisés explicitement dans `config/settings/prod.py` ; W005 seulement tant que l'option est désactivée.
- **Redirection HTTPS** active en production, sauf pour `/api/v1/health/`, que les sondes internes appellent en HTTP.
- La production **refuse de démarrer** avec la clé secrète d'exemple de `.env.example`.

### Front-end

| Sujet | Choix | Justification |
| --- | --- | --- |
| Version de Node | 24 LTS (`.nvmrc`, `engine-strict`) | Node 22 sort du support en avril 2027 ; jsdom 31 exige au moins 22.22.2 ou 24.15. |
| Client d'API | openapi-typescript 7.13.0 (types) + openapi-fetch 0.17.0 (appels) | Aucun générateur sérieux ne produit de JavaScript pur. Voir ci-dessous. |
| Simulation de l'API en test | MSW 3.0.5 | Interception au niveau du réseau : le test couvre hook, client et réponse. |
| Thème clair/sombre | Gestionnaire Mantine en mémoire | Le gestionnaire par défaut écrit dans localStorage, ce qui est interdit. |
| ESLint | 9.39.5 | Voir ci-dessous. |

**Client d'API et TypeScript.** openapi-typescript produit un seul fichier de **déclarations de types** (`src/api/generated/schema.d.ts`), et openapi-fetch l'exploite depuis du JavaScript. Le paquet `typescript` est installé en **dépendance de développement uniquement**, parce qu'openapi-typescript l'exige et pour le contrôle ci-dessous. Aucun fichier `.ts` n'est écrit et rien n'est compilé.

**Contrôle des types de l'API.** `npm run check:api` lance `tsc --noEmit` avec `checkJs`, **limité à `src/api/`** (`frontend/jsconfig.json`). Un changement incompatible de l'API, comme une route renommée ou un champ supprimé, casse ainsi la CI côté front. Il est lancé par `make lint` et par le job `frontend` de la CI.

**ESLint 9 et non 10.** `eslint-plugin-react` 7.37.5 et `eslint-plugin-jsx-a11y` 6.10.2 ne déclarent pas ESLint 10. Un essai l'a confirmé : `eslint-plugin-react` plante sous ESLint 10 (`contextOrFilename.getFilename is not a function`). npm signale ESLint 9 comme n'étant plus maintenu. Ce n'est qu'un outil de développement, absent de l'application livrée, mais la migration vers ESLint 10 est à planifier : soit les plugins sont mis à jour, soit on les remplace (par exemple `@eslint-react/eslint-plugin` et une variante de jsx-a11y compatible).

**Garde-fous ESLint**, en plus des règles React, hooks et `jsx-a11y` :

- `localStorage`, `sessionStorage` et `indexedDB` interdits partout ;
- `fetch` interdit en dehors de `src/api/` ;
- `console` interdit.

**PWA.** Le service worker met en précache les seuls fichiers de l'application et n'a **aucune règle de cache à l'exécution** : les réponses de `/api` ne sont jamais stockées. `/api`, `/admin` et `/static` sont exclus du repli de navigation vers `index.html`. L'icône provisoire est un SVG ; les icônes PNG viendront avec la charte graphique.

**Thème.** Les couleurs provisoires sont regroupées dans `frontend/src/app/theme/colors.js`, à remplacer par la charte. La teinte principale offre un contraste de 5,3:1 avec du texte blanc (AA).

### Fichiers statiques de Django

Les fichiers statiques de Django (administration et, en développement, Swagger UI) sont rassemblés par `collectstatic` dans l'image de production, sous `/app/staticfiles`. **À l'étape infra, Caddy les servira via un volume partagé avec le conteneur `api`, sans WhiteNoise** : Caddy sert déjà le front, et cela évite une dépendance de plus dans l'API.

### Développement local

- Le front tourne **sur la machine**, pas dans un conteneur : rechargement à chaud plus fiable, notamment sous WSL et macOS.
- L'API est publiée sur `127.0.0.1` uniquement ; PostgreSQL ne l'est pas.
- PostgreSQL a un contrôle de santé (`pg_isready`). `api` et `worker` attendent qu'il soit prêt, et `make dev` ne lance les migrations qu'après.

## Points connus

- `npm audit` signale 4 vulnérabilités de gravité modérée dans `workbox-build` (dépendances `glob` et `minimatch`), un outil de construction de vite-plugin-pwa. Elles ne sont pas livrées dans l'application. La CI échoue sur toute vulnérabilité des dépendances livrées, et seulement à partir de la gravité « high » pour l'outillage.

## Conséquences

- Toute nouvelle dépendance respecte le délai de deux semaines et l'épinglage exact.
- Toute évolution de l'API s'accompagne de `make schema` dans la même pull request.
- La migration vers ESLint 10 est à planifier dans une tâche dédiée.
