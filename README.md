# Photo Scroller

[![Build](https://github.com/UlricChenevert/Photo-Scroller/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/UlricChenevert/Photo-Scroller/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/UlricChenevert/Photo-Scroller?label=release)](https://github.com/UlricChenevert/Photo-Scroller/releases/latest)
![Windows | Debian | Ubuntu | Fedora | openSUSE](https://img.shields.io/badge/runs%20on-Windows%20%7C%20Debian%20%7C%20Ubuntu%20%7C%20Fedora%20%7C%20openSUSE-2f6fed)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-2f6fed)

Scrolls through the pictures in your Nextcloud folders and their subfolders in random order.
Runs on Windows and Linux. Opens JPG, PNG, GIF, BMP, WebP and HEIC (iPhone) pictures.

## Install

Download the file for your system from the [latest release](https://github.com/UlricChenevert/Photo-Scroller/releases/latest).

| System | File | How |
| --- | --- | --- |
| Windows | `PhotoScroller-VERSION-windows-x64.zip` | Unzip it into its own folder and run `PhotoScroller.exe` |
| Debian 12+, Ubuntu 22.04+ | `.deb` | `sudo apt install ./FILE.deb` |
| Fedora, openSUSE Tumbleweed | `.rpm` | `sudo dnf install ./FILE.rpm` or `sudo zypper install ./FILE.rpm` |

Linux packages come for regular PCs (`amd64` / `x86_64`) and 64-bit ARM such as a Raspberry Pi
with a 64-bit system (`arm64` / `aarch64`). The packages are not signed, so your system may warn.

## First use

Start the program and it asks for everything it needs:

1. Enter your Nextcloud address and choose **Sign in with browser**. Click **Grant access** on the
   page that opens. You can also enter a login name and app password yourself.
2. Choose the photo folder, what to show and the download folder.
3. Save. The settings are tried on your server first, so mistakes can be corrected right there.

To change the settings later, start the program with `--setup`. On Linux you can also right-click
it in the app menu and choose Settings. Without a desktop, setup asks its questions in the terminal.

The settings are saved in `config.toml`, and the app password in `secrets.toml`:

- Windows: beside the exe
- Linux: `~/.config/photo-scroller`
- From source: the project folder

Never share `secrets.toml`: it holds the password unencrypted. You can withdraw access at any time
in Nextcloud under Settings > Security. The `NEXTCLOUD_APP_PASSWORD` environment variable, if set,
is used instead of the file.

## Picture window

The slideshow plays everything in the chosen folders and below them. To change them, click the
folder button at the bottom left and check as many folders as you like, also ones that others share
with you. The choice is remembered. Every picture is shown once before any repeats. Set the speed
with `seconds_per_picture` in `config.toml`.

**Trash:** the trash button moves the picture on screen to the trash of your Nextcloud, after asking.
A picture in a shared folder disappears for everyone who shares it. Restore pictures from the trash
on the Nextcloud website; the server empties it after a while. If the server has no trash, nothing
is deleted.

**Desktop mode (Windows):** the screen button plays the slideshow as your desktop background while
the window waits in the taskbar. Open it from there to stop; your own background then comes back.

To show a single picture from the first folder instead, choose that in setup.

The picture always fits the window, so resize or maximize it as you like, or
use the full screen button. The controls hide after 10 seconds without mouse or keyboard activity.
Move the mouse to bring them back.

| Input | Action |
| --- | --- |
| Mouse wheel, `+`, `-` | Zoom; the wheel zooms at the mouse pointer |
| Drag | Move around a zoomed picture |
| `0` or double-click | Fit the window again |
| Right, Left | Next or previous picture (slideshow) |
| Space | Pause or resume (slideshow); it also waits while you are zoomed in |
| Delete | Move the picture to the trash, after asking (slideshow) |
| F11 | Full screen on or off |
| Esc | Leave full screen, or close the window |

## Development

| Windows | Linux | What it does |
| --- | --- | --- |
| `Tools\setup.bat` | `Tools/setup.sh` | Creates `.venv`, installs the dependencies and asks for your settings |
| `Tools\run.bat` | `Tools/run.sh` | Runs the project; `--no-display` downloads one picture without a window |
| `Tools\run_tests.bat` | `Tools/run_tests.sh` | Runs all test cases with coverage |
| `Tools\build_exe.bat` | `Tools/build_exe.sh` | Runs the tests, then builds the program into `dist` |
| `Tools\package_windows.bat` | `Tools/package_linux.sh` | Packs it into `dist/packages` |

`main.py` connects the steps. Each major function has its own file, grouped by domain:

- `scripts/setup`: ask for the settings in a window or the terminal
- `scripts/config`: read, check and save the settings
- `scripts/nextcloud`: sign in, and list, download and delete files over WebDAV
- `scripts/pictures`: filter and pick pictures
- `scripts/slideshow`: find and load slideshow pictures in the background
- `scripts/display`: load, zoom and show them

Tests:

- `tests/unit`: one file per function file
- `tests/integration`: the whole program against `tests/fake_nextcloud.py`, a local stand-in server
- `tests/live`: one test against your real server, skipped unless `PHOTO_SCROLLER_LIVE=1` is set

## Releases

GitHub Actions (`.github/workflows/build.yml`) tests and builds every push to `main` and every
pull request, and tries the Linux packages in clean Debian, Ubuntu, Fedora and openSUSE systems.
The files are attached to each run.

To publish a release, set the version in `scripts/version.py`, commit, and push a matching tag
such as `v1.0.0`.

## Limits

The slideshow keeps no copies of the pictures. The one-picture modes and `--no-display` search only
the first folder, not its subfolders, and leave their downloads in the `downloads` folder.
