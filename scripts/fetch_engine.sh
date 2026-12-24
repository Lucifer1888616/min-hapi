#!/usr/bin/env bash
# Fetches the pinned Ikemen GO engine source into build/engine.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
COMMIT="$(cat "$ROOT/scripts/ENGINE_COMMIT")"
DIR="$ROOT/build/engine"
if [[ ! -d "$DIR/.git" ]]; then
  mkdir -p "$DIR"
  git -C "$DIR" init -q
  git -C "$DIR" remote add origin https://github.com/ikemen-engine/Ikemen-GO.git
fi
if ! git -C "$DIR" cat-file -e "$COMMIT^{commit}" 2>/dev/null; then
  git -C "$DIR" fetch -q --depth 1 origin "$COMMIT"
fi
git -C "$DIR" checkout -q "$COMMIT"
for p in "$ROOT"/patches/*.patch; do
  # already applied patches reverse cleanly
  git -C "$DIR" apply --reverse --check "$p" 2>/dev/null || git -C "$DIR" apply "$p"
done
