#!/usr/bin/env bash
# Runs the tests, then builds the single-file Linux program dist/photo-scroller.
set -euo pipefail
cd "$(dirname "$0")/.."
Tools/run_tests.sh -q
# _tkinter_finder is loaded by Pillow at run time, where PyInstaller cannot see it.
.venv/bin/python -m PyInstaller --noconfirm --onefile --log-level WARN --specpath build \
    --add-data "$PWD/config.example.toml:." \
    --hidden-import PIL._tkinter_finder \
    --name photo-scroller main.py
echo "Built dist/photo-scroller"
