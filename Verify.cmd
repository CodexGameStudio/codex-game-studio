@echo off
setlocal
cd /d "%~dp0"
python -B studio.py verify
set "result=%ERRORLEVEL%"
echo.
if "%result%"=="0" (echo All configured checks passed.) else (echo Check failed or blocked. Review the report above.)
if /i not "%~1"=="--no-pause" pause
exit /b %result%
