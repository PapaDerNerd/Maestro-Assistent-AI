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
- JSON-RPC-Anfragekorrelation, Timeouts und kontrolliertes Beenden des Prozesses

Noch nicht freigeschaltet sind execute_operation, Renderstarts, Änderungen,
Löschungen, Modell-Downloads, Updates oder Pinokio-Lifecycle-Aktionen. Die
Implementierung führt keine vom Sprachmodell frei formulierten MCP-Aufrufe aus.

## Hinweis zur ersten Verbindung

Die Umgebungsvariable ist nur ein lokaler Testweg für die Entwicklungsphase.
Die spätere Desktop-App erhält dafür eine lokale Einstellungsseite und einen
geschützten Speicher. Den tatsächlichen Befehl immer aus Agent Access kopieren;
keine Pfade aus Beispielen übernehmen.
