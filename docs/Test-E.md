# Prüfbericht zur Testfassung 2.1.0 E

**Die Abnahme am PC steht aus.** Bei D stimmten Stand, Becher und Übergabe. Dino reagierte sichtbar empört. Nach „Klein?“ war ein kurzer zusätzlicher Laut zu hören. Bernd sprach den letzten Satz mit normaler Stimme.

## Was wird kürzer?

| Fassung für Bernd und Dino | D | E | Ersparnis |
|---|---:|---:|---:|
| Entwurf des Assistenten | 1.180 | 851 | 28 % |
| Gespeicherter Director-Text | 2.083 | 1.717 | 18 % |
| H3-Fenster mit Zuordnungen | 2.130 | 1.763 | 17 % |

Alle Zahlen sind **geschätzte Text-Tokens** nach der Ersatzformel von [Maestro](https://github.com/Blizaine/Maestro/blob/e045e83/app/services/h3_prompt_budget.py). Sie zählt Wortgruppen und Satzzeichen, multipliziert die Anzahl mit 1,25, rundet auf und addiert acht. Der lokale Qwen-Tokenizer kann andere Werte liefern. 1.024 ist ein Qualitätsziel. Die Anzeige sperrt weder die Freigabe noch schneidet sie Text ab.

Der Entwurf von D wurde aus dem damaligen Generator und den Angaben aus der MP4 rekonstruiert. Die letzten beiden D-Werte stammen aus der MP4. Für E wurden die gleichen Steckbriefe, der Ort, der Stil und die drei Bildreferenzen mit dem neuen Assistententext kombiniert. Die Funktionen compile_h3_official_prompt und compile_ref2va_prompt_handoff aus Maestro liefen lokal ohne Videogenerierung. Zur Kontrolle ergab dieselbe Verarbeitung für D bis auf die Namensreihenfolge im Satz zur Figurenanzahl den Text der MP4. Die Referenzanweisungen von Maestro erklären einen großen Teil des Unterschieds zwischen Entwurf und H3-Fenster. Der Assistent verändert diese Angaben nicht.

## Änderungen und Prüfumfang

- Für „empört“ erzeugt der Assistent „says indignantly“ (sagt empört). Die alte Form aus D bleibt beim Lesen zulässig. „whispers softly“ (flüstert leise) bleibt erhalten.
- Neu geplante emotionale Dialoge enthalten eine gemeinsame Schweigeregel, einmal Blickkontakt und eine kurze Hochformatangabe. Die Mundregel bleibt pro Zeile erhalten. Unveränderte Positionen und Barrieren werden am Anfang verankert. In späteren Endzuständen stehen weiterhin die Figur, ihre Seite und der Besitzer des Gegenstands.
- Der zusätzliche Ortsplan entfällt bei statischen emotionalen Szenen. Geänderte Standorte oder erkannte Bewegungen im englischen Handlungstext aktivieren ihn. Die Erkennung ist heuristisch. Der feste Ort bleibt erhalten. Neutrale Vergleichsprompts bleiben bytegleich.
- 280 lokale Tests bestanden, mit simulierten Planerantworten und ohne GPU-Render. Chromium auf Deutsch und Englisch mit vier echten MP4s, Wechsel des H3-Fensters und Aktualisierung beim Tippen geprüft. Bei der separaten Maestro-Textprüfung blieben alle drei Sprecherzuordnungen erhalten.

## Test E am PC

1. ZIP in einen eigenen Ordner entpacken und START.bat starten. Keine bestehende Installation überschreiben. Eine Kopie des Projekts D verwenden und neu planen. Gespeicherte Prompts bleiben beim Öffnen unverändert.
2. Dieselben Bilder in derselben Reihenfolge, 3D-Look, 9:16, 544 × 960, Fused Turbo, beide Stimmen auf „Maestro wählt“, vollständige 10,125 Sekunden. Bernd frech, Dino empört, Bernd flüsternd. Shot-Starts bei 0 / 3,3 / 6,3 Sekunden prüfen.
3. In der Promptprüfung den Schätzwert ablesen. Nur nach persönlicher Freigabe rendern. Der Director kann den Seed wechseln.
4. Unter Ergebnis oder Galerie den Originalprompt öffnen und das H3-Fenster auswählen. Hörbar geflüsterte Pointe, keine Zusatzlaute, richtiger Sprecher, ein Becher, sichtbares Anheben und Übergabe, Bernd im Stand und am Ende mit leeren Händen prüfen.

Erst die Hörprobe zeigt, ob die neue Fassung besser funktioniert. Geändertes Verb und geänderte Länge werden gemeinsam getestet. Ein Unterschied lässt sich damit keiner einzelnen Änderung sicher zuschreiben.
