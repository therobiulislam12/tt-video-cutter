@echo off
cd /d "%~dp0"

if not exist ".venv\installed.txt" (
  echo First run: installing the tools. This takes a minute or two...
  python -m venv .venv || goto failed
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
  echo ok> ".venv\installed.txt"
)

if not exist "Video Cutter.lnk" powershell -NoProfile -Command "$p = (Get-Location).Path; $s = (New-Object -ComObject WScript.Shell).CreateShortcut($p + '\Video Cutter.lnk'); $s.TargetPath = $p + '\.venv\Scripts\pythonw.exe'; $s.Arguments = 'server.py'; $s.WorkingDirectory = $p; $s.Save()"

rem pythonw runs without a window.
start "" ".venv\Scripts\pythonw.exe" server.py
exit /b 0

:failed
echo.
echo Something went wrong. Read the message above.
pause
exit /b 1
