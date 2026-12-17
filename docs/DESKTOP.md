# Maestro Assistent AI unter Windows

Die Desktop-App zeigt den lokalen Operationskatalog und ruft auf Wunsch
Informationen von Maestro ab. Sie benötigt Python ab 3.11 mit Tcl/Tk.
Ein Webserver ist dafür nicht erforderlich.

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
