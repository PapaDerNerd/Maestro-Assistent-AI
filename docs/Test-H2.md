# Test H2 · Maestro Assistent AI 2.1.0

**G ist der Vergleich. H entfällt.** In G springt Bernd bei 3,000 s vor die Theke. H2 behält die Kameraanweisung aus H und ersetzt die beiden späteren Schnittmarken durch Zeitangaben innerhalb einer Einstellung. Gegenüber G ändern sich also zwei Dinge. Der Versuch prüft ihre gemeinsame Wirkung.

## Zweimal mit denselben Einstellungen testen

1. ZIP separat entpacken und START.bat starten. Projekt G duplizieren. Das Original behalten. Die Kopie neu planen, da gespeicherte Prompts beim Öffnen unverändert bleiben.
2. In Schritt 7 die drei Dialogtakte unten kontrollieren. In der eigentlichen Handlung steht genau eine Shot-Marke. Maestros technische Referenzliste kann dieselbe Nummer mehrfach nennen.
3. Den vollständigen Clip nach persönlicher Freigabe rendern. Danach denselben geprüften Prompt mit identischen Referenzen für einen zweiten unabhängigen Render verwenden. Bei einer Kopie die neue Prüfung und Freigabe beachten. Beide Ergebnisse getrennt aufheben.
4. Zum Vergleich je Durchlauf die MP4 und den tatsächlich verwendeten H3-Text aus der Galerie sichern. Den vom Director vergebenen Seed notieren.

| Einstellung | H2-A und H2-B |
|---|---|
| Vergleich | G, Seed 912346448 |
| Bilder in Reihenfolge | Dino, Bernd, Nachtbild aus D/G |
| Look | 3D-Animation, Komödie |
| Modell | H3 Ref2VA Fused Turbo, 4 Schritte |
| Format | 544 × 960, 9:16 |
| Dauer | 226 Bilder bei 24 fps, rund 9,417 Sekunden |
| Stimmen | Für beide „Maestro wählt“ |
| Self Refiner | Aus |
| Kamera und Übergänge | Im Baukasten frei lassen |
| Emotionen | Frech, empört, flüsternd |

| Marke in der Regie | Bedeutung | Dialog |
|---|---|---|
| `[Shot 1] At 00:00.000,` | Beginn der Einstellung | Bernd fragt „Einen Glühwein, kleiner Dino?“ |
| `At 00:03.000, without a cut,` | Bei 3,0 s ohne Schnitt | Dino antwortet „Klein? Ich bin ein T-Rex!“ |
| `At 00:05.800, without a cut,` | Bei 5,8 s ohne Schnitt | Bernd sagt „Dann zahlst du auch wie ein Großer!“ |

## Abnahme

| Beobachtung | H2-A | H2-B |
|---|---|---|
| Bernd bleibt im Stand, Dino draußen, Theke dazwischen | offen | offen |
| Kein Bildsprung bei 3,0 und 5,8 Sekunden | offen | offen |
| Ein Becher, sichtbares Anheben und Übergabe, Bernds Hände danach leer | offen | offen |
| Drei verständliche Zeilen mit richtigem Sprecher ohne Zusatzlaute | offen | offen |
| Dinos Empörung und Bernds Flüsterlautstärke dokumentiert | offen | offen |

## Technische Prüfung

Der Assistent behandelt einen Zeitwechsel ohne Schnitt als eigenen Takt für Zeitprüfung, Dialogabgleich, Endzustände, Korrektur und Nachdreh. Das gilt auch bei neutraler Spielweise. Bei expliziten Schnitten bleibt die Mehrfach-Shot-Form verfügbar. Die neue Regel greift bei ortsfesten Kurzfilmdialogen mit mindestens zwei Dialogtakten. Ortswechsel und freie Kamerawünsche werden unter anderem anhand von Schlüsselwörtern erkannt.

Die lokale Simulation verwendete den H2-Generator mit rekonstruierten Angaben aus G, den festen Beschreibungen und dem Umgebungston aus G sowie Maestros Textaufbereitung (e045e83). Alle drei Sprecherzuordnungen blieben erhalten. Zeitprüfung, Dialogabgleich und Kontinuitätsprüfung meldeten vor und nach der Aufbereitung keine Fehler. Geschätzt 1.973 Tokens im Director und 2.020 im H3-Fenster. Der H3-Text stimmt bis auf die Kameraregel und die beiden Markierungen mit G überein.

Die Tests belegen die Textverarbeitung. Ob H3 die Bildaufteilung einhält, ist offen. Erst nach den beiden Durchläufen folgen separat I zur Kürzung und J zum Flüstern.

Alle 288 lokalen automatischen Tests bestanden. Die Tabellenbeschriftung wurde zusätzlich in Deutsch und Englisch mit Node geprüft.
