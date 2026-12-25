@echo off
rem Packs dist\PhotoScroller.exe into dist\packages\PhotoScroller-VERSION-windows-x64.zip.
rem Files are named one by one so that your own config and password are never packed.
setlocal
cd /d "%~dp0.."
if not exist "dist\PhotoScroller.exe" (
    echo Run Tools\build_exe.bat first.
    exit /b 1
)
if not exist "dist\packages" mkdir "dist\packages"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $v = & '.venv\Scripts\python.exe' -c 'from scripts.version import VERSION; print(VERSION)'; if (-not $v) { exit 1 }; $zip = \"dist\packages\PhotoScroller-$v-windows-x64.zip\"; Compress-Archive -Force -Path 'dist\PhotoScroller.exe','README.md' -DestinationPath $zip; Write-Host \"Built $zip\""
if errorlevel 1 exit /b 1
exit /b 0
