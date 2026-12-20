# Maestro Assistent AI 1.47.0 · Testfassung zur Abnahme

**Stand** · Vier Drehbücher werden mit simulierten Planerantworten im Hoch- und Querformat geprüft. Die Prompt-Erzeugung läuft mit dem Programmcode. Die Bildqualität, die Umsetzung durch H3 und die Stimmen wurden mit dieser Fassung noch nicht gerendert oder abgenommen. Die vier früheren Tom/Mallemaus-Videos gehören zu 1.46.2.

## Was sich bei Dialogen und Übergaben ändert

Der Assistent berechnet Shot-Zahl, Zeitmarken, Mundregeln, Sprecher, Übergaben und Endzustände aus dem Drehbuch. Ollama erhält dieselbe Aufgabe wie Claude, Gemini und ChatGPT. Die externen Chats funktionieren per Kopieren. Das Programm übernimmt ausschließlich englische Requisitennamen und Ortsbezüge aus den beiden Listen. Freie Shot-Texte, Dialoge und Zeiten aus der Antwort werden ignoriert. Die KI-Regie in Schritt 5 kann weiterhin Rückfragen stellen. Reine Musikvideos behalten ihre bisherige Planung.

| Schritt | Was du prüfst |
|---|---|
| 2 · Drehbuch | Bezeichne jede Figur und das feste Element, an dem sie steht oder sitzt. Beschreibe Übergaben sichtbar. |
| 3 · Figuren und Ort | Pro Figur ein eindeutiges Bild. Für einen Außenstand einen passenden Ortssteckbrief verwenden. |
| 5 · KI-Regie | Fehlt eine Startposition, beantworte die Frage und übernimm die Regieentscheidungen ins Briefing. |
| 6 · Konzept | Prüfe die englischen Namen und Positionen. Fehlende Angaben ergänzen. Auch externe Antworten führen zuerst hierher. |
| 7 · Promptprüfung | Vergleiche jeden Endzustand mit dem Drehbuch. Bei einer Namensänderung in Schritt 6 oder 7 ersetzt der Assistent den Namen und verlangt eine erneute Prüfung. |
| 8 und 9 | Den Testclip ausdrücklich freigeben. Die vollständige Produktion bleibt separat freigabepflichtig. |

Das Projekt speichert bestätigte Namen. Beim erneuten Planen werden sie mitgegeben. Namen im gesprochenen Text bleiben beim Ersetzen geschützt. Die Positionsfelder erwarten kurze englische Angaben wie „behind the counter“ oder „on the sofa“. Die Haltung kommt aus dem Drehbuch. Der Assistent ergänzt im Hochformat einen Hinweis zur Tiefenstaffelung. Er schreibt keine bestimmte Figur allein wegen des Orts in den Vordergrund.

Die Erkennung arbeitet mit deutschen Satzmustern. Ungewöhnliche Formulierungen, die Bedeutung englischer Begriffe und die tatsächliche Reichweite der Figuren lassen sich nicht vollständig automatisch prüfen. Fehlende Übersetzungen in Schritt 6 ergänzen. Eigene Requisiten können mit dem exakten Hauptwort aus der Handlung ergänzt werden. Vor der Bestätigung den Prompt prüfen, besonders bei Ortswechseln und mehreren Requisiten. Die alte Reparatur eines beschädigten deutschen Drehbuchexports bleibt für den Import erhalten.

## Abnahme auf dem Maestro-PC

Die Testfassung in einen eigenen Ordner entpacken und START.bat starten. Den bisherigen Assistenten vorher beenden. Im neuen Ordner die lokale Konfiguration kontrollieren. Für den Test ein neues Projekt verwenden. Der offizielle Updater bleibt bis zur Abnahme bei der bisherigen Veröffentlichung.

| Einstellung | Vorschlag |
|---|---|
| Projekt | Lebkuchenherz am Außenstand, Kurzfilm |
| Workflow | Director · director.story |
| Modell | Bereits installiertes H3-Videomodell des letzten funktionierenden Tests |
| Dauer und Format | 1 Clip, etwa 10 Sekunden, 9:16 |
| Auflösung und Seed | Vom gewählten Maestro-Workflow unterstützte Hochformatauflösung prüfen, Seed im Director automatisch |
| Ort | Offener Glühweinstand auf einem verschneiten Weihnachtsmarkt, draußen bei Nacht. Eine feste Holztheke. Keine Bar im Innenraum. |
| Besetzung | Bernd hinter der Theke, Dino davor. Je ein Referenzbild, keine weiteren Personen. |
| Stil | Anime, ruhige Kamera, kein Mikrofon, keine Musik |
| Planer | Ollama oder eine der drei Kopierbrücken |
| Requisite | Lebkuchenherz = a single gingerbread heart |

### Drehbuch zum Einfügen

    1. Bernd steht hinter der Theke am Glühweinstand und hebt das Lebkuchenherz. Dino steht vor der Theke.
    Bernd: Für dich!
    2. Dino nimmt das Lebkuchenherz.
    Dino: Danke!

### Was im Ergebnis zu sehen und zu hören sein muss

| Zeitpunkt | Bild und Ton |
|---|---|
| Start | Genau ein Herz liegt auf der Theke. Bernd und Dino stehen auf den richtigen Seiten. Der Außenstand ist erkennbar. |
| Shot 1 | Bernd hebt das Herz sichtbar an und sagt „Für dich!“. Dino spricht noch nicht und hat leere Hände. |
| Shot 2 | Bernd übergibt dasselbe Herz an Dino. Nur Dino sagt „Danke!“. |
| Ende | Dino hält das einzige Herz. Bernds Hände sind leer. Keine ungeplante Bewegung, keine weiteren Stimmen. |

**Abnahmeprotokoll** · Bitte den tatsächlich an Maestro übergebenen englischen Prompt und das fertige MP4 aufheben. Vermerke Modell, Auflösung, Dauer, Planer, eventuelle Handkorrekturen und die hörbare Sprecherzuordnung. Eine grüne Promptprüfung allein belegt keine erfolgreiche Videoabnahme.
