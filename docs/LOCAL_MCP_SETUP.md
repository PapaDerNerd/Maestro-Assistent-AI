# Lokale Maestro-MCP-Verbindung

Die erste Implementierungsstufe verbindet den Assistenten über Maestros offiziellen
Local-MCP-Transport (STDIO). Es wird kein Netzwerkport geöffnet.

## Einmalige Einrichtung in Maestro

1. Maestro über Pinokio starten und die Weboberfläche lokal öffnen.
2. **Settings → Agent Access** öffnen.
3. Diese Maestro-Installation auf diesem PC freigeben (**Approve on this PC**).
4. **Local MCP** aktivieren und einen eigenen lokalen Client anlegen.
5. Für den ersten Verbindungstest nur den Scope **observe** vergeben.
6. Als Client-Anwendung eine passende manuelle Einrichtung wählen und den
   angezeigten **Command to Launch** sowie die einzelnen Argumente übernehmen.

Die Einrichtung ist installationsgebunden. Den Befehl nicht auf einen anderen PC
oder eine andere Maestro-Installation übertragen. Niemals Tokens, Browser-Codes
oder andere Zugangsdaten in GitHub, Logs oder Chats einfügen.

## Lokale Konfiguration unter Windows

Der vollständige, von Maestro angezeigte Startbefehl wird lokal als JSON-Array
hinterlegt. Jedes Argument muss ein eigenes Array-Element sein. Keine Shell-
Zusammenfassung, keine zusammengefügte Kommandozeile und keine zusätzlichen
Anführungszeichen innerhalb der Argumente verwenden.

PowerShell-Beispiel (Platzhalter durch die von Maestro angezeigten Werte ersetzen):

```powershell
$env:MAESTRO_MCP_COMMAND = '["PFAD_ZUR_PYTHON.EXE","PFAD_ZU_maestro_mcp.py","--client","LOKALE_CLIENT_ID"]'
```

Falls Maestro einen Arbeitsordner vorgibt, kann er zusätzlich lokal gesetzt werden:

```powershell
$env:MAESTRO_MCP_CWD = 'PFAD_ZUM_MAESTRO_INSTALLATIONSORDNER'
```

Diese Variablen gelten zunächst nur für das aktuelle PowerShell-Fenster. Sie sind
nicht Teil der Projektdateien und dürfen nicht in ein Commit übernommen werden.

## Aktueller Funktionsumfang

- MCP-Handshake (initialize / notifications/initialized)
- Dynamische Werkzeug- und Ressourcenliste
- Read-only Statusabfrage über das ausdrücklich freigegebene Werkzeug get_status
- Modellübersicht, Operationskatalog und Schemaabfrage über die [Katalog-CLI](#operationskatalog)
- JSON-RPC-Anfragekorrelation, Timeouts und kontrolliertes Beenden des Prozesses

Noch nicht freigeschaltet sind execute_operation, Renderstarts, Änderungen,
Löschungen, Modell-Downloads, Updates oder Pinokio-Lifecycle-Aktionen. Die
Implementierung führt keine vom Sprachmodell frei formulierten MCP-Aufrufe aus.

## Hinweis zur ersten Verbindung

Die Umgebungsvariable ist nur ein lokaler Testweg für die Entwicklungsphase.
Die spätere Desktop-App erhält dafür eine lokale Einstellungsseite und einen
geschützten Speicher. Den tatsächlichen Befehl immer aus Agent Access kopieren;
keine Pfade aus Beispielen übernehmen.

## Operationskatalog

Im Projektordner mit der vorhandenen virtuellen Umgebung ausführen.
Bei einer neuen Installation zuerst das Paket mit
`& .\.venv\Scripts\python.exe -m pip install -e .` installieren.

### Vorhandenen Export offline prüfen und durchsuchen

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m maestro_assistent_ai.catalog import .\maestro_operations_all.json
& $py -m maestro_assistent_ai.catalog search --domain director
& $py -m maestro_assistent_ai.catalog search project --scope observe
& $py -m maestro_assistent_ai.catalog search output
```

Der Import erwartet den Gesamtexport mit `count`, `retrieved` und `operations`.
Jeder Eintrag braucht eine eindeutige `operation_id`. Die erste Spalte der
Suche zeigt diese ID. Die Hinweise rechts dienen der manuellen Prüfung.
Auch eine GET-Operation kann erhöhte Rechte erfordern. Kein Suchergebnis
erteilt eine Ausführungsberechtigung.

### Live mit Maestro verbinden

Im selben PowerShell-Fenster muss `MAESTRO_MCP_COMMAND` wie oben eingerichtet sein.
Ohne vorhandenen Export direkt mit `refresh` beginnen.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m maestro_assistent_ai.catalog refresh
& $py -m maestro_assistent_ai.catalog status
& $py -m maestro_assistent_ai.catalog models
& $py -m maestro_assistent_ai.catalog search --domain editor
$id = Read-Host "Exakte operation_id aus der ersten Spalte"
& $py -m maestro_assistent_ai.catalog describe $id
```

`refresh` lädt bis zu 40 Operationen pro Seite. Die Gesamtzahl stammt vom Server.
Bei wechselnden Gesamtzahlen, fehlenden Seiten oder doppelten IDs bleibt der alte
Katalog erhalten. Beide Importwege ersetzen nach erfolgreicher Prüfung
`data/maestro_operations_all.json` im aktuellen Verzeichnis.
`describe` prüft die ID lokal und fragt danach die aktuelle Beschreibung bei Maestro ab.
Bei unbekannten IDs zuerst aktualisieren. Die Suche zeigt API-Metadaten.
Projektinhalte und Ausgabedateien selbst werden nicht abgerufen.

Der Katalog und die Terminalausgaben können lokale Informationen enthalten.
Exporte privat halten und vor dem Teilen prüfen.
