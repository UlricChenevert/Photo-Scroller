@echo off
rem Creates .venv, installs everything needed to run, test and build, then asks for your settings.
rem setup.bat --install-only leaves out the settings.
setlocal
cd /d "%~dp0.."

if exist ".venv\Scripts\python.exe" goto install

set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 (
    echo Python 3.11 or newer was not found. Install it with:
    echo   winget install --id Python.Python.3.13 --scope user
    exit /b 1
)
echo Creating .venv ...
"%PY%" -m venv .venv
if errorlevel 1 exit /b 1

:install
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements-dev.txt
if errorlevel 1 exit /b 1
echo Installation complete.
if "%~1"=="--install-only" exit /b 0
if exist "config.toml" (
    echo Your settings are kept. Change them with: Tools\run.bat --setup
    exit /b 0
)
".venv\Scripts\python.exe" main.py --setup
exit /b %errorlevel%
