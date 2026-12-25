#!/usr/bin/env bash
# Runs the project. Options are passed on, e.g. run.sh --no-display
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || Tools/setup.sh --install-only
exec .venv/bin/python main.py "$@"
