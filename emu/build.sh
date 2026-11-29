#!/bin/sh
# OBSCURA LINE in a web browser: the firmware compiled to WebAssembly (Emscripten), for the play pages.
#   sh emu/build.sh            the English edition -> docs/play/obscura.js     (docs/play.html)
#   sh emu/build.sh ja         the Japanese edition -> docs/play/obscura_ja.js (docs/play_ja.html): tools/ja/apply_ja.py
#                              on a copy of the tree, then the same compile there
# Needs emcc on the PATH (https://emscripten.org/docs/getting_started/) and, for ja, python3 with Pillow.
# The wasm is inside the .js, so the pages also run from the disk. The page's own script: docs/play/emu.js.
set -e
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
SRC="$ROOT"; OUT="$ROOT/docs/play/obscura.js"; NAME=ObscuraLine
if [ "$1" = ja ]; then
    SRC="$(mktemp -d)"
    tar --exclude=./build --exclude=./.git -cf - . | tar -xf - -C "$SRC"
    (cd "$SRC" && python3 tools/ja/apply_ja.py && python3 tools/content.py > /dev/null)
    OUT="$ROOT/docs/play/obscura_ja.js"; NAME=ObscuraLineJA
fi
cd "$SRC"
emcc -O2 -DDINGHY_HOST -DDINGHY_WEB -DAPP_VER='"web"' -Wno-unused-function \
    -Ifirmware/hal -Ifirmware/src -Ifirmware/gen firmware/src/obscura.c \
    -o "$OUT" \
    -sASYNCIFY -sINVOKE_RUN=0 -sMODULARIZE -sEXPORT_NAME=$NAME -sENVIRONMENT=web \
    -sEXPORTED_RUNTIME_METHODS=callMain,HEAPU8,HEAPU16,HEAP16 \
    -sSINGLE_FILE -sINITIAL_MEMORY=67108864 -sSTACK_SIZE=1048576
ls -l "$OUT"
