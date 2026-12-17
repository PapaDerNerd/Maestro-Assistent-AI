@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Maestro Assistent AI.lnk'); $s.TargetPath='%~dp0START.bat'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.IconLocation='%~dp0static\icon.ico,0'; $s.Save()"
echo Verknuepfung "Maestro Assistent AI" (mit Icon) liegt jetzt auf dem Desktop.
echo Falls das alte Bild noch zu sehen ist: Desktop einmal mit F5 aktualisieren.
pause
