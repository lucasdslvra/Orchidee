#!/usr/bin/env bash
# Redoes the Django migrations of the current branch on top of the base branch, as the
# conventions require (never 'makemigrations --merge'): deletes the migrations added by
# the branch, then generates them again for the same apps. Run it after updating the
# branch with the base branch (git merge or rebase).
# Hand-written data migrations (RunPython, RunSQL) are never deleted: the script stops
# and asks to renumber them by hand.
#
# Usage: make redo-migrations [BASE=origin/develop]
# Environment: BACKEND_RUN (set by the Makefile).
set -euo pipefail

BASE="${BASE:-origin/develop}"
: "${BACKEND_RUN:?run this script through 'make redo-migrations'}"

cd "$(git rev-parse --show-toplevel)"

git rev-parse --verify --quiet "$BASE^{commit}" > /dev/null ||
  { echo "Unknown base '$BASE': run 'git fetch origin' (or pass BASE=...)."; exit 1; }

if ! git merge-base --is-ancestor "$BASE" HEAD; then
  echo "This branch does not contain the latest $BASE yet. Update it first:"
  echo "  git fetch origin && git merge $BASE"
  exit 1
fi

if [ -n "$(git status --porcelain -- backend/apps)" ]; then
  echo "backend/apps has uncommitted changes: commit them first."
  exit 1
fi

# Plain loops rather than mapfile: macOS ships bash 3.2.
added=()
while IFS= read -r file; do
  added+=("$file")
done < <(git diff --name-only --diff-filter=A "$BASE...HEAD" -- 'backend/apps/*/migrations/[0-9]*.py')
if [ "${#added[@]}" -eq 0 ]; then
  echo "This branch adds no migration: nothing to redo."
  exit 0
fi

data_migrations="$(grep -lE 'RunPython|RunSQL' -- "${added[@]}" || true)"
if [ -n "$data_migrations" ]; then
  echo "Hand-written data migrations cannot be regenerated. Renumber them by hand"
  echo "(rename the file and update its 'dependencies' to the latest migration of $BASE):"
  while IFS= read -r file; do echo "  $file"; done <<< "$data_migrations"
  exit 1
fi

apps=()
while IFS= read -r app; do
  apps+=("$app")
done < <(printf '%s\n' "${added[@]}" | cut -d/ -f3 | sort -u)

echo "Deleting the migrations added by this branch:"
printf '  %s\n' "${added[@]}"
rm -- "${added[@]}"

echo "Generating them again for: ${apps[*]}"
# Subshell: BACKEND_RUN may start with "cd backend" (native mode).
(eval "$BACKEND_RUN python manage.py makemigrations ${apps[*]}")

echo
git status --short -- backend/apps
echo "Next: review the new migrations, then commit them (the old ones stay in Git history)."
