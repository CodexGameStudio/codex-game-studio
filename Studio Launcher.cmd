@echo off
setlocal
cd /d "%~dp0"
python -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
    python -B launcher.py
) else (
    py -3 -c "import sys;sys.exit(sys.version_info < (3,11))" >nul 2>&1
    if errorlevel 1 (
        echo Install Python 3.11 or later with Tcl/Tk from https://www.python.org/downloads/
        echo Enable Add Python to PATH, then open this launcher again.
        pause
        exit /b 1
    )
    py -3 -B launcher.py
)
if errorlevel 1 pause
