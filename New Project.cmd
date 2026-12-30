@echo off
setlocal
cd /d "%~dp0"
python -B studio.py new
set "result=%ERRORLEVEL%"
pause
exit /b %result%
