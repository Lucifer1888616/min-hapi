# Third-party inventory

| Component | Used for | Licence | Text |
|---|---|---|---|
| IKEMEN GO (commit in `scripts/ENGINE_COMMIT`) | Engine and scripts | MIT | `ikemen-go-MIT.txt` |
| `default-3x5` fonts by Gacel | Engine debug/fallback text | CC BY 3.0 | `CC-BY-3.0.txt` |
| Open Sans | Engine debug font | Apache 2.0 | `open-sans-Apache-2.0.txt` |
| FFmpeg 7.1 (shared, decoder-only, no GPL parts) | Video backgrounds | LGPL 2.1 | `ffmpeg-LGPL-2.1.txt` |
| libvpx | Inside FFmpeg | BSD | `libvpx-BSD.txt` |
| SDL2 | Window, input, audio | zlib | `sdl2-zlib.txt` |
| libxmp | Module music | MIT | `libxmp-MIT.txt` |
| SDL_GameControllerDB | Gamepad mappings | zlib | `SDL_GameControllerDB-zlib.txt` |
| mingw-w64 runtime and libwinpthread (Windows) | C runtime | permissive | `mingw-w64-runtime.txt` |
| libgcc (Windows, linked in) | C runtime | GPL 3 with the GCC Runtime Library Exception | (no notice required) |
| Go modules | Engine dependencies | MIT, BSD, Apache 2.0, ISC, Unlicense; freetype under the FreeType Licence | `go/` |

**Deliberately not used:** the Elecbyte screenpack normally shipped with IKEMEN GO (non-commercial), and any
Mortal Kombat material. SDL2 and libxmp on Linux come from the user's distribution.

Release archives include the source of the engine and of FFmpeg under `source/`.
This inventory was assembled from the dependencies' own licence files; have it reviewed before a commercial release.
