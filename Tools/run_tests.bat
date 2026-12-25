@echo off
rem Runs all test cases with coverage. Options are passed on to pytest.
rem Set PHOTO_SCROLLER_LIVE=1 first to include the test against your real server.
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" call "%~dp0setup.bat" --install-only || exit /b 1
".venv\Scripts\python.exe" -m pytest --cov=scripts --cov=main --cov-report=term-missing %*
exit /b %errorlevel%
