@echo off
cd /d "%~dp0"
py -3.14 --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.14 was not found on this computer.
  echo 1. Download Python 3.14 from https://www.python.org/downloads/windows/
  echo 2. Run the installer and keep the "py launcher" option ticked
  echo 3. Double-click install.bat again
  pause
  exit /b 1
)
py -3.14 install.py
pause