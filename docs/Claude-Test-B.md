# Übergabe an Claude · 2.3.0 Test B · PR #16

Test B baut auf 2044ce6 auf. Stabil bleibt 2.2.1. Diese Testfassung in einen eigenen Ordner entpacken und START.bat starten. Intern haben Test A und B die gleiche Versionsnummer. Das Update im Assistenten ist für stabile Releases vorgesehen.

## Nachtrag Test B1 · Umschreiben und Regie

- Die Szenenliste muss mindestens einen Eintrag enthalten. Die gewünschte Laufzeit wird erst nach dem Umschreiben bewertet. Bei leerer, fehlerhafter oder abgeschnittener Antwort folgt ein zweiter Versuch mit dem Ausgangstext und einem konkreten Korrekturhinweis. Scheitert er, bleibt der Text im Eingabefeld.
- Geprüft werden unter anderem Zitate nach einem Doppelpunkt, bestimmte direkt angesprochene Fragen und die Reihenfolge der übernommenen Dialoge. Einfache Wortmuster weisen auf einen möglichen Wechsel von Austausch zu Übergabe hin. Diese Prüfungen können mehrdeutige Texte falsch beurteilen. Sprecher, Ort und Sinn weiterhin mit der Originalidee vergleichen.
- Die Regie erhält je Gruppe nur die erlaubten Szenennummern. Bei falschen Nummern bleiben gültige Zeilen erhalten. Der zweite Versuch fordert die offenen Szenen an.
- Für den Vergleich die unveränderte Idee mit 10 Sekunden Laufzeit erneut umschreiben. Die erste Frage muss vor der Antwort stehen. Die spätere Korrektur, der eigene Austausch, der Schlusssatz, Konfetti und Rettung müssen erhalten bleiben. Die Tests simulieren Ollama.

## So lässt sich der Ablauf prüfen

1. Im Easy-Modus zu Schritt 2 gehen. Eine Originalidee über „Text ins Drehbuch-Format umschreiben“ verarbeiten. Bei einem fertigen Drehbuch „Mit Ollama vorschlagen“ wählen oder die Liste manuell anlegen. Der Originaltext bleibt unter „Originalidee ansehen“ erhalten. Prüfen, ob ein missglückter Versuch, Ursache, Auflösung, Konfetti und der spätere Auftritt als getrennte Aktionen erfasst sind. Die Anzahl ist offen.
2. Zeigt eine Zeile Szene 0, fehlt die Entsprechung laut Modell oder wurde beim Schreiben verändert. Original und Szene vergleichen, Drehbuch korrigieren und die tatsächliche Szenennummer eintragen. Das Modell kann wichtige Teile übersehen. Diese Kontrolle bleibt erforderlich.
3. Pro Handlung die sichtbare englische Aktion, Bedeutung, Szene, Zeitpunkt, Voraussetzungen und Zeitbedarf prüfen. 0 bedeutet vor der ersten Rede oder stumm. 2 bedeutet nach der zweiten Rede dieser Szene. Mit den Pfeilen ordnen und ggf. auch die Zuordnung anpassen. „Pflicht“ ausschalten macht eine Handlung optional. Für parallel mögliche Schlussaktionen dieselbe Voraussetzung eintragen.
4. Über „Liste prüfen und bestätigen“ die Reihenfolge festlegen. Bei Zeitwarnung lässt sich die geschätzte längere Dauer übernehmen. Das ändert die Eingabe. Erst bei der nächsten Planung teilt Maestro den Film in Zeitfenster ein. Die vorgeschlagene Schnittstelle ist ein Richtwert. Die Zuordnung richtet sich nach den tatsächlich gelieferten Fenstern.
5. In Schritt 7 Clip- und Taktzuordnung prüfen. Ein von der KI vorgeschlagener Schwenk ist zunächst aus. Erst „Kameravorschlag übernehmen“ oder eine eigene Auswahl macht ihn wirksam. Vorgaben des Szenenbaukastens haben Vorrang.
6. In der Promptprüfung einen bestätigten Pflichtsatz löschen und erneut prüfen. Erwartet wird ein roter Hinweis mit ID. Auch zwei vertauschte Pflichtsätze im selben Takt müssen auffallen. Den ursprünglichen Wortlaut wiederherstellen und neu prüfen. Es erfolgt kein automatischer Render.

