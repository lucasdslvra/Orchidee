# 0002 — Développement sous Windows en PowerShell

| Statut | Date | Auteur |
| --- | --- | --- |
| Proposée | 01/12/2026 | Lead dev |

## Contexte

Une partie de l'équipe travaille sous Windows. Jusqu'ici, le README imposait de travailler dans WSL 2 : les commandes communes passent par `make`, et le Makefile et les scripts de `infra/scripts/` sont écrits pour bash (`id -u`, `grep`, `awk`, `test`, scripts `.sh`). Sous PowerShell, ni `make` ni ces commandes ne fonctionnent.

L'objectif est qu'un développeur Windows installe et utilise le projet depuis PowerShell, sans WSL à manipuler, sans make et sans bash.

## Décision

| Sujet | Choix | Justification |
| --- | --- | --- |
| Commandes communes | `make.ps1` à la racine, mêmes cibles que le Makefile : `.\make.ps1 <cible>` | Aucun outil à installer en plus ; la documentation reste « même commande, autre lanceur ». |
| Scripts bash | `fix-generated` et `redo-migrations` réécrits en PowerShell dans `make.ps1` | Ils ne dépendent alors plus de bash. |
| Référence | Le Makefile reste la référence (Linux, macOS, CI) | La CI ne change pas. |
| Version de PowerShell | Windows PowerShell 5.1 (livré avec Windows), compatible PowerShell 7 | Rien à installer pour lancer les scripts. |
| Installation des prérequis | `infra/scripts/setup.ps1`, avec winget | winget est livré avec Windows 10 et 11. |
| Node | fnm (`Schniz.fnm`) plutôt que nvm-windows | Lit `.nvmrc`, change de version à l'entrée du dossier, sans droits administrateur (nvm-windows en demande pour `nvm use`). |
| pre-commit | Installé avec uv (`uv tool install`) plutôt que pipx | uv télécharge son propre Python : pas de Python à installer à la main. C'est déjà l'outil du back-end. |
| Docker | Docker Desktop, moteur WSL 2 | Seule option pour des conteneurs Linux sous Windows ; WSL reste en arrière-plan, le développeur n'y travaille pas. |
| Stratégie d'exécution | `RemoteSigned` pour l'utilisateur courant, posée par `setup.ps1` | Valeur par défaut de Windows Server et de PowerShell 7 : les scripts locaux s'exécutent, ceux téléchargés doivent être signés. |

WSL 2 reste possible : `infra/scripts/setup.sh` le gère, et il offre de meilleures performances pour le back-end.

## Alternatives écartées

- **WSL 2 obligatoire** (situation actuelle) : demande de travailler dans un terminal Linux, ce qui freine une partie de l'équipe.
- **Git Bash** : le Makefile fonctionnerait presque tel quel, mais il faut installer make et travailler dans un terminal bash : ce n'est pas du PowerShell.
- **Lanceur de commandes multiplateforme unique** (scripts Node ou PowerShell 7 partout) : une seule version à maintenir, mais il faut réécrire tout l'outillage actuel et changer la CI, pour un gain qui ne vaut pas ce coût à l'étape 1.

## Conséquences

- **Deux lanceurs à maintenir** : toute cible ajoutée ou modifiée dans le Makefile, ou tout changement de `fix-generated.sh` ou `redo-migrations.sh`, se reporte dans `make.ps1`. Le Makefile et `AGENTS.md` le rappellent. La relecture vérifie ce point.
- **Rechargement automatique de l'API plus lent** sous Windows natif : le conteneur lit le code du back-end sur le disque Windows.
- **Hooks Git** : les hooks Prettier, ESLint et gitleaks au push lancent `bash -c`. Un commit fait avec Git for Windows les exécute avec le bash fourni par Git. En revanche, `pre-commit run --all-files` lancé directement depuis PowerShell risque de ne pas trouver bash. À vérifier sur un poste Windows. Si c'est confirmé, réécrire ces hooks sans bash, ce qui est une modification de `.pre-commit-config.yaml` à relire.
- **Pas de contrôle automatique de `make.ps1`** pour l'instant. Une suite possible : un job de CI sur `windows-latest` qui lance au moins `.\make.ps1 lint-front` et `test-front`. Les conteneurs Linux n'y tournent pas, donc les cibles du back-end resteraient non testées.

## À valider avant d'accepter

Sur un poste Windows neuf, avec un compte sans droits administrateur permanents :

1. `setup.ps1 -Check`, puis `setup.ps1`, jusqu'à ce qu'il ne reste plus rien à faire ;
2. `.\make.ps1 dev`, puis l'application sur <http://localhost:5173/> ;
3. `.\make.ps1 lint`, `test`, `schema` et `audit` ;
4. un commit et un push, pour vérifier que les hooks fonctionnent ;
5. `fix-generated` et `redo-migrations` sur une branche de test en conflit.
