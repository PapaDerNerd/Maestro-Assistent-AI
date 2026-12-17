# Maestro Assistent AI 0.2.2 unter Windows

## Start per Doppelklick

1. ZIP vollständig in einen neuen Ordner entpacken, zum Beispiel
   `F:\Maestro-Assistent-AI-0.2.2`. Die bisherige Installation getrennt lassen.
2. Im Ordner mit README.md auf **START.bat** doppelklicken.
   Die App braucht Python 3.11 oder neuer mit Tcl/Tk. Sie installiert nichts.
   Der Starter verwendet zuerst eine vorhandene .venv, dann den Windows-Python-Launcher
   oder den Befehl python.
3. Im Reiter **Projekt** startet Easy. Wähle Musikvideo, Kurzfilm oder Promo,
   gib einen Namen ein und klicke direkt auf das passende Bildformat.
4. Über **Weiter** gelangst du zu **Song & Dauer**. Bei einem Song ohne Gesang
   „instrumental“ eintragen. Bei Kurzfilm und Promo darf der Song fehlen.
5. Unter **Idee & Stil** die Handlung beschreiben. Bis zu drei Stilknöpfe
   auswählen. Erneutes Anklicken entfernt einen Stil. Für einen eigenen Begriff
   direkt in eines der drei Felder schreiben. Einen Bildlook auswählen.
6. Unter **Figuren & Bilder** Namen und Referenzen ergänzen.
7. **Prüfen** zeigt offene Fragen und die Zusammenfassung. Über **Bearbeiten**
   kannst du zum jeweiligen Abschnitt springen. Die Prüfung kontrolliert die
   Vollständigkeit. Audiodateien werden dabei nicht analysiert.

Über die nummerierte Leiste kannst du Schritte frei wechseln. **Profi-Ansicht**
zeigt alle Eingaben untereinander. Mit **Easy-Modus** geht es wieder schrittweise
weiter. **Strg+S** speichert auch unvollständige Entwürfe. Der Reiter **Technik**
enthält Katalog, Modelle, Systemstatus und Berechtigungen.
JSON-Projekte der Version 0.2.0 lassen sich direkt über **Öffnen** laden.

## Startfehler mit read_payload

Die Meldung bedeutet, dass die geladene client.py die erwartete Funktion nicht
bereitstellt. Das komplette ZIP in einen neuen Ordner entpacken. Dort START.bat
öffnen. Alte Projekte über Öffnen aus dem bisherigen Ordner data/projekte laden.
Keine alten src-, .venv- oder __pycache__-Ordner in die neue Installation übernehmen.
Den alten Ordner bis zur erfolgreichen Prüfung der Projekte behalten.
Bei einem Importfehler im MCP-Modul zeigt der Reiter Technik die Ursache an.

## Projektdateien und Wiederherstellung

Der Standardordner ist `data/projekte` im App-Ordner. Die JSON-Datei enthält Texte
und Pfade. Medien bleiben am ursprünglichen Speicherort. Projektdateien können
private Inhalte enthalten. Vor einem Versionswechsel den Ordner separat sichern.

Beim zweiten und jedem weiteren Speichern bleibt der vorherige Stand als
`.json.bak` erhalten. Über **Öffnen** lässt sich auch eine Sicherung auswählen.
Bei einer beschädigten JSON-Datei bietet die App die vorhandene Sicherung an.
Den wiederhergestellten Entwurf unter einem neuen Namen speichern.
Projektdateien von Maestro Assistent 1.35.0 werden nicht importiert.

Der Projektassistent funktioniert ohne Maestro und Ollama. Er verändert keine
Maestro-Einstellungen und startet keine Renderaufträge.
Die folgenden Anleitungen betreffen den manuellen Start und die Technik-Reiter.

## Start in PowerShell

Im Projektordner mit der vorhandenen virtuellen Umgebung starten.

```powershell
& .\.venv\Scripts\python.exe -m maestro_assistent_ai.ui
```

Bei einer neuen Installation zuerst die Umgebung einrichten.

```powershell
py -3.11 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e .
& .\.venv\Scripts\python.exe -m maestro_assistent_ai.ui
```

Falls das Modul `tkinter` fehlt, in der Python-Installation die Komponente
„Tcl/Tk and IDLE“ ergänzen. Die grafische Umgebung lässt sich mit
`& .\.venv\Scripts\python.exe -m tkinter` testen.

## Ohne Verbindung arbeiten

1. Im **API-Katalog** auf **JSON importieren** klicken und den Gesamtexport
   `maestro_operations_all.json` auswählen.
2. Nach einer ID, einem Pfad oder einem Begriff wie `project` suchen.
   Bereich und Scope lassen sich miteinander kombinieren.
3. Eine Zeile auswählen. Rechts erscheinen Zusammenfassung, Pfad, Prüfhinweis
   und die technischen Daten. Die Trennlinie lässt sich verschieben.

Ein erfolgreicher Import oder eine Aktualisierung ersetzt den lokalen Katalog
in `data/maestro_operations_all.json`. Beim nächsten Start lädt die App diese
Datei automatisch. Immer aus demselben Projektordner starten, damit die
lokalen Einstellungen und der Katalog wiedergefunden werden.

## Live-Abfragen

Vor dem Start [MAESTRO_MCP_COMMAND einrichten](LOCAL_MCP_SETUP.md).
Die App übernimmt die Variable aus dem PowerShell-Fenster beim Start.
Jede Live-Abfrage nutzt eine eigene MCP-Verbindung und schließt sie danach.

- **Systemstatus → Verbindung prüfen** zeigt eine Momentaufnahme der Auslastung
  und das geladene Modell. Der Zeitstempel oben bezieht sich auf den letzten
  erfolgreichen Kontakt. Frühere Ergebnisse bleiben bei Fehlern sichtbar.
- **Modelle → Modelle abrufen** zeigt die von Maestro gemeldeten Modelle.
  Nach Familie filtern oder anhand der Beschreibung suchen.
- **API-Katalog → Katalog aktualisieren** lädt alle Seiten der aktuellen Installation.
- **Live-Schema** ruft die Beschreibung der ausgewählten ID in einem eigenen Fenster ab.

## Berechtigungen

Die vier Lesezugriffe sind anfangs aktiviert. Die App startet ohne Live-Abfrage.
Unter **Berechtigungen** lässt sich jeder Zugriff separat sperren.
Die App speichert die Auswahl in `data/desktop-access.json` im Arbeitsordner.
Änderungen gelten ab der nächsten Anfrage. Lokale Suche und Import bleiben möglich.
Die Einstellungen ändern weder Maestro-Berechtigungen noch die CLI.
Renderstarts, Änderungen und die Ausführung beliebiger Operationen sind nicht verfügbar.

Statusdetails und Schemata können lokale Kennungen enthalten.
Vor dem Teilen von Screenshots auf vertrauliche Daten prüfen.
