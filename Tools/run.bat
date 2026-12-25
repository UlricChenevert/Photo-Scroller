@echo off
rem Runs the project. Options are passed on, e.g. run.bat --no-display
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" call "%~dp0setup.bat" --install-only || exit /b 1
".venv\Scripts\python.exe" main.py %*
exit /b %errorlevel%
