#!/usr/bin/env bash
# Cross-compiles the engine for Windows x86-64 from Linux (Mint/Ubuntu).
#   sudo apt install mingw-w64 nasm yasm cmake make git curl pkg-config   (plus Go 1.27+)
# On Windows itself, use the engine's MSYS2 instructions in build/engine/BUILDING.md instead.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
"$ROOT/scripts/fetch_engine.sh"
ENGINE="$ROOT/build/engine"
DEPS="$ROOT/build/win-deps"
SRC="$ROOT/build/win-src"
HOST=x86_64-w64-mingw32
J="$(nproc)"
SDL2_VER=2.32.10
LIBXMP_REV=libxmp-4.6.3
LIBVPX_REV=v1.15.2
FFMPEG_REV=release/7.1
mkdir -p "$DEPS" "$SRC"

clone() { [[ -d "$SRC/$1" ]] || git clone -q --depth 1 -b "$3" "$2" "$SRC/$1"; }

if [[ ! -f "$DEPS/lib/pkgconfig/sdl2.pc" ]]; then
  curl -fsSL -o "$SRC/sdl2.tar.gz" \
    "https://github.com/libsdl-org/SDL/releases/download/release-$SDL2_VER/SDL2-devel-$SDL2_VER-mingw.tar.gz"
  tar -xzf "$SRC/sdl2.tar.gz" -C "$SRC"
  cp -a "$SRC/SDL2-$SDL2_VER/$HOST/." "$DEPS/"
  sed -i "s|^prefix=.*|prefix=$DEPS|" "$DEPS/lib/pkgconfig/sdl2.pc"
fi

if [[ ! -f "$DEPS/lib/pkgconfig/libxmp.pc" ]]; then
  clone libxmp https://github.com/libxmp/libxmp.git "$LIBXMP_REV"
  cmake -S "$SRC/libxmp" -B "$SRC/libxmp/build-win" -DCMAKE_SYSTEM_NAME=Windows \
    -DCMAKE_C_COMPILER=$HOST-gcc -DCMAKE_RC_COMPILER=$HOST-windres -DCMAKE_INSTALL_PREFIX="$DEPS" \
    -DBUILD_SHARED=ON -DBUILD_STATIC=OFF -DCMAKE_BUILD_TYPE=Release >/dev/null
  cmake --build "$SRC/libxmp/build-win" -j"$J" >/dev/null
  cmake --install "$SRC/libxmp/build-win" >/dev/null
fi

if [[ ! -f "$DEPS/lib/pkgconfig/vpx.pc" ]]; then
  clone libvpx https://github.com/webmproject/libvpx.git "$LIBVPX_REV"
  mkdir -p "$SRC/libvpx/build-win" && cd "$SRC/libvpx/build-win"
  CROSS=$HOST- ../configure --prefix="$DEPS" --target=x86_64-win64-gcc --enable-static --disable-shared \
    --disable-examples --disable-tools --disable-docs --disable-unit-tests --disable-webm-io \
    --disable-vp8-encoder --disable-vp9-encoder --enable-vp8-decoder --enable-vp9-decoder >/dev/null
  make -j"$J" >/dev/null && make install >/dev/null
fi

if [[ ! -f "$DEPS/lib/pkgconfig/libavcodec.pc" ]]; then
  clone ffmpeg https://github.com/FFmpeg/FFmpeg.git "$FFMPEG_REV"
  cd "$SRC/ffmpeg"
  PKG_CONFIG_LIBDIR="$DEPS/lib/pkgconfig" ./configure --prefix="$DEPS" --enable-cross-compile \
    --cross-prefix=$HOST- --arch=x86_64 --target-os=mingw32 --pkg-config=pkg-config --pkg-config-flags=--static \
    --enable-shared --disable-static --disable-gpl --disable-nonfree --disable-debug --disable-doc \
    --disable-programs --disable-everything --disable-autodetect --enable-avformat --enable-avcodec \
    --enable-avutil --enable-swresample --enable-swscale --enable-avfilter \
    --enable-filter=buffer,buffersink,format,scale,pad,crop --enable-libvpx --enable-protocol=file \
    --enable-demuxer=matroska,webm --enable-decoder=libvpx_vp8,libvpx_vp9,opus,vorbis \
    --enable-parser=vp8,vp9,opus,vorbis --extra-ldflags=-static-libgcc >/dev/null
  make -j"$J" >/dev/null && make install >/dev/null
fi

cd "$ENGINE"
export PKG_CONFIG_LIBDIR="$DEPS/lib/pkgconfig"
PKGS="libavformat libavcodec libavutil libswscale libswresample libavfilter libxmp sdl2"
export CGO_ENABLED=1 GOOS=windows GOARCH=amd64 CC=$HOST-gcc CXX=$HOST-g++
CGO_CFLAGS="$(pkg-config --cflags $PKGS)"; CGO_LDFLAGS="$(pkg-config --libs $PKGS)"
export CGO_CFLAGS CGO_LDFLAGS
go build -trimpath -ldflags "-H windowsgui -s -w -extldflags=-static-libgcc" -o "$ROOT/build/win/Ikemen_GO.exe" ./src

# Every non-system DLL the executable needs sits beside it.
cp "$DEPS"/bin/*.dll "$ROOT/build/win/"
for f in "$ROOT"/build/win/*.exe "$ROOT"/build/win/*.dll; do
  for dep in $($HOST-objdump -p "$f" | awk '/DLL Name:/ {print $3}'); do
    [[ -f "$ROOT/build/win/$dep" ]] && continue
    path="$($HOST-gcc -print-file-name="$dep")"
    [[ "$path" != "$dep" ]] && cp "$path" "$ROOT/build/win/"
    path="/usr/$HOST/lib/$dep"
    [[ -f "$path" ]] && cp "$path" "$ROOT/build/win/"
  done
done
echo "Windows build: $ROOT/build/win/"
ls "$ROOT/build/win"
