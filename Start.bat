@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" app\studio.py || pause
) else (
  py -3 app\studio.py || python app\studio.py || pause
)
