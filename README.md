# L'Orchidée

Application web privée (PWA) de l'association L'Orchidée, qui réalise les rêves d'enfants malades. Elle gère les personnes, les projets, les commissions, les frais, les adhésions et dons, la communication et le pilotage.

L'application traite des **données personnelles de mineurs**. Avant toute contribution, lisez [CONVENTIONS.md](CONVENTIONS.md), en particulier la section 6 (sécurité et confidentialité) : aucun secret, aucune donnée réelle dans le dépôt, même pour une capture.

> **État actuel : étape 1, socle technique.** L'API et le front démarrent et communiquent ; aucune fonctionnalité métier n'est encore développée.

## Organisation du dépôt

| Dossier | Contenu |
| --- | --- |
| [`backend/`](backend/) | API Django 5.2 + Django REST Framework, tâches de fond django-q2 |
| [`frontend/`](frontend/) | Application React (Vite, JavaScript), Mantine, TanStack Query, PWA |
| [`infra/`](infra/) | Docker Compose de développement (la production viendra plus tard) |
| [`docs/`](docs/) | Documentation technique et décisions d'architecture |
| [`.github/`](.github/) | Intégration continue, modèle de pull request, CODEOWNERS |

## Prérequis

| Outil | Version | Rôle |
| --- | --- | --- |
| Git | récente | Récupérer le code |
| Docker et Docker Compose v2 | Docker Engine 24 ou plus, ou Docker Desktop | PostgreSQL, API et worker |
| **Node.js** | **24** (version exacte dans [`.nvmrc`](.nvmrc)) | Front-end |
| make | GNU Make | Commandes communes |
| **pre-commit** | **4.7.0**, installé avec pipx | Hooks Git : détection des secrets et contrôles avant chaque commit et chaque push |

Python 3 n'est utile que pour `pre-commit` (pipx l'utilise) : les commandes du back-end s'exécutent dans le conteneur de l'API.

### Installation automatique

Sur Fedora, Ubuntu, Debian (WSL 2 compris) et macOS avec Homebrew, un script installe tout ce qui manque, puis le projet (`make install`) :

```bash
bash infra/scripts/setup.sh           # ou make setup, si make est déjà installé
bash infra/scripts/setup.sh --check   # indique seulement ce qui manque, sans rien installer
```

Il ne touche pas à ce qui est déjà installé à la bonne version et peut être relancé sans risque. Sous Linux, il demande le mot de passe `sudo` pour les paquets du système. Lancez-le avec votre utilisateur, pas avec `sudo`. En détail, il :

- installe `git`, `make`, `curl` et `pipx` avec le gestionnaire de paquets du système ;
- installe pre-commit 4.7.0 avec pipx ;
- installe nvm (version épinglée) et le Node de `.nvmrc`, et fait charger nvm par le fichier de démarrage de votre shell (`~/.zshrc` ou `~/.bashrc`) ;
- installe Docker Engine et Compose depuis le dépôt officiel de Docker s'il n'y a aucun Docker sur un Linux natif, puis vous ajoute au groupe `docker`. Si Docker Desktop est installé mais arrêté, il le démarre ;
- crée `.env` à partir de `.env.example` s'il n'existe pas, puis lance `make install`.

Ce qu'il ne peut pas faire seul est listé à la fin, par exemple installer Docker Desktop sur macOS ou WSL, ou se reconnecter après l'ajout au groupe `docker`. Faites-le, puis relancez le script.

**Sous macOS**, deux outils doivent être présents. S'il en manque un, le script s'arrête et vous dit quoi faire :

