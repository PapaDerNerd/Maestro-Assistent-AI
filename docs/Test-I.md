# Test I · Maestro Assistent AI 2.1.0

## Reihenfolge

1. Falls noch offen, [H2-B](Test-H2.md) mit dem Projekt G und 9,417 Sekunden abschließen. Die ZIP-Datei von H2 bleibt in PR #13 verlinkt.
2. Test I separat entpacken und START.bat starten. Als Vergleich für die hier gezeigten Zeiten dient H2-A mit 10,125 Sekunden. Das Projekt duplizieren, dieselben Bilder verwenden und die Kopie neu planen. Für einen direkten Vergleich mit H2-B stattdessen dessen Projekt und Dauer beibehalten.
3. In Schritt 3 das Aussehen und in Schritt 6 den Requisitennamen prüfen. Gespeicherte Einträge haben Vorrang. Die Testfassung überschreibt sie beim Öffnen nicht. Bei Bedarf die folgenden Angaben nach Abgleich mit dem Bild übernehmen. Änderungen am Steckbrief vor der Neuplanung vornehmen.
4. In Schritt 7 die Zeitmarken und den letzten Besitzer prüfen. Erst nach Freigabe den vollständigen Clip rendern. MP4 und den von Maestro verwendeten Text aufheben. J folgt separat.

| Eingabe | Englisch | Deutsch |
|---|---|---|
| Dino, sofern auf der Vorlage sichtbar | cyan glossy dinosaur, white underbelly, cyan spiked tail, cyan clawed feet | glänzender cyanfarbener Dinosaurier, weißer Bauch, cyanfarbener Schwanz mit Stacheln und cyanfarbene Krallenfüße |
| Requisitenliste | Glühweinbecher = a single red mug | ein einziger roter Becher |
| Automatische Kamera bei zwei Personen | Static locked-off camera at eye level, the same medium two-shot for the whole video. | Feststehende Kamera auf Augenhöhe, beide Figuren im selben halbnahen Bild während des gesamten Videos. |

| Einstellung | H2-A als Vergleich |
|---|---|
| Modell | H3 Fused Turbo, 4 Schritte |
| Format | 544 × 960, 9:16, 24 Bilder/s |
| Länge und Takte | 10,125 s · 0 / 3,300 / 6,300 s |
| Bildreferenzen | Dino, Bernd, Weihnachtsmarkt bei Nacht in derselben Reihenfolge |
| Stimmen und Self Refiner | Maestro wählt beide Stimmen, Self Refiner aus |
| Emotionen | Bernd frech, Dino empört, Bernd flüsternd wie in H2 |

## Prüfergebnis

H2-A springt zwischen 3,083 und 3,125 Sekunden. Bei 3,300 Sekunden ist Bernd bereits draußen. Auch im gelungenen Test D stand die Barrierenregel dreimal. Eine Ursache ist damit noch nicht belegt.

Test I beschreibt die räumliche Aufstellung nur zu Beginn. Zwischenstände können aus sichtbarem Anheben und unverändertem Besitz folgen. Übergaben und der abschließende Zustand bleiben prüfbar. Die Prüfung akzeptiert auch die [manuelle Vergleichsfassung](../tests/test_i_markt.txt). Sie enthält bereits die alternative Flüsteranweisung und Handgeste und ist deshalb kein Ersatz für den automatisch erzeugten Test I.

Die Bildanalyse soll bei nichtmenschlichen Figuren sichtbare Merkmale wie Schwanz oder Krallen bevorzugen. Das ist eine Anweisung an das Bildmodell, keine Garantie für dessen Antwort. Automatische neue Übersetzungen von Becher-Komposita als Weinglas werden korrigiert. Ausdrücklich gespeicherte Projektwerte bleiben erhalten.

291 lokale Tests bestanden. Simulation mit dem Maestro-Compiler, nachgebautem Drehbuch und den alten Aussehens-, Orts- und Stilsätzen von H2-A. Alle drei Sprecherzuordnungen blieben erhalten. Keine roten Prüffehler. Die Länge hängt von den Steckbriefen ab.

| Textstufe | Geschätzte Tokens |
|---|---:|
| Manueller Vorschlag ohne Maestro-Zusätze | 598 |
| Automatischer Test I ohne Maestro-Zusätze | 743 |
| Test I nach simulierter H3-Aufbereitung | 1.652 |
| H2-A aus der MP4 nach H3-Aufbereitung | 2.017 |

Das Qualitätsziel von 1.024 wird nach der Aufbereitung noch überschritten. Für Test I liegt kein echter Render vor. Bei der Abnahme auf Zoom, einen Wechsel des Bildausschnitts, Bernds Position hinter der Theke und die sichtbare Übergabe des einzigen Bechers achten. Geänderte Steckbriefe, Requisiten und Seeds beim Vergleich mitprotokollieren.

## 2.1.0 Test I.1 · Bedienung und Prüfung

Der echte Test I mit Seed 355558159 hielt die Theke über alle drei Dialoge stabil. Im letzten Satz war eine kurze Wiederholung hörbar. Ein Einfluss des Seeds ist offen. Für I2 und I3 denselben geprüften Plan, das Nachtbild, 10,125 Sekunden, die Maestro-Stimmen und dieselben Modelleinstellungen verwenden. Kein Wechsel der Flüsterregie.

- In Easy erscheinen Hinweise zu fehlenden Bildern bei der Besetzung ab Schritt 3.
- Die deutsche Auswahl zeigt „er / sein“, „sie / ihr“ und „geschlechtsneutral“. Die englischen Werte bleiben gespeichert.
- Verneinte Aufstellungen und gekennzeichnete Flüsterzeilen bleiben bei der Korrektur geschützt. Mundbewegungen allein lösen keine Links-rechts-Warnung mehr aus.
- Nach dem Freigabehaken startet der Klick direkt. Bei einem Fehler muss die Freigabe erneut gesetzt werden.

294 lokale Tests bestanden. In Chromium auf Deutsch und Englisch blieben Klicks ohne Haken gesperrt. Der Doppelklick ergab jeweils einen simulierten Auftrag. Kein neuer Render für I.1.
