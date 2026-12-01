# Infrastructure

## Aujourd'hui : développement local

[`docker-compose.dev.yml`](docker-compose.dev.yml) décrit l'environnement de développement :

| Service | Rôle |
| --- | --- |
| `postgres` | PostgreSQL 17, données dans le volume `postgres-data`, contrôle de santé `pg_isready` |
| `api` | API Django (`runserver`, rechargement automatique), publiée sur `127.0.0.1:8000` uniquement |
| `worker` | Worker django-q2 (`qcluster`), file de tâches stockée dans PostgreSQL |

`api` et `worker` ne démarrent qu'une fois PostgreSQL prêt. Ils montent le dossier `backend/` et s'exécutent avec l'identifiant de l'utilisateur de la machine.

Le front tourne sur la machine (`npm run dev`), pas dans un conteneur.

On utilise ce fichier via le Makefile (`make dev`, `make down`, `make logs`), qui lui fournit le fichier `.env` de la racine. Voir le [README principal](../README.md).

## Scripts de développement

| Script | Commande | Rôle |
| --- | --- | --- |
| [`scripts/setup.sh`](scripts/setup.sh) | `make setup` | Installe les prérequis (Linux, macOS, WSL), puis le projet |
| [`scripts/setup.ps1`](scripts/setup.ps1) | `.\make.ps1 setup` | Même chose sous Windows, en PowerShell |
| [`scripts/fix-generated.sh`](scripts/fix-generated.sh) | `make fix-generated` | Après un conflit de fusion : régénère les lockfiles, le schéma OpenAPI et les types du front |
| [`scripts/redo-migrations.sh`](scripts/redo-migrations.sh) | `make redo-migrations` | Refait les migrations Django de la branche par-dessus `develop` |

Sous Windows, [`make.ps1`](../make.ps1) reprend les cibles du Makefile ; `fix-generated` et `redo-migrations` y sont réécrits en PowerShell. Un changement de l'un de ces scripts se reporte dans `make.ps1`.

Voir le [README principal](../README.md), section « Résoudre un conflit ».

## À venir : recette et production

Une étape ultérieure ajoutera ici :

- un **Docker Compose de production** à quatre conteneurs :
  - `caddy` : HTTPS automatique, sert le build du front et les fichiers statiques de Django, relaie `/api` et `/admin` vers l'API ;
  - `api` : image `prod` du [Dockerfile de l'API](../backend/Dockerfile), avec Gunicorn ;
  - `worker` : même image, commande `python manage.py qcluster` ;
  - `postgres` : PostgreSQL 17 ;
- la **configuration Caddy** (`Caddyfile`) : en-têtes de sécurité, politique de sécurité du contenu, transmission de `X-Forwarded-Proto` ;
- le **volume partagé des fichiers statiques** de Django (administration), servi par Caddy ;
- les **scripts de déploiement** depuis les étiquettes `vX.Y.Z-rc.N` (recette) et `vX.Y.Z` (production) ;
- les **scripts de sauvegarde et de restauration** de la base, avec un test de restauration régulier ;
- la **documentation d'exploitation** dans `docs/`.

Aucune donnée réelle n'est utilisée hors production (CONVENTIONS.md §6).
