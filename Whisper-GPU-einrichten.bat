@echo off
setlocal
title NVIDIA-Dateien fuer Whisper einrichten
cd /d "%~dp0"
echo ==============================================================
echo  NVIDIA-Dateien (cuBLAS + cuDNN) fuer Whisper auf der Grafikkarte
echo ==============================================================
echo.
echo Whisper selbst bringt Maestro schon mit. Hier werden nur die
echo NVIDIA-Bibliotheken in den Ordner "cuda-libs" geladen (ca. 1 GB).
echo Dein Python und Maestro bleiben unveraendert.
echo.
set "PY="
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY (
  echo Kein Python gefunden. Bitte Python installieren und erneut starten.
  pause
  exit /b 1
)
set "ZIEL=%~dp0."
for /f "delims=" %%i in ('%PY% datenordner.py') do set "ZIEL=%%i"
%PY% -m pip install --upgrade --only-binary=:all: --platform win_amd64 --target "%ZIEL%\cuda-libs" nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
if errorlevel 1 (
  echo.
  echo Download fehlgeschlagen. Bitte Screenshot schicken.
  echo Whisper funktioniert trotzdem, dann eben auf dem Prozessor.
  pause
  exit /b 1
)
echo.
echo ==============================================================
echo  Fertig! Maestro Assistent AI neu starten und unter Einstellungen
echo  "Grafikkarte fuer Whisper testen" klicken.
echo ==============================================================
pause
