#!/usr/bin/env bash
# Builds distributable archives into dist/:  package.sh [linux|windows|all]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WHAT="${1:-all}"
VER="$(cat "$ROOT/VERSION")"
OUT="$ROOT/dist"
mkdir -p "$OUT"
[[ -d "$ROOT/game/chars" ]] || python3 "$ROOT/tools/build_assets.py"

stage() { # $1 = platform
  local d="$OUT/min-hapi-$VER-$1"
  rm -rf "$d" && mkdir -p "$d"
  cp -a "$ROOT/game/." "$d/"
  # never ship a developer's saves, logs or engine binaries from another platform
  rm -rf "$d/save" "$d/lib" "$d/debug" "$d"/Ikemen_GO*
  mkdir -p "$d/save"
  cp "$ROOT/content/config.ini" "$d/save/config.ini"
  cp -a "$ROOT/licenses" "$ROOT/README.md" "$ROOT/LICENSE.md" "$ROOT/docs" "$d/"
  # corresponding source for the engine (MIT) and FFmpeg (LGPL)
  mkdir -p "$d/source"
  git -C "$ROOT/build/engine" archive --format=tar.gz -o "$d/source/ikemen-go-$(cut -c1-8 "$ROOT/scripts/ENGINE_COMMIT").tar.gz" HEAD
  cp -a "$ROOT/patches" "$d/source/"
  tar -C "$ROOT/.." -czf "$d/source/min-hapi-source.tar.gz" --exclude=.git --exclude=__pycache__ \
    --exclude="$(basename "$ROOT")/build" --exclude="$(basename "$ROOT")/dist" --exclude="$(basename "$ROOT")/game" \
    --exclude="$(basename "$ROOT")/downloads" --exclude="$(basename "$ROOT")/books" \
    "$(basename "$ROOT")"
  echo "$d"
}

if [[ "$WHAT" == linux || "$WHAT" == all ]]; then
  [[ -x "$ROOT/build/engine/Ikemen_GO_Linux" ]] || "$ROOT/scripts/build_linux.sh"
  d="$(stage linux)"
  cp "$ROOT/build/engine/Ikemen_GO_Linux" "$d/"
  cp -a "$ROOT/build/engine/lib" "$d/"
  git -C "$ROOT/build/engine/build/ffmpeg-src" archive --format=tar.gz -o "$d/source/ffmpeg.tar.gz" HEAD
  cat > "$d/min-hapi.sh" <<'RUN'
#!/bin/sh
# Needs SDL2 and libxmp:  sudo apt install libsdl2-2.0-0 libxmp4 libgtk-3-0
cd "$(dirname "$0")" && LD_LIBRARY_PATH="$PWD/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" exec ./Ikemen_GO_Linux "$@"
RUN
  chmod +x "$d/min-hapi.sh"
  tar -C "$OUT" -czf "$d.tar.gz" "$(basename "$d")"
  echo "-> $d.tar.gz"
fi

if [[ "$WHAT" == windows || "$WHAT" == all ]]; then
  [[ -f "$ROOT/build/win/Ikemen_GO.exe" ]] || "$ROOT/scripts/build_windows.sh"
  d="$(stage windows)"
  cp "$ROOT"/build/win/*.exe "$ROOT"/build/win/*.dll "$d/"
  git -C "$ROOT/build/win-src/ffmpeg" archive --format=tar.gz -o "$d/source/ffmpeg.tar.gz" HEAD
  (cd "$OUT" && rm -f "$(basename "$d").zip" && zip -qr "$(basename "$d").zip" "$(basename "$d")")
  echo "-> $d.zip"
fi
