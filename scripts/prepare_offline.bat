@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m backend.tools.stage prepare_offline %*
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo Klyra could not start. Check Python 3.11 and the message above.
pause
exit /b 1
