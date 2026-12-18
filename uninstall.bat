@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo The venv folder was not found, so nothing was installed here.
  pause
  exit /b 1
)
venv\Scripts\python.exe uninstall.py
pause