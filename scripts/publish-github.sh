#!/usr/bin/env bash
# Publish the current tracked tree of fab-studio to a public GitHub mirror without leaking
# private git history, internal domains, local home paths, or secrets.
#
# Usage:
#   bash scripts/publish-github.sh [--dry-run] [--message "Release summary"]
set -euo pipefail

DRY_RUN=0
COMMIT_MSG=""
GITHUB_REMOTE="${GITHUB_REMOTE:-github}"
PUBLIC_BRANCH="${PUBLIC_BRANCH:-public}"
EXTRA_DENYLIST="${EXTRA_DENYLIST:-.local-leak-patterns}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --message|-m)
      COMMIT_MSG="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: Working tree has uncommitted changes. Commit or stash before publishing." >&2
  exit 1
fi

# 1. Generic privacy and secret scan across all tracked files at HEAD (excluding uv.lock URLs).
GENERIC_REGEX='(BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{10,}|AKIA[0-9A-Z]{16}|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|(^|[^0-9])10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}([^0-9]|$)|(^|[^0-9])192\.168\.[0-9]{1,3}\.[0-9]{1,3}([^0-9]|$)|(^|[^0-9])172\.(1[6-9]|2[0-9]|3[0-1])\.[0-9]{1,3}\.[0-9]{1,3}([^0-9]|$)|gitlab\.[A-Za-z0-9.-]+)'

echo "==> Scanning tracked files for secrets, private IPs, local paths, and internal hosts"
TRACKED_FILES=()
while IFS= read -r -d '' f; do
  if [[ "$f" != "uv.lock" && "$f" != "scripts/publish-github.sh" ]]; then
    TRACKED_FILES+=("$f")
  fi
done < <(git ls-files -z)

if grep -nEi "$GENERIC_REGEX" "${TRACKED_FILES[@]}"; then
  echo "ERROR: Generic privacy/secret pattern matched tracked files above. Aborting publish." >&2
  exit 1
fi

# Optional local untracked denylist file (one extended regex per non-comment line).
if [[ -f "$EXTRA_DENYLIST" ]]; then
  echo "==> Applying extra local denylist from $EXTRA_DENYLIST"
  while IFS= read -r pat; do
    [[ -z "$pat" || "$pat" == \#* ]] && continue
    if grep -nEi "$pat" "${TRACKED_FILES[@]}"; then
      echo "ERROR: Local denylist pattern '$pat' matched tracked files. Aborting publish." >&2
      exit 1
    fi
  done < "$EXTRA_DENYLIST"
fi

# 2. Verify no private/untracked files slipped into HEAD tree and ensure public branch is orphan.
SOURCE_TREE="$(git rev-parse HEAD^{tree})"
SOURCE_SHA="$(git rev-parse --short HEAD)"
if [[ -z "$COMMIT_MSG" ]]; then
  COMMIT_MSG="Publish fab-studio snapshot (clean public mirror)"
fi

if git show-ref --verify --quiet "refs/heads/$PUBLIC_BRANCH"; then
  # Guard: public branch must NEVER have the private main root commit in its ancestry.
  if git merge-base --is-ancestor "refs/heads/$PUBLIC_BRANCH" HEAD 2>/dev/null || \
     git merge-base --is-ancestor HEAD "refs/heads/$PUBLIC_BRANCH" 2>/dev/null; then
    echo "ERROR: Branch '$PUBLIC_BRANCH' shares history with private HEAD. Refusing to push." >&2
    exit 1
  fi
  PARENT_ARGS=(-p "refs/heads/$PUBLIC_BRANCH")
  CURRENT_PUB_TREE="$(git rev-parse "refs/heads/$PUBLIC_BRANCH^{tree}")"
  if [[ "$CURRENT_PUB_TREE" == "$SOURCE_TREE" ]]; then
    echo "==> Public branch '$PUBLIC_BRANCH' tree is already identical to HEAD ($SOURCE_SHA)."
    NEW_COMMIT="$(git rev-parse "refs/heads/$PUBLIC_BRANCH")"
  else
    NEW_COMMIT="$(git commit-tree "$SOURCE_TREE" "${PARENT_ARGS[@]}" -m "$COMMIT_MSG")"
    git update-ref "refs/heads/$PUBLIC_BRANCH" "$NEW_COMMIT"
    echo "==> Updated orphan branch '$PUBLIC_BRANCH' -> ${NEW_COMMIT:0:7}"
  fi
else
  NEW_COMMIT="$(git commit-tree "$SOURCE_TREE" -m "$COMMIT_MSG")"
  git update-ref "refs/heads/$PUBLIC_BRANCH" "$NEW_COMMIT"
  echo "==> Created clean orphan branch '$PUBLIC_BRANCH' -> ${NEW_COMMIT:0:7}"
fi

# 3. Final check: confirm zero shared commits between private main and public branch.
COMMON="$(git merge-base "refs/heads/$PUBLIC_BRANCH" HEAD 2>/dev/null || true)"
if [[ -n "$COMMON" ]]; then
  echo "ERROR: Common ancestor $COMMON detected between $PUBLIC_BRANCH and HEAD!" >&2
  exit 1
fi

echo "==> Leak audit passed (0 matches, 0 shared commits with private history)."
if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "==> Dry run complete; skipping push to remote '$GITHUB_REMOTE'."
  exit 0
fi

git push "$GITHUB_REMOTE" "refs/heads/$PUBLIC_BRANCH:refs/heads/main"
echo "==> Pushed clean public mirror to $GITHUB_REMOTE/main."
