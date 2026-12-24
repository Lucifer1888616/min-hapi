#!/usr/bin/env bash
# Builds the engine for Linux x86-64. Needs Go 1.27+ and, on Mint/Ubuntu:
#   sudo apt install git pkg-config make nasm yasm build-essential libxmp-dev libsdl2-dev libgl1-mesa-dev libgtk-3-dev libasound2-dev
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
"$ROOT/scripts/fetch_engine.sh"
cd "$ROOT/build/engine" && ./build/build.sh Linux
