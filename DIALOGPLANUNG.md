# Dialogplanung in Maestro Assistent AI 1.46.3

**Für Tom und Mallemaus reicht Ollama.** Wer das fertige Drehbuch mit denselben Figuren, Requisiten und Einstellungen umsetzen möchte, kann unter „Planen mit“ direkt Ollama wählen. Der Kopierweg entfällt. Ein Planer wird weiterhin benötigt. Wurde bereits ein externer Auftrag gestartet, erwartet er weiterhin eine Antwort.

## Warum vier Planer denselben Videotext liefern können

Der Assistent erkennt Dialoge und bestimmte Übergaben automatisch. Sobald sich die Szenen den Clips zuordnen lassen, baut er die Shots aus dem Drehbuch. Die folgenden Regeln betreffen den englischen Videotext in Auftrag 05. Sie beschreiben auch die gemeinsame Nachbearbeitung der lokalen Planung.

| Feld der KI-Antwort | Einfluss auf den fertigen Videotext |
|---|---|
| Sprecher, Rede, Shot-Anzahl und Startzeiten | Das Drehbuch, die Dialogverteilung und das Zeitfenster bestimmen diese Angaben. Der Assistent setzt auch die Mundregeln ein. |
| shots → beschreibung | Freie Beschreibungen entfallen. Bei genau passender Shot-Anzahl kann eine einzelne erlaubte Geste des Sprechers wie „Tom nods.“ erhalten bleiben, sofern die Szene sie nicht ersetzt. |
| aktionen → nr und aktion | Eine kurze englische Bewegung zur passenden Szenennummer kann eine Lücke füllen. Erkannte Drehbuchhandlungen haben Vorrang. Der Filter verwirft unter anderem Kameraanweisungen, Dialoge und erkannte Requisitenwechsel. |
| shots → danach und endzustand | Der Assistent ermittelt Folgehandlungen und Endzustand aus dem Drehbuch und dem erkannten Requisitenverlauf. |
| konzept → motive | Passende Einträge können den englischen Requisitennamen und die Startposition ergänzen. Für die Zuckerstange gilt der festgelegte Name „candy cane“. |
| soundscape | Im Kompaktmodus bestimmen Szenenbaukasten und Ort die Geräuschkulisse. Die freie Tonbeschreibung der KI entfällt. |
| Konzept, Clipidee, label, prompt_de, image_prompt | Diese haben eigene Aufgaben für Planung, Anzeige und gegebenenfalls das Startbild. Sie werden nicht direkt als englische Shot-Beschreibung angehängt. |

Die Kamera folgt dem Baukasten und den erkannten Drehbuchvorgaben. Steckbriefe, Stil und Format gelten weiterhin. Bei roten Kontinuitätsfehlern baut der Assistent die Shots nochmals ohne freie KI-Gesten und Aktionsvorschläge auf. Konzept und Projektdaten bleiben dabei erhalten.

**Grenzen.** Fehlt ein zuordenbares Drehbuch, kann die Ersatzplanung mit Dialogliste auch Beschreibungen, Folgehandlungen und Endzustände der KI verwenden. In freien Musikvideos gelten andere Regeln. Der Hinweis vor dem Kopieren erscheint, wenn mindestens ein Clip im Kompaktmodus ein Drehbuchgerüst hat. Er garantiert keine identischen Prompts für jedes Projekt.

## Vergleich mit Tom und Mallemaus

Mit dem Drehbuch aus [tests/tom_drehbuch.txt](tests/tom_drehbuch.txt) wurden für Ollama, Claude, Gemini und ChatGPT vier unterschiedliche Antworten simuliert. Variiert wurden unter anderem Beschreibung, Folgeaktion, Endzustand, Zeit, Ton und Anzeige. Der Vergleich erfolgte direkt nach der Prompt-Erstellung, vor der Maestro-Prüfung. Innerhalb jeder Version waren die vier englischen Videotexte bytegleich. Die Titel und Anzeigetexte unterschieden sich. Die vier Originalantworten des Nutzers lagen für diesen Vergleich nicht vor.

| Ein Clip mit genau 10 Sekunden | 1.46.2 | 1.46.3 |
|---|---|---|
| Beginn von Shot 2 | 00:05.833 | 00:04.375 |
| Restzeit für Shot 2 | 4,167 s | 5,625 s |
| Ende von Shot 1 | Tom hält die Zuckerstange | Zusätzlich hat Mallemaus leere Hände |
| Lachen | Both burst out laughing | Tom and Mallemaus burst out laughing |

Für jede nach der Rede geplante Aktion reserviert der Assistent bis zu 1,25 Sekunden. Zusammen dürfen sie höchstens ein Viertel des Clips und nur den Spielraum über der geschätzten Sprechzeit beanspruchen. Der Rest verteilt sich nach Sprechdauer. Bei anderer Cliplänge verschieben sich die Marken. Die leeren Hände werden bei zwei Figuren und einer eindeutig zugeordneten Requisite ergänzt, sofern die freie Figur kein Handmikrofon zugewiesen hat.

Die neue Zeitaufteilung ist eine Schätzung. Ein echter Render muss zeigen, ob Tom seinen Satz vollständig beendet und Mallemaus genug Zeit für die letzte Bewegung hat. Bereits gespeicherte Prompts bleiben unverändert. Für einen Vergleich am besten ein Duplikat neu planen und vor der Freigabe prüfen.

## Technische Prüfstellen

- Externe Antwort und Konzept — claude_bruecke.uebernehmen
- Gemeinsame Nachbearbeitung — planer.kurzfilm_nachbearbeiten und planer.h3_prompt_bauen
- Auswahl, Szenenfolge und Shot-Aufbau — requisiten.kompakt, ablauf, geruest und zusatzaktion
- Regressionstests — tests/test_assistent.py, Klasse Dialog146Test
