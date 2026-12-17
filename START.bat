@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -I -S -X utf8 start_desktop.py
) else (
  py -3 -I -S -c "import sys, tkinter; sys.exit(sys.version_info < (3,11))" >nul 2>&1
  if errorlevel 1 (
    python -I -S -X utf8 start_desktop.py
  ) else (
    py -3 -I -S -X utf8 start_desktop.py
  )
)
if errorlevel 1 (
  echo Start fehlgeschlagen. Bitte die genaue Meldung oben beachten.
  echo Hinweise stehen in docs\DESKTOP.md.
  pause
  exit /b 1
)
