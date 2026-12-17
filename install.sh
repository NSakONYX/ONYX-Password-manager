#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$REPO_DIR/venv"

command -v python3 >/dev/null || { echo "Nie znaleziono python3." >&2; exit 1; }
command -v cargo >/dev/null || { echo "Nie znaleziono cargo (Rust): https://rustup.rs/" >&2; exit 1; }

if [ ! -x "$VENV_DIR/bin/python" ]; then
    echo "[1/3] Tworzenie venv..."
    python3 -m venv "$VENV_DIR"
fi

echo "[2/3] Instalacja ONYX Keychain przez pip..."
"$VENV_DIR/bin/python" -m pip install "$REPO_DIR"

echo "[3/3] Symlink do ~/.local/bin/onyx-keychain..."
mkdir -p "$HOME/.local/bin"
ln -sf "$VENV_DIR/bin/onyx-keychain" "$HOME/.local/bin/onyx-keychain"

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo 'Uwaga: dopisz do ~/.bashrc lub ~/.zshrc: export PATH="$HOME/.local/bin:$PATH"'
fi

echo "Gotowe! Odpal: onyx-keychain"
