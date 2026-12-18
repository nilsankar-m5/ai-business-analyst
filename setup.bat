@echo off
setlocal DisableDelayedExpansion
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=0"
where py.exe >nul 2>&1
if errorlevel 1 goto path_python
py -3.14 -c "import sys" >nul 2>&1
if errorlevel 1 goto path_python
py -3.14 "%~dp0scripts\windows_release.py" setup
exit /b %errorlevel%

:path_python
where python.exe >nul 2>&1
if errorlevel 1 goto missing_python
python -c "import sys" >nul 2>&1
if errorlevel 1 goto missing_python
python "%~dp0scripts\windows_release.py" setup
exit /b %errorlevel%

:missing_python
echo Setup requires 64-bit Python 3.14.9 or a later 3.14 patch on PATH.
echo Install Python, open a new Command Prompt, and run setup.bat again.
exit /b 1
