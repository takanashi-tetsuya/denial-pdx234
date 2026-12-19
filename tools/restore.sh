#!/usr/bin/env bash
# Usage: bash restore.sh NEW_DIRECTORY
set -euo pipefail
data=$(cd "$(dirname "$0")" && pwd)
(cd "$data" && sha256sum -c SHA256SUMS)
mkdir "${1:?choose a new directory}"
cd "$1"
while read -r repo number base head; do
  case "$repo" in linux-perpetua|phonewave|denial-apps) ;; *) exit 1;; esac
  git init -q -b snapshot "$repo"
  cp "$data/$repo.shallow" "$repo/.git/shallow"
  git -C "$repo" index-pack --stdin <"$data/$repo.pack"
  git -C "$repo" update-ref refs/heads/snapshot "$head"
  git -C "$repo" fsck --full --no-dangling
  git -C "$repo" restore --source=HEAD --staged --worktree -- .
  test "$(git -C "$repo" rev-parse HEAD)" = "$head"
  git -C "$repo" diff --binary --no-ext-diff --full-index "$base" "$head" | cmp - "$data/$repo.patch"
  echo "Verified $repo #$number at $head"
done <"$data/sources.lock"
