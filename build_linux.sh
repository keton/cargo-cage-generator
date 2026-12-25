#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
python="${PYTHON:-python3}"

if [ ! -x .venv/bin/python ]; then
    "$python" -m venv .venv
fi

.venv/bin/python -m pip install -r requirements.txt pyinstaller==6.22.3

.venv/bin/python -m PyInstaller \
    --noconfirm --clean --onefile \
    --name cargo-cage-gui \
    --distpath dist \
    --workpath build/linux \
    --specpath build/linux \
    --collect-all nanocct \
    --collect-all build123d \
    --collect-all lib3mf \
    --collect-binaries nanocct.libs \
    "$PWD/src/cargo_cage_gui.py"
