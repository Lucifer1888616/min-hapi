# MIN-HAPI: Realm of the Archons

A 2D fighting game in the manner of an early-1990s 16-bit console, built on the
[IKEMEN GO](https://github.com/ikemen-engine/Ikemen-GO) engine. **Status: playable prototype (0.1.1).**
Every sprite, arena, sound and song is generated from source by the scripts here.

![Screenshots](docs/images/screenshots.png)

**Download:** ready-to-play Linux and Windows builds are in [`downloads/`](downloads/).

## Play (Linux Mint / Ubuntu)

```bash
sudo apt install libsdl2-2.0-0 libxmp4 libgtk-3-0
```

Unpack `min-hapi-0.1.1-linux.tar.gz`, then:

```bash
./min-hapi.sh
```

On Windows, unzip `min-hapi-0.1.1-windows.zip` and run `Ikemen_GO.exe`.
(The Windows build compiles but has not yet been run on Windows.)

## Build from source

Needs Go 1.27+, Python 3.11+ with `numpy` and `Pillow`, and ffmpeg.

```bash
sudo apt install git pkg-config make nasm yasm build-essential libxmp-dev libsdl2-dev libgl1-mesa-dev libgtk-3-dev libasound2-dev ffmpeg python3-numpy python3-pil
```

```bash
./scripts/build_linux.sh
```

```bash
python3 tools/build_assets.py
```

```bash
cd game && LD_LIBRARY_PATH=lib ../build/engine/Ikemen_GO_Linux
```

`./scripts/package.sh all` produces both release archives in `dist/`.

## Layout

| Path | Contents |
|---|---|
| `tools/mh/fighters.py` | The roster: looks, stats, moves, story |
| `tools/mh/` | Renderer, pose library, character/arena/menu/audio generators |
| `content/` | Config, Lua modes and menus, lore text |
| `patches/` | Changes to the engine |
| `tests/` | Automated bouts, move checks, input checks |
| `docs/` | Controls, roadmap, bibles, asset pipeline, testing |
| `licenses/` | Third-party licence texts |
| `downloads/` | Ready-to-play builds |
| `books/` | *The Pleiadian Wars*, Volumes 1-3 (CC BY-SA 4.0) |

Generated files (`game/`, `build/`, `dist/`) are not committed.
