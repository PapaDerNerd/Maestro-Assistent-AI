# Vom Maestro Assistenten zur KI-Regie

Planstand 17.12.2026 · [Vorlage v1.35.0](https://github.com/PapaDerNerd/maestro-assistent/tree/bccc4cceda98ef0748b98f0999370fd452daa009) · [AI-Prototyp 0.1.0](https://github.com/PapaDerNerd/Maestro-Assistent-AI/tree/60310f1b19242c87378285d14f5673748f41e3fe)

Der bisherige Assistent bleibt für laufende Produktionen erhalten. Die neue App kann derzeit Metadaten lesen und durchsuchen. Sie ist noch kein Ersatz für die Produktionsfunktionen von v1.35.0. Dieser Plan dokumentiert die Zielsetzung. Jede größere Funktion braucht vor der Umsetzung ein eigenes OK nach kurzer Vorstellung von Machbarkeit und Alternativen.

## Was bereits funktioniert und was fehlt

| Bereich | Vorlage v1.35.0 | AI-Prototyp und Entscheidung |
|---|---|---|
| Bedienung | app.py, static, lokale Weboberfläche DE/EN, Easy-Modus | Tkinter auf Deutsch und CLI. Desktop zunächst behalten, Katalog später unter Technik einordnen. |
| Maestro | zustand.py hält den MCP-Client vor. schutz.py prüft die Auslastung. | ui/service.py öffnet pro Abfrage eine Verbindung. Für zusammenhängende Planung eine Sitzung halten und deren Verlust erkennen. |
| Projekte | zustand.py, routen_projekt.py, Sicherungen und Protokoll | Bisher nur lokaler Katalog und Zugriffseinstellungen. Versionierte Projektdatei und getrennte Sitzungsdaten vorsehen. |
| Regie | briefing.py, konzept.py, planer.py, planung.py, stil.py, steckbrief.py | Fachregeln mit Beispielen absichern, unabhängig von Oberfläche und KI umsetzen. |
| Qualität | pruefung.py prüft Namen, Hände, Positionen und Dopplungen. | Die erste Prüfung soll Probleme markieren. Korrekturen als vergleichbaren Entwurf anbieten. |
| KI und Medien | ollama_client.py, whisper_ausrichten.py, werkstatt.py, galerie.py | Keine aktive Integration. Werkzeuge jeweils einzeln erkennen und fehlende Voraussetzungen erklären. |
| Freigabe | render.py vergleicht die bestätigte prepared_id und fragt bei unklarem Start get_submission ab. | Nur vier Lesezugriffe. Vor jeder Erweiterung die Freigabe zentral im Anwendungscode prüfen, auch aus der CLI. |
| Nachdreh und Schnitt | nachdreh.py, schnitt.py, nachbearbeitung.py, export.py | Budget, Schnitt und Ausgabe als getrennte Schritte mit eigenen Tests übernehmen. |
| Betrieb | einrichtung.py, github_update.py, START.bat, Windows-Tests | Bisher PowerShell und Linux-CI. Windows-Start, Diagnose und Hilfe priorisieren. |

## Vorgeschlagene Reihenfolge

Versionsnummern sind Ziele. Keine dieser Versionen wurde hiermit veröffentlicht. Die Python-Standardbibliothek bleibt die Basis. Ollama, FFmpeg und Whisper bleiben externe, optionale Werkzeuge.

| Ziel | Lieferumfang | Abnahme vor dem nächsten Schritt |
|---|---|---|
| 0.2.0 | Lokaler Projektassistent, Pflichtfelder, Stil, JSON mit Datum und Formatversion, atomisches Speichern mit .bak, Windows-Startdatei, Hilfe und Änderungsliste | Musikvideo und Kurzfilm lassen sich offline anlegen, schließen, wieder öffnen und aus Sicherung wiederherstellen. Unvollständige Angaben lösen Rückfragen aus. Kein MCP-Aufruf. |
| 0.3.0 | Figuren, Orte, Requisitenverlauf, Shotliste, H3-Regelprüfung, EN/DE-Vorschau | Eine Tasse wechselt sichtbar vom Tisch in die Hand. Der nächste Clip übernimmt den exakten Zustand. Doppelbelegung, Ortswechsel und Zeitfehler werden erkannt. |
| 0.4.0 | Lokales Ollama, Text und Bild getrennt, Liedtext-Timing über Whisper, manuelle Alternative und Kopier-Brücke | JSON mit Einleitung wird validiert. Ungültige Antworten verändern keinen Plan. Bei belegtem Grafikspeicher warnt die App. |
| 0.5.0 | Maestro-Sitzung, Kontext, Vorprüfung, Freigabetabelle, Renderprognose | Zeitfenster und IDs stimmen mit Maestro überein. Neustart, Ablauf und Änderung verwerfen die Freigabe. Kein Renderaufruf. |
| 0.6.0 | Ein freigegebener Testclip, Auslastungsprüfung, Auftragsjournal, Status und Wiederaufnahme | Erst Simulation, dann separater lokaler Test nach OK. Doppelklick und Verbindungsabbruch erzeugen keinen zweiten Auftrag. |
| 0.7.0 | Vollständige Director-Projekte, Galerie, Sichtung und Nachdrehs | Budgetgrenzen bleiben nach Neustart erhalten. Ein Nachdreh verändert nur den ausgewählten Clip. |
| 0.8.0 | FFmpeg-Schnitt, Übergänge, Titel, Lautheit, datiertes Preset und Ergebnisbericht | Bildgröße, 24 fps, Dauer und synchroner Song werden an einer Testausgabe geprüft. Originale bleiben erhalten. |
| 0.9.0 | Medienimport, Werkstatt, Easy-Modus, automatische Korrektur als Vorschau, DE/EN, Diagnose, Update | Gleichnamige Medien bleiben erhalten. Dialog und feste Sätze bleiben unverändert. Update bei laufendem Render oder falscher Prüfsumme gesperrt. |
| 1.0.0 | Windows-Abnahme und dokumentierter Umstieg | Alte Beispielprojekte nur als Kopie testen. Musikvideo und Kurzfilm vom Briefing bis zum Export gegen die Vorlage vergleichen. |

Für 0.2.0 ist ein lokales Formular mit JSON gut umsetzbar. Eine Weboberfläche wäre näher an der Vorlage, benötigt aber zusätzlichen Schutz für lokale Anfragen. SQLite bietet sich später bei parallelen Projekten und Auftragsjournalen an. Vorhandene Projektformate erst nach Prüfung einer anonymisierten Beispieldatei als kompatibel ausweisen.

## Regeln für jede Produktion

1. Song, Text, Stimmung, Tempo, Figuren, Referenzen, Dauer, Format und Zweck erfassen. Bei Kurzfilmen ist ein Song optional. Fehlende Angaben erfragen. Bis zu drei Genres oder Stimmungen und einen Bildlook wählen.
2. Pro Songabschnitt eine Shotliste mit englischem Maestro-Prompt und deutscher Übersetzung daneben zeigen. Für jede Szene die gewünschten Referenzen nennen und auf ihre globale Wirkung hinweisen.
3. Vor jeder Freigabe Modus, Modell, Workflow, Auflösung, Seitenverhältnis, Clipdauer, Seed, LoRAs, Referenzen, Prompts, Zeitfenster, Renderzeit und VRAM-Ampel tabellarisch anzeigen. Fehlende Messwerte kennzeichnen. H3 Omni Pruned bei 1280 × 704 benötigt laut Erfahrungswert etwa 11 Minuten je 10 Sekunden. 23 solche Clips ergeben rechnerisch 4 Stunden 13 Minuten. Die ebenfalls gemeldeten 3 Stunden 50 Minuten entsprechen 10 Minuten je Clip. Bis zur Kalibrierung beide Werte als Orientierung behandeln.
4. Nur ein ausdrückliches OK für genau die angezeigte Fassung erlaubt Einstellungen und Renderstart. Änderungen erneut auflisten und bestätigen lassen. Uploads und andere Änderungen ebenfalls vorher freigeben lassen.
5. Ergebnis, Abweichungen und nächste Verbesserungen zusammenfassen. Preset mit Datum ohne Sitzungsdaten oder Zugangsdaten speichern.

## Kontinuität und Promptprüfung für H3

- Englisch im Präsens, chronologisch, etwa zwei Handlungsmomente pro Clip. Erster Shot beginnt mit `[Shot 1]`, danach `[Shot N] At MM:SS.mmm, …`. Keine weiteren At-Zeitangaben. Jeden Shot mit `Final state: …` für Figuren und Requisiten abschließen.
- Shot 1 übernimmt den vorherigen Endzustand wortgleich. Aussehen in der Reihenfolge Haare, Brille, Oberteil, Hose, Schuhe, Accessoires festhalten. `Fixed look (identical in every clip):`, `Scene (identical in every clip):` und `Style (identical in every clip):` wortgleich verwenden. Raum konkret beschreiben. Ort und vorgegebene Sitzhaltung beibehalten.
- Pro Gegenstand eine feste Beschreibung mit „a single …“ und je Zeitpunkt genau eine Position. Positionsverlauf im Konzept führen. Nur sichtbare Handlungen ändern Position, Herkunft oder Entfernung. Entfernte Gegenstände anschließend weglassen.
- Eine Bildreferenz pro Figur mit Rollenname, image_intent=identity und character_name. Orte und Stile getrennt halten. Figuren pro Clip benennen, „each appears exactly once“ und „no other people“ verwenden. Das mindert das Risiko unerwünschter Figuren, garantiert aber keine Trennung globaler Referenzen.
- Mikrofon je Person festlegen. Bei keinem Mikrofon „no microphones and no microphone stands anywhere“. Geräteausrichtung beschreiben. Hochformat mit Tiefenstaffelung und gerader Kamera. Keine Bildschrift, Titel separat setzen. Kein Seamless bei Omni.
- Höchstens zwei Stimmen pro Clip. Stimmrolle etwa „the voice of Tom“, audio_intent=voice und character_name=Tom. Dialogmuster `Tom (S1) says, <d>[German] …</d>`. Keine zusätzlichen Gesprächs- oder Lachgeräusche. Korrekturen dürfen Dialoge, Shot-Marken und feste Sätze nicht umschreiben.

## Sicherheits- und Betriebsregeln

- Maestro ausschließlich über Agent Access Local MCP per STDIO. Kein admin, keine Maussteuerung, keine Modell-Downloads und kein Rejoin über Agenten. Nur benötigte Rechte aus observe, generate und manage. Operations-ID, Schema und Scope live prüfen. Ein GET allein reicht nie.
- Für director.music_video oder director.story den get_creation_context abrufen. Ablauf laut Übergabe nach 30 Minuten, frühere Servergrenzen beachten. Zeitfenster und reference_ids unverändert übernehmen. prepare_authored_generation liefert die letztlich anzuzeigende Fassung. Nach Sitzungsverlust neu prüfen.
- Vor Start api.get_jobs auf busy prüfen. Bei unklarem Zustand blockieren. Vor submit_authored_generation die feste request_id `submit-<prepared_id>` dauerhaft vermerken. Bei unklarem Ausgang get_submission abfragen. Keine neue ID erzeugen. Laufende Aufträge nach Neustart abgleichen. Pipeline über api.get_director_pipelines_by_pid mit pid prüfen.
- inspect_take mit fünf Bildern, freigegebene Bewertung über record_take_review, create_polish_budget einmal je Projekt, höchstens drei Nachdrehs pro Clip und zwölf insgesamt. Jeden polish_take einzeln bestätigen und über get_job verfolgen.
- Für 8 GB VRAM Textmodell qwen3:8b und Bildmodell qwen3-vl:8b-instruct getrennt prüfen. Nach H3 bei Bedarf auf manuelles Unload hinweisen. Keine automatische Entladung. Externe KI nur über manuelles Kopieren.
- Medien per Auswahl oder Drag-and-drop ohne Überschreiben unter Import ablegen. Updates nur nach Klick, SHA-256-Prüfung, Sicherung und kontrolliertem Neustart. Bei einer Weboberfläche nur Loopback, Token für POST, Host und Origin prüfen, Request-Body vollständig lesen und Skripte nach den Elementen laden.
- Jede Programmversion erhält Nummer, Änderungsliste in der Hilfe, fertige Dateien, Zielordner und Startanleitung. Simulierte Tests und echte Windows-/Maestro-Abnahme getrennt ausweisen.

## Teststand des Vergleichs

Unter Linux bestanden 144 der 145 Tests der Vorlage. Bei test_zusammenschneiden_mit_blende meldete FFmpeg mit libx264 den Fehler -22. Ursache offen. Vor Übernahme den Übergang unter Windows mit der verwendeten FFmpeg-Version nachstellen. Beim AI-Prototyp bestanden im aktuellen Lauf 27 Tests, der Fenstertest wurde ohne Display übersprungen. Im früheren Lauf mit virtuellem Bildschirm bestanden alle 28 Tests. Keine lokale Maestro-Produktion getestet.
