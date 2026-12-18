@echo off
setlocal
set PYTHONUTF8=1
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto fail
)
powershell.exe -NoLogo -NoProfile -File ".\backend\tools\windows_gpu.ps1"
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo Klyra could not start. Check Python 3.11 and the message above.
pause
exit /b 1
