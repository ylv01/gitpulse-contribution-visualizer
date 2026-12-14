#!/usr/bin/env bash
# Run in a disposable repository. Never check out or modify the caller's source tree.
set -euo pipefail
svg=$1
remote=$2
branch=gitpulse-output
test -s "$svg"
repo=$(mktemp -d)
trap 'rm -rf -- "$repo"' EXIT
git init -q -b "$branch" "$repo"
cd "$repo"
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git config credential.helper '!gh auth git-credential'
git remote add origin "$remote"

# Keep any other files already on the output branch in the index.
head=$(git ls-remote --heads origin "refs/heads/$branch")
if [[ -n "$head" ]]; then
  git fetch -q --depth=1 origin "refs/heads/$branch"
  git reset -q --mixed FETCH_HEAD
fi
cp "$svg" gitpulse.svg
git add -- gitpulse.svg
if git diff --cached --quiet; then
  echo "GitPulse is up to date."
  exit 0
fi
git commit -qm 'chore: update GitPulse report'
git push origin "HEAD:refs/heads/$branch"
