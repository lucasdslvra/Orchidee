#!/usr/bin/env bash
# Checks that a release branch or tag follows the release flow (README.md, "Release"),
# then writes the version and the target stage (build, recette or production) to
# $GITHUB_OUTPUT.
#
# Environment: REF_TYPE (branch or tag), REF_NAME, GITHUB_SHA, GITHUB_OUTPUT.
# Needs the full history, the remote branches (origin/*) and all tags.
set -euo pipefail

fail() {
  echo "::error::$*"
  exit 1
}

output() {
  echo "version=$1" >> "$GITHUB_OUTPUT"
  echo "stage=$2" >> "$GITHUB_OUTPUT"
  echo "$REF_TYPE $REF_NAME accepted: version $1, stage $2."
}

# True when commit $1 is reachable from ref $2 (and $2 exists).
is_in() {
  git rev-parse --verify --quiet "$2^{commit}" > /dev/null && git merge-base --is-ancestor "$1" "$2"
}

semver='v([0-9]+)\.([0-9]+)\.([0-9]+)'

# Push on a release branch: checks and build only.
if [ "$REF_TYPE" = "branch" ]; then
  if [[ ! "$REF_NAME" =~ ^release/($semver)$ ]]; then
    fail "Release branches are named release/vX.Y.Z (got '$REF_NAME')."
  fi
  output "${BASH_REMATCH[1]}" build
  exit 0
fi

# Release candidate: vX.Y.Z-rc.N on main, or on a hotfix branch created from vX.Y.(Z-1).
if [[ "$REF_NAME" =~ ^($semver)-rc\.[0-9]+$ ]]; then
  version="${BASH_REMATCH[1]}"
  major="${BASH_REMATCH[2]}"
  minor="${BASH_REMATCH[3]}"
  patch="${BASH_REMATCH[4]}"

  if is_in "$GITHUB_SHA" origin/main; then
    output "$REF_NAME" recette
    exit 0
  fi

  if ((patch > 0)); then
    previous="v$major.$minor.$((patch - 1))"
    if is_in "$GITHUB_SHA" "origin/release/$version" && is_in "refs/tags/$previous" "$GITHUB_SHA"; then
      output "$REF_NAME" recette
      exit 0
    fi
    fail "Tag $REF_NAME must point to a commit of main or, for an urgent fix, to a commit of" \
      "release/$version created from production tag $previous."
  fi
  fail "Tag $REF_NAME must point to a commit of main."
fi

# Production: vX.Y.Z on release/vX.Y.Z, on the same commit as one of its release candidates.
if [[ "$REF_NAME" =~ ^$semver$ ]]; then
  version="$REF_NAME"

  if ! is_in "$GITHUB_SHA" "origin/release/$version"; then
    fail "Tag $version must point to a commit of branch release/$version."
  fi

  rc_pattern="^${version//./\\.}-rc\.[0-9]+$"
  candidates="$(git tag --list "$version-rc.*" | grep -E "$rc_pattern" || true)"
  if [ -z "$candidates" ]; then
    fail "No release candidate exists for $version: tag and validate $version-rc.N in staging first."
  fi

  if ! git tag --list "$version-rc.*" --points-at "$GITHUB_SHA" | grep -qE "$rc_pattern"; then
    existing="$(for tag in $candidates; do printf '%s (%s) ' "$tag" "$(git rev-parse --short "$tag^{commit}")"; done)"
    fail "Tag $version ($(git rev-parse --short "$GITHUB_SHA")) must point to the same commit as" \
      "a validated release candidate. Existing candidates: ${existing% }."
  fi

  output "$version" production
  exit 0
fi

fail "Release tags are vX.Y.Z-rc.N or vX.Y.Z (got '$REF_NAME')."
