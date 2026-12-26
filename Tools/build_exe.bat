@echo off
rem Runs the tests, then builds the single-file dist\PhotoScroller.exe.
setlocal
cd /d "%~dp0.."
call "%~dp0run_tests.bat" -q
if errorlevel 1 (
    echo Tests failed, so nothing was built.
    exit /b 1
)
rem The console is hidden when the program is double-clicked, but still works in a terminal.
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --console --hide-console hide-early --log-level WARN --specpath build --add-data "%CD%\config.example.toml;." --name PhotoScroller main.py
if errorlevel 1 exit /b 1
echo Built dist\PhotoScroller.exe
echo On first use it asks for your settings and saves them beside itself.
exit /b 0
