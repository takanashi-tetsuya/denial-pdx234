#!/usr/bin/env bash
# Usage: freeze.sh OUT KERNEL PHONEWAVE DENIAL_APPS
set -euo pipefail
root=$(cd "$(dirname "$0")"/.. && pwd)
mkdir "$1"
out=$(realpath "$1")
shift
while read -r repo number base head; do
  src=$(realpath "$1")
  shift
  test "$(git -C "$src" rev-parse HEAD)" = "$head"
  git -C "$src" merge-base --is-ancestor "$base" "$head"
  git -C "$src" rev-list --boundary "$head" "^$base" | sed -n 's/^-//p' >"$out/$repo.shallow"
  grep -Fxq "$base" "$out/$repo.shallow"
  git -C "$src" --shallow-file "$out/$repo.shallow" rev-list --objects "$head" |
    git -C "$src" pack-objects --stdout --threads=4 > "$out/$repo.pack"
  git -C "$src" diff --binary --no-ext-diff --full-index "$base" "$head" >"$out/$repo.patch"
  echo "Saved $repo #$number at $head"
done <"$root/sources.lock"
cp "$root/sources.lock" "$out/"
cp "$root/tools/restore.sh" "$out/"
(cd "$out" && sha256sum sources.lock restore.sh *.pack *.shallow *.patch > SHA256SUMS)
