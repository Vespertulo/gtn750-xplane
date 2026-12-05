#!/usr/bin/env bash
# Assemble the X-Plane plugin folder: dist/GTN750/{win_x64/GTN750.xpl, web/, README.txt}.
#     plugin/package.sh <path to GTN750.xpl> [output folder, default dist]
set -euo pipefail
xpl="$1"
out="${2:-dist}"
repo="$(cd "$(dirname "$0")/.." && pwd)"
dest="$out/GTN750"
rm -rf "$dest"
mkdir -p "$dest/win_x64" "$dest/web/fonts" "$dest/web/references"
cp "$xpl" "$dest/win_x64/GTN750.xpl"
cd "$repo"
cp index.html g5.html avionics.html engines.html single-engine.html cockpit.js navigation.js waypoints.js practice.js pairing.js g5.js avionics.js engines.js single-engine.js units.js \
   panel.css gtn.css ./*.webp coast.json manifest.json map-context.zip "$dest/web/"
cp fonts/*.ttf "$dest/web/fonts/"
cp references/mpda-rnp04.pdf "$dest/web/references/"
cp plugin/README.txt "$dest/README.txt"
cp plugin/settings-example.txt "$dest/settings-example.txt"
cp THIRD_PARTY_NOTICES.txt "$dest/THIRD_PARTY_NOTICES.txt"
echo "Packaged $dest"
