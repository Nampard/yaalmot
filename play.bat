@echo off
setlocal
pushd "%~dp0"
if exist "runtime\python.exe" (
    "runtime\python.exe" -B launcher.py
) else if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B game.py
) else (
    echo Extract the full Windows ZIP first. See README.md for source setup.
    pause
    exit /b 1
)
if errorlevel 1 (
    echo Yaalmot stopped. See the error above.
    pause
    exit /b 1
)
popd
