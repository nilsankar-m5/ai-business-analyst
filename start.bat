@echo off
setlocal DisableDelayedExpansion
if not exist "%~dp0backend\.venv\Scripts\python.exe" (
    echo Application setup is incomplete. Run setup.bat first.
    exit /b 1
)
"%~dp0backend\.venv\Scripts\python.exe" "%~dp0scripts\windows_release.py" start
exit /b %errorlevel%
