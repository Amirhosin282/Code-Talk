#!/usr/bin/env bash
set -euo pipefail

DEST="$(dirname "$0")/assets/fonts"
mkdir -p "$DEST"

FONT_PATH="$(fc-match -f '%{file}\n' 'Vazirmatn' | head -n 1)"
if [[ -z "${FONT_PATH}" || ! -f "${FONT_PATH}" ]]; then
  echo "Vazirmatn font was not found."
  echo "Install it first (Arch: yay -S vazirmatn-fonts)."
  exit 1
fi

cp "$FONT_PATH" "$DEST/Vazirmatn-Regular.ttf"
echo "Copied: $FONT_PATH"
echo "Destination: $DEST/Vazirmatn-Regular.ttf"
