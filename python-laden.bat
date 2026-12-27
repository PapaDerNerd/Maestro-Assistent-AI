@echo off
rem Laedt auf Wunsch ein eigenes Python nur fuer den Assistenten in den Ordner "python". Am System aendert sich nichts.
rem Ein vorhandener Ordner "python" wird umbenannt, nicht geloescht. Das neue Python muss vorher einmal starten.
rem Quelle: python-build-standalone von Astral (GitHub), feste Version, Pruefsumme wird verglichen.
setlocal DisableDelayedExpansion
echo.
echo Es wurde kein passendes Python gefunden (gebraucht wird 3.10 oder neuer).
echo Der Assistent kann ein eigenes Python 3.12 laden: ca. 21 MB, nur fuer diesen Ordner.
echo An Windows und anderen Programmen aendert sich nichts.
echo.
echo No suitable Python was found (3.10 or newer is required). The assistant can download
echo its own Python 3.12 (about 21 MB, only inside this folder, nothing else is changed).
echo.
if /i "%MAI_PYTHON_LADEN%"=="ja" goto laden
if /i "%MAI_PYTHON_LADEN%"=="nein" exit /b 1
choice /c JYN /n /m "Jetzt laden? J = ja, N = nein  /  Download now? Y = yes, N = no: "
if errorlevel 3 exit /b 1
if errorlevel 1 goto laden
exit /b 1

:laden
echo.
echo Lade Python ... das dauert meist weniger als eine Minute. / Downloading ...
set "MAI_ORDNER=%~dp0."
set "MAI_QUELLE=https://github.com/astral-sh/python-build-standalone/releases/download/20260718/cpython-3.12.13%%2B20260718-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
set "MAI_SUMME=0d422a1439ec308e03f47df551bc30f5994727c456e414b026d202bcda9b7c1c"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $b=$env:MAI_ORDNER; $z=Join-Path $b 'python-paket.tar.gz'; $t=Join-Path $b 'python-neu'; try { Invoke-WebRequest -UseBasicParsing -Uri $env:MAI_QUELLE -OutFile $z; if (([BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($z))) -replace '-','') -ne $env:MAI_SUMME) { throw 'Pruefsumme stimmt nicht / checksum mismatch' }; if (Test-Path -LiteralPath $t) { Remove-Item -LiteralPath $t -Recurse -Force }; New-Item -ItemType Directory -Path $t | Out-Null; & (Join-Path $env:SystemRoot 'System32\tar.exe') -xf $z -C $t; if ($LASTEXITCODE -ne 0) { throw 'Entpacken fehlgeschlagen / unpacking failed' }; $n=Join-Path $t 'python'; & (Join-Path $n 'python.exe') -c 'import ssl, sqlite3, ctypes'; if ($LASTEXITCODE -ne 0) { throw 'Das geladene Python startet nicht / downloaded Python does not start' }; $p=Join-Path $b 'python'; $w=$null; if (Test-Path -LiteralPath $p) { $w='python-alt-'+[DateTime]::Now.ToString('yyyyMMdd-HHmmss'); Rename-Item -LiteralPath $p -NewName $w; Write-Host ('Vorhandener Ordner python heisst jetzt / existing folder renamed to: '+$w) }; try { Move-Item -LiteralPath $n -Destination $p } catch { if ($w) { Rename-Item -LiteralPath (Join-Path $b $w) -NewName 'python' }; throw } } catch { Write-Host $_.Exception.Message; exit 1 } finally { Remove-Item -LiteralPath $z,$t -Recurse -Force -ErrorAction SilentlyContinue }"
if errorlevel 1 (
  echo.
  echo Das Laden hat nicht geklappt. Bitte Internetverbindung und Virenscanner pruefen oder Python selbst installieren.
  echo The download failed. Please check your connection or install Python yourself.
  exit /b 1
)
echo Fertig. / Done.
echo.
exit /b 0
