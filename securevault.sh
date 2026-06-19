#!/usr/bin/env bash
# SecureVault launcher
# Auto-detects Wayland / X11 and sets Qt platform accordingly.

# Resolve symlinks so SCRIPT_DIR always points to the real project folder
REAL_SCRIPT="$(readlink -f "${BASH_SOURCE[0]}")"
SCRIPT_DIR="$(dirname "$REAL_SCRIPT")"
VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"

if [[ ! -f "$VENV_PYTHON" ]]; then
    echo "❌  Virtual environment not found at: $VENV_PYTHON"
    echo "    Run:  cd \"$SCRIPT_DIR\" && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    exit 1
fi

# --- Display / platform detection ---
if [[ -n "$WAYLAND_DISPLAY" ]]; then
    # Prefer Wayland; fall back to xcb if wayland plugin missing
    export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-wayland;xcb}"
    # Allow Qt to use native Wayland decoration
    export QT_WAYLAND_DISABLE_WINDOWDECORATION=0
elif [[ -n "$DISPLAY" ]]; then
    export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-xcb}"
fi

# Wayland-compatible scaling
export QT_AUTO_SCREEN_SCALE_FACTOR=1

exec "$VENV_PYTHON" "$SCRIPT_DIR/main.py" "$@"
