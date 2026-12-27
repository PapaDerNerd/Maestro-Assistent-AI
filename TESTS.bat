@echo off
title Maestro Assistent AI - Selbsttest
cd /d "%~dp0"
call "%~dp0python-finden.bat" || (pause & exit /b 1)
%PY% tests\test_assistent.py
echo.
pause
