#!/usr/bin/env bash
# After a merge or rebase conflict, regenerates the generated files instead of fixing them
# by hand. Run it once the code conflicts (package.json and pyproject.toml included) are
# resolved:
#   - lockfiles restart from the base branch version and are recomputed from the manifests
#     of the current branch (uv: exclude-newer rule; npm: --before, two weeks ago);
#   - the OpenAPI schema and the front-end API types are exported again (make schema).
# Regenerated files are staged; nothing is committed.
#
# Usage: make fix-generated [BASE=origin/develop]
# Environment: BACKEND_RUN (set by the Makefile).
set -euo pipefail

BASE="${BASE:-origin/develop}"
: "${BACKEND_RUN:?run this script through 'make fix-generated'}"

cd "$(git rev-parse --show-toplevel)"

NPM_LOCK="frontend/package-lock.json"
UV_LOCK="backend/uv.lock"
SCHEMA_FILES=("backend/openapi.yaml" "frontend/src/api/generated/schema.d.ts")
GENERATED=("$NPM_LOCK" "$UV_LOCK" "${SCHEMA_FILES[@]}")

conflicted="$(git diff --name-only --diff-filter=U)"
if [ -z "$conflicted" ]; then
  echo "No conflicted file: nothing to regenerate."
  exit 0
fi

code_conflicts="$(grep -vxF -f <(printf '%s\n' "${GENERATED[@]}") <<< "$conflicted" || true)"
if [ -n "$code_conflicts" ]; then
  echo "Resolve the code conflicts first, then run 'make fix-generated' again:"
  while IFS= read -r file; do echo "  $file"; done <<< "$code_conflicts"
  exit 1
fi

git rev-parse --verify --quiet "$BASE^{commit}" > /dev/null ||
  { echo "Unknown base '$BASE': run 'git fetch origin' (or pass BASE=...)."; exit 1; }

is_conflicted() { grep -qxF "$1" <<< "$conflicted"; }
regenerated=()

if is_conflicted "$NPM_LOCK"; then
  echo "== $NPM_LOCK: restarting from $BASE, then npm install --package-lock-only"
  git show "$BASE:$NPM_LOCK" > "$NPM_LOCK"
  before="$(node -e 'console.log(new Date(Date.now() - 14 * 864e5).toISOString())')"
  (cd frontend && npm install --package-lock-only --no-audit --no-fund --before="$before")
  regenerated+=("$NPM_LOCK")
fi

if is_conflicted "$UV_LOCK"; then
  echo "== $UV_LOCK: restarting from $BASE, then uv lock"
  git show "$BASE:$UV_LOCK" > "$UV_LOCK"
  # Subshell: BACKEND_RUN may start with "cd backend" (native mode).
  (eval "$BACKEND_RUN uv lock")
  regenerated+=("$UV_LOCK")
fi

for file in "${SCHEMA_FILES[@]}"; do
  if is_conflicted "$file"; then
    echo "== OpenAPI schema and API types: make schema"
    make schema
    regenerated+=("${SCHEMA_FILES[@]}")
    break
  fi
done

git add -- "${regenerated[@]}"
echo
echo "Regenerated and staged:"
printf '  %s\n' "${regenerated[@]}"
if [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; then
  echo "Next: check 'git diff --cached', then 'git rebase --continue'."
else
  echo "Next: check 'git diff --cached', then 'git commit'."
fi
