@echo off
rem Run this if downloads stop working. YouTube changes often.
cd /d "%~dp0"
".venv\Scripts\python.exe" -m pip install --upgrade -r requirements.txt
pause
