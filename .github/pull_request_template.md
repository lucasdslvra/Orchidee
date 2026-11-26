<!--
Titre de la pull request : au format d'un commit (Conventional Commits), par exemple
feat(back): add prefix hashes for encrypted name search
Il devient le message du commit final (fusion en squash).
-->

## Changement

<!-- Ce qui change et pourquoi, en quelques lignes. -->

Tâche Coda : T

## Tests réalisés

<!-- Tests automatiques ajoutés ou modifiés, vérifications manuelles effectuées. -->

- [ ] `make lint` et `make test` passent en local
- [ ] Schéma OpenAPI et client régénérés (`make schema`) si l'API change

## Impact sur la base de données

- [ ] Aucune migration
- [ ] Migration de schéma (relue, réversible si possible)
- [ ] Migration de données (séparée de la migration de schéma)

<!-- Détails : tables touchées, volume, réversibilité. -->

## Impact sur la sécurité et les droits

<!--
Nouveaux droits, règles modifiées, champs protégés exposés ou journalisés,
nouvelle dépendance (justifiée, audit de la CI au vert).
Écrire « Aucun » si rien ne change.
-->

## Capture

<!--
Obligatoire pour toute modification visible.
DONNÉES FICTIVES UNIQUEMENT : aucune donnée réelle, même anonymisée à la main.
-->
