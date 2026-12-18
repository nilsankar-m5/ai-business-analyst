@echo off
setlocal DisableDelayedExpansion
if exist "%~dp0backend\.venv\Scripts\python.exe" goto stop
if exist "%~dp0storage\run\runtime.lock" (
    echo The application environment is missing. Restore it before using stop.bat.
    exit /b 1
)
echo AI Business Analyst is already stopped.
exit /b 0

:stop
"%~dp0backend\.venv\Scripts\python.exe" "%~dp0scripts\windows_release.py" stop
exit /b %errorlevel%
