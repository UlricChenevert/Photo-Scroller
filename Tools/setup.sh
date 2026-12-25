#!/usr/bin/env bash
# Creates .venv, installs everything needed to run, test and build, then asks for your settings.
# setup.sh --install-only leaves out the settings.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
    if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
        echo "Python 3.11 or newer is needed as python3." >&2
        exit 1
    fi
    if ! python3 -c 'import tkinter, venv, ensurepip' 2>/dev/null; then
        echo "Python's tkinter or venv module is missing. Install it with:" >&2
        echo "  Debian/Ubuntu:  sudo apt install python3-tk python3-venv" >&2
        echo "  Fedora:         sudo dnf install python3-tkinter" >&2
        echo "  openSUSE:       sudo zypper install python3-tk" >&2
        exit 1
    fi
    echo "Creating .venv ..."
    python3 -m venv .venv
fi
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements-dev.txt
echo "Installation complete."
if [ "${1:-}" = "--install-only" ]; then
    exit 0
fi
if [ -f config.toml ]; then
    echo "Your settings are kept. Change them with: Tools/run.sh --setup"
    exit 0
fi
exec .venv/bin/python main.py --setup
