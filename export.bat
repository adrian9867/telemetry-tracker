@echo off
cd /d "%~dp0"
venv\Scripts\python.exe -m src.export
echo.
echo Your files are in the data\export folder.
pause