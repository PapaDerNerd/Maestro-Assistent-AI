@echo off
title Maestro Assistent AI
cd /d "%~dp0"
call "%~dp0python-finden.bat" || (pause & exit /b 1)
%PY% app.py %*
if errorlevel 1 pause
