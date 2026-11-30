@echo off
cd /d "%~dp0"

if not exist ".venv\installed.txt" (
  powershell -NoProfile -ExecutionPolicy Bypass -File setup.ps1 || goto failed
)

rem Finds Node.js if it was installed during this run.
set "PATH=%PATH%;%ProgramFiles%\nodejs"
rem pythonw runs without a window.
start "" ".venv\Scripts\pythonw.exe" server.py
exit /b 0

:failed
echo.
echo Setup did not finish. Read the message above.
pause
exit /b 1
