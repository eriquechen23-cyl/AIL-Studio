@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" studio.py || pause
) else (
  py -3 studio.py || python studio.py || pause
)
