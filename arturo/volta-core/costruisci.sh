#!/bin/sh
# Costruisce e firma arturo/volta-core/Volta Core.app (#6466, 25/11/2026). Gira solo sul Mac che ha
# l'identità "Arturo firma locale" nel portachiavi: il bundle firmato va in git, e il mod lo
# porta in ~/.config/herdr-app/ su ogni Mac. Il requisito che volta_mod.py controlla sta in
# arturo/firme/volta-core.requisito.
#   sh arturo/volta-core/costruisci.sh
set -eu
QUI=$(cd "$(dirname "$0")" && pwd)
B="$QUI/Volta Core.app"
REQ=$(cat "$QUI/../firme/volta-core.requisito")
LAVORO=$(mktemp -d)
trap 'rm -rf "$LAVORO"' EXIT
mkdir -p "$LAVORO/Volta Core.app/Contents/MacOS"
# Niente -g: il binario non porta i percorsi di questo Mac. Niente -DVOLTA_*: quelli sono del banco (VM127).
clang -O2 -Wall -Wextra -Werror -arch arm64 -arch x86_64 -mmacosx-version-min=13.0 \
  -framework CoreFoundation -framework Security \
  -o "$LAVORO/Volta Core.app/Contents/MacOS/volta-core" "$QUI/main.c"
cp "$QUI/Info.plist" "$LAVORO/Volta Core.app/Contents/Info.plist"
# L'impronta del sorgente, dentro la firma: VM74 dice se main.c è cambiato e nessuno ha ricostruito il bundle.
plutil -insert VoltaSorgente -string "$(shasum -a 256 "$QUI/main.c" | cut -d' ' -f1)" "$LAVORO/Volta Core.app/Contents/Info.plist"
codesign --force --options runtime --sign "Arturo firma locale" "$LAVORO/Volta Core.app"
codesign --verify --deep --strict "-R=$REQ" "$LAVORO/Volta Core.app"
rm -rf "$B"
mv "$LAVORO/Volta Core.app" "$B"
codesign -dv "$B" 2>&1 | grep -E "^Identifier|^Authority|^CodeDirectory"
echo "COSTRUITO: $B"
