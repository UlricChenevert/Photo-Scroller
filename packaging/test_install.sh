#!/bin/sh
# Runs as root inside a clean container: installs the package, then uses the program.
# Expects the packages in /packages and tests/fake_nextcloud.py listening on port 8099.
set -eu

if command -v apt-get >/dev/null; then
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -q
    apt-get install -y -q --no-install-recommends /packages/*.deb
    install_xvfb="apt-get install -y -q --no-install-recommends xvfb"
elif command -v zypper >/dev/null; then
    zypper --non-interactive install --allow-unsigned-rpm /packages/*.rpm
    install_xvfb="zypper --non-interactive install xorg-x11-server-Xvfb"
else
    dnf install -y --nogpgcheck /packages/*.rpm
    install_xvfb="dnf install -y xorg-x11-server-Xvfb"
fi

echo "== Version"
photo-scroller --version

echo "== Without settings or a terminal it says what to do"
status=0
photo-scroller --no-display </dev/null 2>/tmp/errors || status=$?
cat /tmp/errors
if [ "$status" -ne 1 ] || ! grep -q -e '--setup' /tmp/errors; then
    echo "The first run should have pointed to --setup (exit code $status)" >&2
    exit 1
fi

echo "== Setup asks for everything, then a picture is downloaded"
# Address, app password instead of browser, login, password, folder, slideshow, download folder.
printf '%s\n' http://127.0.0.1:8099 p sam secret /Photos 1 '' |
    photo-scroller --setup --no-display
settings="$HOME/.config/photo-scroller"
test -s "$settings/downloads/demo.png"
test "$(stat -c %a "$settings/secrets.toml")" = 600

echo "== The settings are remembered"
photo-scroller --no-display </dev/null

echo "== Picture window"
# Only now, because this pulls in libraries that would hide a missing package dependency.
$install_xvfb
Xvfb :99 -screen 0 1280x800x24 &
sleep 3
# The window stays open until closed, so being stopped by timeout (124) is the good outcome.
status=0
DISPLAY=:99 timeout 15 photo-scroller 2>/tmp/errors || status=$?
cat /tmp/errors
if [ "$status" -ne 124 ] || grep -Eq 'Error|Traceback' /tmp/errors; then
    echo "The picture window failed (exit code $status)" >&2
    exit 1
fi
echo "All checks passed."
