#!/usr/bin/env bash
# Runs all test cases with coverage. Options are passed on to pytest.
# Set PHOTO_SCROLLER_LIVE=1 first to include the test against your real server.
# Window tests are skipped without a desktop; "xvfb-run -a Tools/run_tests.sh" provides one.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || Tools/setup.sh --install-only
exec .venv/bin/python -m pytest --cov=scripts --cov=main --cov-report=term-missing "$@"
