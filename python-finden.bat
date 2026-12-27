@echo off
rem Setzt PY auf ein Python ab 3.10, das wirklich startet. Der Windows-Platzhalter in "WindowsApps" (leitet nur zum Store) faellt durch.
rem Eigener Pfad: Datei python-pfad.txt neben START.bat, Inhalt nur der Pfad, z. B. D:\Python312\python.exe
set "PY="
if exist "%~dp0python-pfad.txt" for /f "usebackq delims=" %%p in ("%~dp0python-pfad.txt") do call :probe "%%~p"
if not defined PY if exist "%~dp0python\python.exe" call :probe "%~dp0python\python.exe"
if not defined PY call :probe py -3
if not defined PY call :probe python
if not defined PY for /d %%d in ("%LocalAppData%\Programs\Python\Python3*") do call :probe "%%d\python.exe"
if not defined PY for /d %%d in ("%ProgramFiles%\Python3*") do call :probe "%%d\python.exe"
if defined PY exit /b 0
call "%~dp0python-laden.bat" && call :probe "%~dp0python\python.exe"
if defined PY exit /b 0
echo.
echo Kein passendes Python gefunden. Gebraucht wird Python 3.10 oder neuer.
echo   1. Von https://www.python.org/downloads/ installieren
echo   2. Im Installer "Add python.exe to PATH" ankreuzen
echo Liegt Python woanders? Dann den Pfad in die Datei python-pfad.txt schreiben (neben START.bat).
echo.
echo No suitable Python found. Python 3.10 or newer is required.
echo Install it from https://www.python.org/downloads/ or put the path to python.exe
echo into a file called python-pfad.txt next to START.bat.
echo.
exit /b 1

:probe
if defined PY exit /b 0
%* -c "import sys; sys.exit(sys.version_info[:2] < (3, 10))" >nul 2>nul || exit /b 0
set PY=%*
exit /b 0
