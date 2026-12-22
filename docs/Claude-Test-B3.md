# Test B3 · Maestro Assistent AI 2.3.0 · PR #16

Separat entpacken und START.bat starten. Intern bleibt die Version 2.3.0. Diese Testfassung ändert den stabilen Updater nicht.

## Praxistest

1. Im Easy-Modus das ursprüngliche Projekt als Kopie öffnen oder die ursprüngliche Idee erneut umschreiben. Bei vorhandenen Entwürfen zuerst „Originalidee ansehen“ kontrollieren. „Mit Ollama vorschlagen“ ersetzt nach Bestätigung die bisherige Liste. Alte Projekte ohne gespeicherte Originalidee können verlorene Inhalte aus einem bearbeiteten Drehbuch nicht rekonstruieren.
2. Zehn Sekunden als Ausgangswert beibehalten. In Schritt 2 die Bewegungen einzeln ansehen. Erst scheitert der Versuch sichtbar. Es folgen der Blick auf die eigenen Hände, die Suche, das Wegwerfen, das Finden und der eigene Austausch. Prüfen, ob die erfolgreiche Geste, Konfetti und Rettung zeitlich getrennt erhalten sind. Die Anzahl ist offen.
3. „Nach Dialogzeile“ zählt innerhalb der Szene. In einer Szene mit nur einer Rede sind 0 (davor) und 1 (danach) gültig. Szene 0 ist eine offene Zuordnung. Stelle im Drehbuch und Bewegung vor dem Bestätigen prüfen. Eine rote Meldung muss eine Bestätigung verhindern.
4. Abhängigkeiten anhand der IDs kontrollieren. Bei einer fehlenden oder zu spät eingeordneten Voraussetzung muss die Bestätigung scheitern. Die Zeit wird aus den geprüften Handlungen und echten Redezeilen berechnet. Die vorgeschlagene längere Dauer lässt sich vor der Neuplanung übernehmen.
5. Die vier Dialoge im fertigen Prompt einzeln mit dem Ausgangstext vergleichen. Die Bewegungssätze dürfen keine Dialoge enthalten. Erst nach dieser Kontrolle rendern. Für den nächsten Vergleich reichen die Liste, die Zeitmeldung und der englische Prompt.

## Änderungen gegenüber B2

- bewegung.py zerlegt die Originalidee und fragt danach gezielt nach ausgelassenen oder zusammengefassten Aktionen. Korrekturen verweisen auf Entwurfsnummern. Erst danach entstehen die B-IDs. Bei ausgefallener Gegenprüfung erscheint ein Hinweis.
- Für bis zu vier IDs je Anfrage werden Position im Drehbuch, zeitliche Einordnung, Gastauftritt und frühere Voraussetzungen angefordert. Das Schema enthält nur vorhandene Kombinationen aus Szene und Zeile sowie ein Zeichen für ungeklärte Fälle. Fehlerhafte Zuordnungen gehen noch einmal an das Modell. Ungeklärte Fälle bleiben in Szene 0. Bei fehlenden Voraussetzungen zu Scheitern, Austausch, Pointe oder Rettung kann eine Nachfrage erfolgen. Ein Scheitern ohne Bezug erhält als Vorschlag den letzten Versuch derselben Szene.
- Für jede Aktion gibt es eine kurze englische Beschreibung. Fehlerhafte Felder erhalten einen weiteren Versuch. Erfolgreiche Felder bleiben erhalten. Bei einem zweiten Ausfall bleibt die Zeile editierbar. Fehlende Hauptbewegungen sperren die Bestätigung. Optionale Felder dürfen leer bleiben.
- Die Anfragen der Handlungsliste laufen nacheinander ohne Thinking. Der separate Handlungsbogen versucht bei abgeschnittener oder ungültiger Thinking-Ausgabe einmal die kürzere Variante ohne Thinking. Der Kontext bleibt bei 8.192 Tokens. Das Programm prüft eine Zeichengrenze pro Anfrage. Das ist keine exakte Tokenmessung. Mehr Aufrufe können die Gesamtlaufzeit verlängern.

## Prüfgrenzen

tests/test_b3.py verwendet eine allgemeine Szene mit einem misslungenen Schnippversuch. Simulierte Ollama-Antworten liefern drei zusammengefasste Einträge, eine Korrektur auf elf Aktionen, eine ungültige Zeilennummer und einen Satz mit Rede im Bewegungsfeld. Die echte Montage und Freigabe prüfen unter anderem die Reihenfolge der vier Redezeilen und Bewegungen. Die elf Aktionen sind Testdaten. Die Software hat keine feste Zielzahl.

Eine zweite KI-Prüfung kann dieselbe Handlung übersehen. Abgleich und Sprachfilter erkennen viele typische Fehler, garantieren aber keine vollständige inhaltliche Übereinstimmung. Eine reale Messung mit Qwen3:8b auf der RTX 4060 und ein neuer Maestro-Render stehen aus.
