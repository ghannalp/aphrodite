#!/bin/sh
# Starts Afrodit. Depodaki .venv'i kullanır (kurulum: python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt).
here="$(cd "$(dirname "$0")" && pwd)"
if [ ! -x "$here/.venv/bin/python" ]; then
    echo "Error: $here/.venv not found. First run: python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt" >&2
    exit 1
fi
cd "$here/app" || exit 1
QT_QPA_PLATFORM=xcb exec "$here/.venv/bin/python" -m aphrodite "$@"
