@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONPATH=%CD%\src"
set "PYTHONUTF8=1"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m maestro_assistent_ai.ui
) else (
  py -3 -c "import sys, tkinter; sys.exit(sys.version_info < (3,11))" >nul 2>&1
  if errorlevel 1 (
    python -m maestro_assistent_ai.ui
  ) else (
    py -3 -m maestro_assistent_ai.ui
  )
)
if errorlevel 1 (
  echo Start fehlgeschlagen. Python ab 3.11 mit Tcl/Tk erforderlich.
  echo Hinweise stehen in docs\DESKTOP.md.
  pause
  exit /b 1
)
