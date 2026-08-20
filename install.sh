#!/usr/bin/env bash
set -euo pipefail

APP_NAME="habr-saver"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PREFIX="${PREFIX:-$HOME/.local}"
BIN_DIR="${BIN_DIR:-$PREFIX/bin}"
APP_DIR="${APP_DIR:-$PREFIX/share/$APP_NAME}"
OBSIDIAN_DIR_DEFAULT="$HOME/Documents/obsi_vault/habr"

mkdir -p "$BIN_DIR" "$APP_DIR"

install -m 755 "$SCRIPT_DIR/save_habr.sh" "$APP_DIR/save_habr.sh"
install -m 644 "$SCRIPT_DIR/habr_to_md.py" "$APP_DIR/habr_to_md.py"
if [[ -f "$SCRIPT_DIR/requirements.txt" ]]; then
  install -m 644 "$SCRIPT_DIR/requirements.txt" "$APP_DIR/requirements.txt"
fi

ln -sf "$APP_DIR/save_habr.sh" "$BIN_DIR/$APP_NAME"

echo "Installed to: $APP_DIR"
echo "Command: $BIN_DIR/$APP_NAME"
echo "Obsidian dir (-o): ${OBSIDIAN_DIR:-$OBSIDIAN_DIR_DEFAULT}"

if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
  echo "Add to PATH: export PATH=\"$BIN_DIR:\$PATH\""
fi
