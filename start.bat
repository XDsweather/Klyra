@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv 2>nul || py -3.12 -m venv .venv 2>nul || python -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m backend.launch
if errorlevel 1 goto fail
exit /b 0
:fail
echo Klyra could not start. Check Python 3.11/3.12 and the message above.
pause
exit /b 1
