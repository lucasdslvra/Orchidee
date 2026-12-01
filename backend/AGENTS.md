# AGENTS.md — back-end

Règles pour travailler dans `backend/`. Elles complètent le [AGENTS.md racine](../AGENTS.md), qui reste valable ici. Détail complet : [CONVENTIONS.md §4](../CONVENTIONS.md#4-back-end-python--django).

## Pile

Django 5.2, Django REST Framework, django-q2 (tâches de fond), django-rules (droits), drf-spectacular (schéma OpenAPI), django-simple-history, pytest-django. Python 3.12, dépendances gérées par uv. Les commandes tournent dans le conteneur `api` via `make`.

## Structure d'une app

| Fichier | Rôle |
| --- | --- |
| `models.py` | Modèles et choix |
| `services.py` | **Règles métier**, et seulement ici |
| `views.py` | ViewSets : lire la requête, appeler un service, renvoyer la réponse |
| `serializers.py` | Entrées et sorties de l'API, sans règle métier |
| `rules.py` | Règles de droits (django-rules) |
| `tasks.py` | Tâches de fond : elles appellent des services, sans logique propre |
| `tests/` | `factories.py`, `test_rules.py`, `test_services.py`, `test_api.py` |

- Pas de signal Django pour une règle métier : appel explicite d'un service.
- Route technique sans module (comme `/api/v1/health/`) : dans `backend/config/`. Pas d'app `core` ou `common`.
- Annotations de type et docstring courte sur les fonctions publiques des services.

## Modèles et migrations

- Champs protégés (nom, prénom, coordonnées, date de naissance, mobilité, représentants légaux) : **uniquement** les types de champs chiffrés du module commun. Ne réécrivez jamais le chiffrement ni les empreintes de recherche.
- Aucun champ médical, même en texte libre. La seule donnée de santé est la mobilité de l'enfant.
- Montants en `DecimalField`, jamais `float`. Dates avec fuseau, stockées en UTC.
- Clé étrangère vers une autre app sous forme de chaîne : `models.ForeignKey("people.Person", ...)`, sans importer le modèle.
- Modèles suivis par l'historique : `HistoricalRecords()`.
- Choix en `TextChoices`, valeur en anglais, libellé en français : `CANCELLED = "cancelled", "Annulé"`.
- Migrations générées par `makemigrations`, **juste avant la fusion**, sur une branche à jour avec `develop`. Migration de données séparée d'une migration de schéma. Pas de SQL brut sans accord du développeur (relecture du MOE).

## API

- Routes sous `/api/v1/`, ressources au pluriel en kebab-case : `/api/v1/expense-reports/`. JSON en `snake_case`.
- Listes paginées (50 par page) et filtrables.
- Chaque vue déclare ses `permission_classes`. `get_queryset()` filtre toujours selon le rattachement de l'utilisateur : jamais tous les objets filtrés ensuite en Python.
- **Jamais `fields = "__all__"`** : chaque champ exposé est listé. Un champ protégé passe par un serializer dédié, réservé aux profils autorisés.
- Chaque vue est documentée pour drf-spectacular (`@extend_schema` si l'inférence ne suffit pas). Après tout changement : `make schema`.
- Changement incompatible de l'API : `!` dans le commit (`feat(back)!: …`), coordonné avec le front dans la même pull request.

## Configuration

- Réglages dans `config/settings/` : `base.py`, `dev.py`, `test.py`, `prod.py`.
- Tout ce qui varie selon l'environnement est lu avec django-environ. Nouvelle variable : ajoutée à `.env.example` dans le même changement, avec un commentaire et une valeur fictive.
- Aucune valeur sensible par défaut dans le code.

## Journaux

- Aucune donnée protégée dans les logs, les messages d'erreur, les exceptions, les notifications ou GlitchTip : journalisez des identifiants, pas des noms.
- La mobilité n'apparaît jamais dans un mail, un SMS ou une notification.

## Tests

- pytest-django, fichiers `test_*.py` dans `apps/<app>/tests/`, réglages `config.settings.test`, lancés par `make test`.
- Données issues des factories, uniquement fictives.
- **Chaque règle de droits a son test dans `test_rules.py`, cas refusé compris.**
- Chaque export est testé, avec les mêmes règles de droits que l'affichage.
- Brevo, HelloAsso et Mistral sont toujours simulés : aucun vrai mail, SMS ou appel externe.
