#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$REPO_DIR/venv"

command -v python3 >/dev/null || { echo "Nie znaleziono python3." >&2; exit 1; }
command -v cargo >/dev/null || { echo "Nie znaleziono cargo (Rust): https://rustup.rs/" >&2; exit 1; }

if [ ! -x "$VENV_DIR/bin/python" ]; then
    echo "[1/5] Tworzenie venv..."
    python3 -m venv "$VENV_DIR"
fi

echo "[2/5] Instalacja zależności..."
"$VENV_DIR/bin/python" -m pip install -r "$REPO_DIR/requirements.txt"
[ -x "$VENV_DIR/bin/maturin" ] || "$VENV_DIR/bin/python" -m pip install maturin

echo "[3/5] Kompilacja onyx_core (Rust)..."
(
    cd "$REPO_DIR/onyx_core"
    VIRTUAL_ENV="$VENV_DIR" "$VENV_DIR/bin/maturin" develop --release
)

echo "[4/5] Instalacja onyx-vault w venv..."
"$VENV_DIR/bin/python" -m pip install -e "$REPO_DIR"

echo "[5/5] Symlink do ~/.local/bin/onyx-keychain..."
mkdir -p "$HOME/.local/bin"
ln -sf "$VENV_DIR/bin/onyx-keychain" "$HOME/.local/bin/onyx-keychain"

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo 'Uwaga: dopisz do ~/.bashrc lub ~/.zshrc: export PATH="$HOME/.local/bin:$PATH"'
fi

echo "Gotowe! Odpal: onyx-keychain"
