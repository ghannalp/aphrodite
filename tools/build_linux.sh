#!/bin/sh
# Builds dist/aphrodite: ONE self-contained executable (Python + Qt + assets) for Ubuntu 22.04 x86_64.
# Needs only python3.10 + python3.10-venv + network for pip. Everything goes into .build-venv/ (gitignored); no sudo.
set -eu
here="$(cd "$(dirname "$0")/.." && pwd)"
cd "$here"
if [ ! -x .build-venv/bin/python ]; then
    python3 -m venv .build-venv
fi
.build-venv/bin/pip install -q -r app/requirements.txt "pyinstaller>=6,<7"

# Qt's xcb plugin needs libxcb-cursor.so.0, which a stock Ubuntu does not have: bundle it.
cursor="$(ldconfig -p | awk '/libxcb-cursor\.so\.0 .*x86-64/ {print $NF; exit}')"
if [ -z "$cursor" ]; then
    echo "Build machine needs libxcb-cursor0 (sudo apt install libxcb-cursor0) so it can be bundled." >&2
    exit 1
fi

rm -rf build dist
# Entry shim so the package keeps its relative imports; assets land in <bundle>/assets, next to <bundle>/aphrodite.
cat > .build-venv/entry.py <<'P'
import sys
from aphrodite.__main__ import main
sys.exit(main())
P
.build-venv/bin/pyinstaller --noconfirm --onefile --name aphrodite \
    --paths "$here/app" \
    --add-data "$here/app/assets:assets" \
    --add-binary "$cursor:." \
    --exclude-module PySide6.QtNetwork --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick \
    --exclude-module PySide6.QtPdf --exclude-module PySide6.QtSvg --exclude-module PySide6.QtOpenGL \
    --exclude-module tkinter \
    --distpath dist --workpath build --specpath build \
    "$here/.build-venv/entry.py"
ls -lh dist/aphrodite
