@echo off
setlocal
title Game Development Dashboard
pushd "%~dp0"
where.exe python.exe >nul 2>&1
if errorlevel 1 (
    py -3 -I -B dashboard.py
) else (
    python -I -B dashboard.py
)
if errorlevel 1 pause
popd
