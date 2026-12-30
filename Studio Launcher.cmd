@echo off
setlocal
cd /d "%~dp0"
where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw -B "%~dp0Studio Launcher.pyw"
    exit /b
)
where pyw >nul 2>&1
if not errorlevel 1 (
    start "" pyw -3 -B "%~dp0Studio Launcher.pyw"
    exit /b
)
echo Install Python 3.11 or newer from https://www.python.org/downloads/
echo Then double-click Studio Launcher.pyw.
pause
