#!/usr/bin/env bash
# Renders assets/icon/gexix-icon-rounded.svg into every macOS iconset size and
# packs them as assets/icon/AppIcon.icns.
set -euo pipefail
cd "$(dirname "$0")/.."

SVG="assets/icon/gexix-icon-rounded.svg"
SET="build/AppIcon.iconset"
rm -rf "$SET"
mkdir -p "$SET" build

render() { swift scripts/svg2png.swift "$SVG" "$SET/$1" "$2" >/dev/null; }
render icon_16x16.png 16
render icon_16x16@2x.png 32
render icon_32x32.png 32
render icon_32x32@2x.png 64
render icon_128x128.png 128
render icon_128x128@2x.png 256
render icon_256x256.png 256
render icon_256x256@2x.png 512
render icon_512x512.png 512
render icon_512x512@2x.png 1024

iconutil -c icns "$SET" -o assets/icon/AppIcon.icns
echo "wrote assets/icon/AppIcon.icns"