- les outils en ligne de commande Xcode, qui fournissent `git` et `make` : s'ils manquent, le script ouvre leur fenêtre d'installation ; terminez-la, puis relancez le script ;
- [Homebrew](https://brew.sh), qui sert à installer `pipx`.

Docker Desktop s'installe à la main ([documentation Docker](https://docs.docker.com/desktop/setup/install/mac-install/)), dans la version qui correspond à votre processeur (Apple Silicon ou Intel). S'il est installé mais arrêté, le script le démarre. Les images Docker du projet existent pour les Mac Apple Silicon. Le script fonctionne avec le bash 3.2 livré par macOS, sans `sudo`. Il fait charger nvm par `~/.zshrc`, zsh étant le shell par défaut de macOS.

**Sous Windows (PowerShell)**, l'équivalent est `infra\scripts\setup.ps1`. Lancez-le depuis PowerShell, à la racine du dépôt :

```powershell
powershell -ExecutionPolicy Bypass -File infra\scripts\setup.ps1          # ou .\make.ps1 setup
powershell -ExecutionPolicy Bypass -File infra\scripts\setup.ps1 -Check   # indique seulement ce qui manque
```

L'option `-ExecutionPolicy Bypass` n'est nécessaire que la première fois. Le script :

- autorise les scripts locaux pour votre utilisateur (stratégie d'exécution `RemoteSigned`), sans quoi `make.ps1` ne peut pas s'exécuter ;
- installe Git, fnm, uv et Docker Desktop avec winget ;
- installe le Node de `.nvmrc` avec fnm, et fait charger fnm par votre profil PowerShell : Node 24 s'active tout seul à l'entrée du dossier ;
- installe pre-commit 4.7.0 avec uv, qui télécharge lui-même Python ;
- démarre Docker Desktop s'il est arrêté, crée `.env` à partir de `.env.example`, puis lance `.\make.ps1 install`.

Windows peut demander une validation administrateur (UAC) pendant l'installation de Git et de Docker Desktop. Si WSL 2 manque, Docker Desktop ne peut pas fonctionner : le script vous demande de l'installer en administrateur (`wsl --install --no-distribution`), puis de redémarrer.

Les sections suivantes décrivent l'installation à la main.

### Installer pre-commit

1. Installez pipx : `sudo dnf install pipx` (Fedora), `sudo apt install pipx` (Ubuntu, WSL) ou `brew install pipx` (macOS), puis `pipx ensurepath` et ouvrez un nouveau terminal.
2. Installez la version du projet :

   ```bash
   pipx install pre-commit==4.7.0
   pre-commit --version
   ```

Les hooks eux-mêmes sont installés par `make install` (ou `make hooks`), voir « Hooks Git ».

### Installer Node 24 avec nvm

**Node 24 est requis** : l'installation des dépendances du front échoue avec une autre version (`engine-strict`). Le fichier `.nvmrc` à la racine fixe la version exacte.

1. Installez [nvm](https://github.com/nvm-sh/nvm#installing-and-updating) si ce n'est pas déjà fait, puis ouvrez un nouveau terminal.
2. À la racine du dépôt :

   ```bash
   nvm install   # lit .nvmrc et installe la version indiquée
   nvm use       # active cette version dans le terminal courant
   node --version
   ```

Pensez à refaire `nvm use` dans chaque nouveau terminal (ou configurez votre shell pour le faire automatiquement à l'entrée du dossier).

### Selon votre système

- **Linux** : installez Docker Engine et le plugin Compose depuis la [documentation Docker](https://docs.docker.com/engine/install/), puis ajoutez votre utilisateur au groupe `docker` (ou utilisez Docker Desktop).
- **macOS** : installez [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/). `make` et `git` sont fournis par les outils en ligne de commande Xcode (`xcode-select --install`).
- **Windows**, au choix :
  - **PowerShell** : utilisez `infra\scripts\setup.ps1` (voir « Installation automatique »), puis `.\make.ps1` à la place de `make`. make, bash et WSL ne servent pas directement : Docker Desktop utilise WSL 2 en arrière-plan, sans que vous ayez à y travailler. Clonez le dépôt **hors de OneDrive** (par exemple `C:\Users\<vous>\projets\`) : la synchronisation bloque `node_modules`. Le code du back-end est lu depuis le disque Windows par le conteneur, ce qui ralentit un peu le rechargement automatique de l'API.
  - **WSL 2** (plus rapide pour le back-end) :
    1. Installez WSL 2 (`wsl --install` dans PowerShell en administrateur), puis Docker Desktop avec l'intégration WSL activée pour votre distribution.
    2. Dans le terminal Ubuntu : `bash infra/scripts/setup.sh`, ou à la main : `sudo apt install make git`, puis nvm et Node 24 comme ci-dessus.
    3. **Clonez le dépôt dans le système de fichiers Linux** (par exemple `~/projets/`), pas dans `/mnt/c/` : le rechargement automatique et les performances en dépendent.

## Installation

```bash
git clone <url-du-depot> orchidee
cd orchidee
bash infra/scripts/setup.sh   # prérequis, .env, puis make install (voir « Installation automatique »)
```

Sous Windows (PowerShell) :

```powershell
git clone <url-du-depot> orchidee
cd orchidee
powershell -ExecutionPolicy Bypass -File infra\scripts\setup.ps1
```

Ou, si les prérequis sont déjà installés :

```bash
cp .env.example .env     # valeurs de développement, à ne jamais committer
nvm install && nvm use   # Node 24
make install             # images Docker, dépendances du front et hooks Git
```

Le fichier `.env` créé convient tel quel au développement local. Chaque variable est expliquée dans [`.env.example`](.env.example).

## Lancement

```bash
make dev
```

Cette commande :

1. construit l'image de l'API si besoin ;
2. démarre PostgreSQL et attend qu'il soit prêt ;
3. applique les migrations ;
4. démarre l'API (rechargement automatique) et le worker de tâches de fond en arrière-plan ;
5. lance le serveur de développement du front au premier plan.

| Adresse | Contenu |
| --- | --- |
| <http://localhost:5173/> | Application (la page d'accueil affiche « API OK ») |
| <http://localhost:8000/api/v1/health/> | État de l'API |
| <http://localhost:8000/api/v1/docs/> | Documentation interactive de l'API (Swagger, développement uniquement) |
| <http://localhost:8000/admin/> | Administration Django |

En développement, le front appelle l'API via le proxy de Vite (`/api` → `http://127.0.0.1:8000`) : front et API partagent la même origine.

`Ctrl+C` arrête le front ; les conteneurs continuent de tourner. Pour les arrêter : `make down` (les données de la base sont conservées dans un volume Docker).

Le worker ne se recharge pas tout seul quand le code change : `docker compose --env-file .env -f infra/docker-compose.dev.yml restart worker`.

Pour accéder à l'administration, créez un compte local (identifiants fictifs) :

```bash
docker compose --env-file .env -f infra/docker-compose.dev.yml run --rm api python manage.py createsuperuser
```

## Commandes

Sous Windows (PowerShell), remplacez `make <commande>` par `.\make.ps1 <commande>` : mêmes commandes, même effet. Pour `fix-generated` et `redo-migrations`, une autre base se passe avec `-Base origin/main`.

| Commande | Effet |
| --- | --- |
| `make help` | Liste les commandes |
| `make setup` | Installe les prérequis (Docker, Node avec nvm, ou fnm sous Windows, pre-commit), puis lance `make install` |
| `make install` | Construit les images et installe les dépendances du front |
| `make dev` | Lance l'environnement de développement complet |
| `make down` | Arrête les conteneurs de développement |
| `make logs` | Affiche les journaux des conteneurs |
| `make lint` | Contrôle du style : ruff, ESLint, Prettier, types de l'API (`tsc`) |
| `make format` | Formate le code : ruff, Prettier |
| `make test` | Tests : pytest, Vitest |
| `make schema` | Régénère le schéma OpenAPI (`backend/openapi.yaml`) et les types de l'API du front |
| `make audit` | Audit des dépendances : pip-audit, npm audit |
| `make hooks` | Installe les hooks Git (déjà fait par `make install`) |
| `make fix-generated` | Après un conflit de fusion : régénère lockfiles, schéma OpenAPI et types du front (voir « Résoudre un conflit ») |
| `make redo-migrations` | Refait les migrations Django de la branche par-dessus `develop` (voir « Résoudre un conflit ») |

Après tout changement de l'API, lancez `make schema` et committez `backend/openapi.yaml` et `frontend/src/api/generated/` dans la même pull request : la CI échoue sinon.

## Hooks Git

`make install` (ou `make hooks`) installe les hooks définis dans [`.pre-commit-config.yaml`](.pre-commit-config.yaml). Ils tournent tout seuls :

| Moment | Contrôles |
| --- | --- |
| Avant chaque **commit** | **Secrets** (gitleaks, sur les changements indexés) ; marqueurs de conflit oubliés ; commit direct sur `develop` ou `main` interdit ; fichiers de plus de 1 Mo ; YAML, JSON et TOML valides ; espaces et fins de ligne ; ruff (back) ; Prettier et ESLint (front) |
| Avant chaque **push** | **Secrets dans tous les commits poussés**, y compris ceux faits avec `--no-verify` |

Les hooks qui corrigent (ruff, Prettier, espaces) modifient les fichiers et arrêtent le commit : relisez, ajoutez les corrections (`git add`) et recommitez. La première installation prend environ une minute (gitleaks est compilé une fois pour toutes).

**Ne contournez pas les hooks** (`--no-verify`) : CI-Merge relance les mêmes contrôles et scanne **tout l'historique** à la recherche de secrets ; une pull request qui échoue ne peut pas être fusionnée. Un secret détecté après un push est considéré comme compromis (CONVENTIONS.md §6) : il faut le révoquer et le remplacer, supprimer le commit ne suffit pas.

Pour lancer tous les contrôles à la main : `pre-commit run --all-files`.

## Dépendances

- **Back-end** : déclarées avec des versions exactes dans [`backend/pyproject.toml`](backend/pyproject.toml), verrouillées dans `backend/uv.lock` par [uv](https://docs.astral.sh/uv/). uv ne retient que des versions publiées depuis plus de deux semaines (`exclude-newer`).
- **Front-end** : versions exactes dans [`frontend/package.json`](frontend/package.json), verrouillées dans `frontend/package-lock.json`.

Toute dépendance ajoutée est justifiée dans la pull request et doit passer l'audit de la CI.

### Outils locaux facultatifs

Pour que votre éditeur (autocomplétion, ruff) utilise l'environnement Python du back-end, installez [uv](https://docs.astral.sh/uv/getting-started/installation/) puis lancez `cd backend && uv sync`. uv télécharge lui-même Python 3.12 dans `backend/.venv`.

## Intégration continue

Le workflow GitHub Actions **CI-Merge** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) se lance sur chaque pull request, avant la fusion : s'il échoue, on corrige avant de fusionner. Il vérifie :

- **Back-end**, si `backend/` change : ruff, pytest (avec PostgreSQL), contrôle des réglages de production (`check --deploy`), migrations manquantes, pip-audit, construction de l'image Docker de l'API ;
- **Front-end**, si `frontend/` change : ESLint, Prettier, types de l'API, Vitest, build, npm audit ;
- **Toujours** : vérification que le schéma OpenAPI et les types générés pour le front (`frontend/src/api/generated/schema.d.ts`) sont à jour ;
- **Toujours** : les hooks pre-commit sur tous les fichiers et la recherche de secrets dans tout l'historique Git (voir « Hooks Git »).

Le job **CI OK** regroupe tous les résultats : c'est le contrôle à rendre obligatoire sur `develop` et `main`. CI-Merge tourne aussi après chaque fusion sur ces deux branches.

## Branches et livraison

### Schéma du flux

```text
Développement
  feature/… ──PR, squash──▶ develop ──PR, merge commit──▶ main

Livraison
  main ── vX.Y.Z-rc.1 ──▶ recette
   │      (anomalie : correction sur develop, fusion dans main, puis vX.Y.Z-rc.2)
   │
   └─ recette validée : release/vX.Y.Z créée depuis le commit de la dernière rc
                         └── vX.Y.Z (même commit que cette rc) ──▶ production

Correctif urgent
  vX.Y.(Z-1) ──▶ release/vX.Y.Z ── correction ── vX.Y.Z-rc.N ──▶ recette
                                                  └── vX.Y.Z (même commit) ──▶ production
```

### Modes de fusion

| Pull request | Mode de fusion |
| --- | --- |
| Branche de travail → `develop` | **Squash** : un commit par tâche |
| `develop` → `main` | **Merge commit** : jamais de squash, sinon `develop` et `main` divergent et la pull request suivante affiche des conflits et des changements déjà livrés |

`main` n'accepte que des pull requests venant de `develop`. Le workflow **Main PR source** ([`.github/workflows/main-pr-source.yml`](.github/workflows/main-pr-source.yml)) fait échouer le contrôle obligatoire `Source is develop` pour toute autre branche.

### Workflow Release

Le workflow **Release** ([`.github/workflows/release.yml`](.github/workflows/release.yml)) contrôle chaque étiquette et chaque branche de release avec [`.github/scripts/check-release-ref.sh`](.github/scripts/check-release-ref.sh). Si une règle n'est pas respectée, il échoue avec un message qui explique pourquoi.

| Événement | Règle contrôlée | Effet |
| --- | --- | --- |
| Étiquette `vX.Y.Z-rc.N` | Posée sur un commit de `main` ; correctif urgent : sur `release/vX.Y.Z` créée depuis l'étiquette `vX.Y.(Z-1)` | Contrôles de CI-Merge, construction de l'image de l'API et du front, déploiement en **recette** |
| Push sur `release/vX.Y.Z` | Nom au format `release/vX.Y.Z` | Contrôles de CI-Merge et construction |
| Étiquette `vX.Y.Z` | Posée sur `release/vX.Y.Z`, **sur le même commit** qu'une étiquette `vX.Y.Z-rc.N` existante | Contrôles, construction, déploiement en **production** |

> **Squelette** : les déploiements ne sont pas encore implémentés (étape infra). Ces jobs affichent un avertissement et ne déploient rien.

### Réglages à faire sur GitHub

Un administrateur du dépôt les fait une fois, dans *Settings* :

1. **Protection de `develop` et `main`** (*Rules → Rulesets*) : pull request obligatoire, contrôle **`CI-Merge / CI OK`** obligatoire, pas de push direct.
2. **Modes de fusion** (*General → Pull Requests*) : autoriser la fusion en **squash** et en **merge commit**.
3. **Étiquettes `v*`** (*Rules → Rulesets*, cible « Tags ») : ruleset qui réserve la création, la modification et la suppression des étiquettes au Lead dev et au MOE.
4. **Environnement `production`** (*Environments*) : **relecteurs obligatoires**. Le déploiement attend une validation humaine, même avec la bonne étiquette.

Sur un dépôt privé, les rulesets et les relecteurs obligatoires d'un environnement demandent une offre GitHub payante (Team ou plus).

## Résoudre un conflit

### Être prévenu tôt

Le workflow **PR conflicts** ([`.github/workflows/pr-conflicts.yml`](.github/workflows/pr-conflicts.yml)) vérifie les pull requests ouvertes à chaque fusion sur `develop`, `main` ou une branche de release, et à chaque mise à jour d'une pull request. Il ne modifie jamais le code ; il ajoute une étiquette et un commentaire qui explique quoi faire :

| Étiquette | Signification |
| --- | --- |
| `conflit` | Git ne peut pas fusionner la pull request dans sa branche cible |
| `conflit-migration` | La pull request et sa branche cible ont chacune ajouté des migrations à la même app : Git fusionne sans rien dire, mais Django refuserait de migrer (deux migrations « têtes ») |

Les étiquettes disparaissent d'elles-mêmes une fois le problème corrigé. Le plus simple reste d'éviter les conflits : branches courtes, mises à jour souvent avec `develop` (bouton **Update branch** de la pull request).

### Mettre sa branche à jour

```bash
git fetch origin
git merge origin/develop
```

Puis, selon les fichiers en conflit :

| Fichier en conflit | Que faire |
| --- | --- |
| Code, `package.json`, `pyproject.toml` | Résoudre à la main, en gardant les changements des deux côtés quand c'est possible |
| `frontend/package-lock.json`, `backend/uv.lock` | **Ne jamais les corriger à la main** : une fois le reste résolu, lancer `make fix-generated` |
| `backend/openapi.yaml`, `frontend/src/api/generated/schema.d.ts` | Idem : `make fix-generated` les régénère |
| Migrations Django (étiquette `conflit-migration`) | `make redo-migrations` |

### `make fix-generated` : lockfiles, schéma et types

À lancer une fois les conflits de code résolus (le script refuse sinon). Pour chaque fichier généré en conflit :

- les lockfiles repartent de la version de `develop` et sont recalculés à partir de vos `package.json` et `pyproject.toml` (en respectant la règle des deux semaines) ;
- le schéma OpenAPI et les types du front sont réexportés (`make schema`).

Les fichiers régénérés sont ajoutés à l'index ; il reste à relire (`git diff --cached`) puis à terminer la fusion (`git commit`). Pour une autre base que `develop` : `make fix-generated BASE=origin/main`.

La CI vérifie de son côté que les lockfiles correspondent aux manifestes (`npm ci`, `uv lock --check`) : un lockfile mal fusionné ne passe pas.

### `make redo-migrations` : migrations en conflit

Les conventions interdisent `makemigrations --merge` : on refait ses migrations par-dessus celles de `develop`.

1. Mettre la branche à jour : `git fetch origin && git merge origin/develop` (le script refuse tant que ce n'est pas fait).
2. `make redo-migrations` : supprime les migrations ajoutées par la branche et les régénère pour les mêmes apps, à la suite des migrations de `develop`.
3. Relire les nouvelles migrations, puis les committer.

Une migration de données écrite à la main (`RunPython`, `RunSQL`) n'est jamais supprimée : le script s'arrête et demande de la renuméroter à la main (renommer le fichier et mettre à jour ses `dependencies`).

## Dépannage

- **`Missing .env file`** : lancez `cp .env.example .env`.
- **`EBADENGINE` pendant `npm ci`** : la version de Node n'est pas la bonne ; lancez `nvm use` à la racine du dépôt (Windows : `fnm use`).
- **Windows : « l'exécution de scripts est désactivée sur ce système »** : la stratégie d'exécution bloque `make.ps1`. Lancez une fois `powershell -ExecutionPolicy Bypass -File infra\scripts\setup.ps1`, qui l'autorise pour votre utilisateur. Si votre organisation l'impose, le script vous le dit : voyez avec le service informatique.
- **Port 8000 ou 5173 déjà utilisé** : arrêtez le service qui l'occupe, ou un ancien `make dev` resté ouvert.
- **Fichiers appartenant à `root` dans `backend/`** : les conteneurs utilisent votre identifiant (`HOST_UID`, fourni par le Makefile). Lancez les commandes Docker via `make` plutôt qu'à la main.

## Documentation

- [CONVENTIONS.md](CONVENTIONS.md) : règles de code, de Git et de sécurité
- [docs/](docs/) : documentation technique et décisions d'architecture
- [infra/README.md](infra/README.md) : environnement de développement et production à venir