## Technische Änderungen

| Stelle | Aufgabe |
|---|---|
| static/index.html und routen_projekt.py | Gemeinsames Formular für Easy und Profi. Originalidee, bearbeitbare Liste und bestätigte Drehbuchfassung werden im Projekt gespeichert. Die Analyse nutzt die Arbeitssperre. |
| drehbuch.BEAT_REGEL und handlung.vorschlag | Ollama vergleicht den Originaltext mit dem vorliegenden Drehbuch. Fehlende oder verdrehte Handlungen sollen Szene 0 erhalten. Der Abgleich erfolgt nach dem Umschreiben. Alte Projekte lassen sich ohne Liste weiter bearbeiten. |
| handlung.pruefen | Eindeutige IDs. Jede Voraussetzung muss vorher stehen. Fehlende, spätere und zyklische Abhängigkeiten sowie optionale Voraussetzungen für Pflichtaktionen werden abgewiesen. |
| handlung.verteilen, budget und beleg | Gewichtung nach Dialogdauer und Aktion je Szene und Zeile. Die Zuordnung ID → Clip → Takt → vor oder nach der Rede steht im Projekt. Die IDs gelangen nicht als Regietext zu H3. |
| requisiten.ablauf und geruest | Zeilennummern bleiben beim Clipwechsel erhalten. Stumme Folgehandlungen folgen der richtigen Rede. Bestehende Kamera bleibt ohne ausdrückliche Auswahl erhalten. |
| kontinuitaet.bericht und pruefe_freigabe | Nach der Montage und vor der Freigabe wird auch geprüft, ob der bestätigte englische Satz im erwarteten Abschnitt erhalten blieb. Gesprochene Wörter zählen nicht als Bildhandlung. Bei Pflichtaktionen sperrt ein Fehler die Freigabe. |
| dynamik und dialogplan | Bestätigte Aktionen werden dem Planer mitgegeben. Beim Einsatz der Liste stammen die eingefügten Handlungssätze aus der Liste. Manuelle Regieergänzungen bleiben möglich. |

## Grenzen und Prüffragen

- Die ID belegt die Zuordnung. Nach manuellen Promptänderungen wird zusätzlich der normalisierte Wortlaut im Zielabschnitt geprüft. Auch eine sinngleiche Umformulierung kann rot werden. Die Prüfung garantiert keine korrekte Bildausführung.
- Der vollständige Originaltext wird ab der ersten Erfassung gespeichert. Frühere, schon überschriebene Fassungen kann das Programm nicht rekonstruieren. Der Drehbuchhelfer verarbeitet bis zu 6.000 Zeichen mit Hinweis. Bei mehr als 12.500 Zeichen für die kombinierte Listenanfrage wird eine manuelle Liste angeboten. Das ist eine Heuristik.
- Zeitwerte sind Schätzungen. Parallel 0 s, teilweise überlappend 0,7 s, selbständig 1,5 s, Übergabe oder Tausch 2,5 s, Sprecherwechsel 0,5 s. Das Überschreiten durch die Gesamtschätzung ist gelb. Überschreitet die Rede allein das Clipfenster, ist eine Korrektur erforderlich. Eine einzelne Rede kann nicht automatisch geteilt werden.
- Bitte besonders auf doppelte Aktionen aus festem Gerüst und bestätigter Liste, Anschluss bei mehreren Clips, Zuordnung der Pointe und Konflikte mit Gegenständen aus Referenzbildern achten. Ausrüstung und Requisitenklassen folgen in Test C, Musik in Test D.
- Automatisierte Tests verwenden simulierte Antworten und echte Promptmontage. Regressionen mit Bernd/Dino und Tom/Mallemaus ohne zusätzliche Aktionen bleiben Teil der Suite. Neu sind unter anderem eine Szene mit drei Zeilen, stummer Schluss, Clipwechsel, Abhängigkeiten, Kamerazustimmung und Freigabe. Reale Qwen3- und Maestro-Abnahme auf der RTX 4060 ist offen.
