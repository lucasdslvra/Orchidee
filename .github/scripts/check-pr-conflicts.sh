#!/usr/bin/env bash
# Flags open pull requests that conflict with their base branch, as soon as the conflict
# appears, with a label and a comment for the author. Never changes code.
#   - "conflit": Git cannot merge the pull request into its base branch;
#   - "conflit-migration": the pull request and its base branch both added Django migrations
#     to the same app since they diverged. Git merges both files without complaining, but
#     Django then sees two leaf migrations and refuses to migrate.
# Labels are removed once the conflict is gone.
#
# Usage:
#   check-pr-conflicts.sh                       check pull requests (environment below)
#   check-pr-conflicts.sh migration-apps B H    print apps whose migrations conflict between
#                                               refs B (base) and H (head), one per line
# Environment: GH_TOKEN, GITHUB_REPOSITORY, EVENT_NAME, PR_NUMBER (pull_request events),
# PUSHED_BRANCH and PUSHED_SHA (push events). Needs the full history.
set -euo pipefail

GIT_LABEL="conflit"
MIGRATION_LABEL="conflit-migration"
MIGRATIONS='backend/apps/*/migrations/[0-9]*.py'

# Apps where both sides added migrations since their merge base.
migration_apps() {
  local base="$1" head="$2"
  comm -12 \
    <(git diff --name-only --diff-filter=A "$head...$base" -- "$MIGRATIONS" | cut -d/ -f3 | sort -u) \
    <(git diff --name-only --diff-filter=A "$base...$head" -- "$MIGRATIONS" | cut -d/ -f3 | sort -u)
}

if [ "${1:-}" = "migration-apps" ]; then
  migration_apps "$2" "$3"
  exit 0
fi

repo="$GITHUB_REPOSITORY"

ensure_label() {
  gh api "repos/$repo/labels/$1" --silent 2>/dev/null ||
    gh api "repos/$repo/labels" -f name="$1" -f color="$2" -f description="$3" --silent
}

has_label() {
  local labels
  # Captured first: with pipefail, an early-exiting "grep -q" would fail the pipeline.
  labels="$(gh api "repos/$repo/issues/$1/labels" --jq '.[].name')"
  grep -qxF "$2" <<< "$labels"
}

# Adds the label and comments, only the first time, so that authors are not spammed.
flag() {
  local number="$1" label="$2" body="$3"
  if ! has_label "$number" "$label"; then
    gh api "repos/$repo/issues/$number/labels" -f "labels[]=$label" --silent
    gh api "repos/$repo/issues/$number/comments" -f body="$body" --silent
    echo "#$number: $label added."
  fi
}

unflag() {
  local number="$1" label="$2"
  if has_label "$number" "$label"; then
    gh api -X DELETE "repos/$repo/issues/$number/labels/$label" --silent
    echo "#$number: $label removed."
  fi
}

# GitHub computes mergeability in the background: wait until it is known.
mergeable() {
  local value
  for _ in $(seq 1 10); do
    value="$(gh api "repos/$repo/pulls/$1" --jq '.mergeable')"
    if [ "$value" != "null" ]; then
      echo "$value"
      return
    fi
    sleep 6
  done
  echo "unknown"
}

ensure_label "$GIT_LABEL" "d73a4a" "En conflit avec la branche cible"
ensure_label "$MIGRATION_LABEL" "e99695" "Migrations Django à refaire après mise à jour de la branche"

if [ "$EVENT_NAME" = "pull_request" ]; then
  numbers="$PR_NUMBER"
  origin="la dernière mise à jour"
else
  numbers="$(gh api "repos/$repo/pulls?state=open&base=$PUSHED_BRANCH&per_page=100" --jq '.[].number')"
  origin="le commit ${PUSHED_SHA:0:7}"
fi

for number in $numbers; do
  base="$(gh api "repos/$repo/pulls/$number" --jq '.base.ref')"
  git fetch --quiet origin "+refs/heads/$base:refs/remotes/origin/$base" "+refs/pull/$number/head:refs/remotes/pr/$number"

  case "$(mergeable "$number")" in
    false)
      flag "$number" "$GIT_LABEL" "**Conflit avec \`$base\`** depuis $origin. Pour le résoudre :

\`\`\`bash
git fetch origin && git merge origin/$base
# résoudre les conflits de code, puis :
make fix-generated   # lockfiles, schéma OpenAPI et types du front
\`\`\`

Détails : README, section « Résoudre un conflit »."
      ;;
    true) unflag "$number" "$GIT_LABEL" ;;
    *) echo "#$number: mergeability still unknown, skipped." ;;
  esac

  apps="$(migration_apps "origin/$base" "pr/$number" | paste -sd ',' - | sed 's/,/, /g')"
  if [ -n "$apps" ]; then
    flag "$number" "$MIGRATION_LABEL" "**Migrations à refaire** : \`$base\` a reçu de nouvelles migrations dans : $apps. Fusionnées telles quelles, Django refuserait de migrer (deux migrations « têtes » dans la même app).

\`\`\`bash
git fetch origin && git merge origin/$base
make redo-migrations   # supprime les migrations de la branche et les régénère par-dessus $base
\`\`\`

Détails : README, section « Résoudre un conflit »."
  else
    unflag "$number" "$MIGRATION_LABEL"
  fi
done
