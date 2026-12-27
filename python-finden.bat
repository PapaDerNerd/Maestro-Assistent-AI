@echo off
cd /d "%~dp0"
rem Setzt PY auf ein Python ab 3.10, das wirklich startet. Der Windows-Platzhalter in "WindowsApps" (leitet nur zum Store) faellt durch.
rem Eigener Pfad: Datei python-pfad.txt neben START.bat, Inhalt nur der Pfad, z. B. D:\Python312\python.exe
rem Pfade laufen ueber KAND: "call" mit einem Pfad als Argument verschluckt Prozentzeichen im Ordnernamen.
set "PY="
set "KAND="
if exist "python-pfad.txt" for /f "usebackq delims=" %%p in ("python-pfad.txt") do (set "KAND=%%~p"& call :datei)
set "KAND=%~dp0python\python.exe"
if not defined PY call :datei
if not defined PY call :befehl py -3
if not defined PY call :befehl python
if not defined PY for /d %%d in ("%LocalAppData%\Programs\Python\Python3*") do (set "KAND=%%d\python.exe"& call :datei)
if not defined PY for /d %%d in ("%ProgramFiles%\Python3*") do (set "KAND=%%d\python.exe"& call :datei)
if defined PY exit /b 0
call .\python-laden.bat || goto fehlt
set "KAND=%~dp0python\python.exe"
call :datei
if defined PY exit /b 0
:fehlt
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

:datei
if defined PY exit /b 0
if not exist "%KAND%" exit /b 0
"%KAND%" -c "import sys; sys.exit(sys.version_info[:2] < (3, 10))" >nul 2>nul || exit /b 0
set PY="%KAND%"
exit /b 0

:befehl
%* -c "import sys; sys.exit(sys.version_info[:2] < (3, 10))" >nul 2>nul || exit /b 0
set PY=%*
exit /b 0
