# Test F · Maestro Assistent AI 2.1.0

**Ziel** ist eine eindeutige Trennung von Figuren auf beiden Seiten eines festen Ortselements. Im echten Test E standen beide bereits im ersten Bild vor der Theke. Die Sprache war verständlich, die Pointe klang normal gesprochen. Wie gut F im Video funktioniert, ist offen.

## Änderungen gegenüber E

Bei neu geplanten emotionalen Dialogen beginnen die Handlungsanweisungen jedes Shots mit den jeweils festgelegten Positionen und der erkannten Barriere. Die festen Steckbriefe bleiben davor. In jedem Endzustand steht wieder der volle Ortsbezug. Ändert sich eine Position, gilt die neue Zuordnung. Ohne erkannte Nebenrollen schließt die Regie weitere Personen auch im Hintergrund aus.

| Englische Anweisung | Bedeutung |
|---|---|
| says indignantly | sagt empört |
| whispers softly | flüstert leise |
| For this line, Bernd uses a very quiet, breathy, unvoiced delivery. | Bernd spricht diese Zeile sehr leise, hauchig und ohne Stimmton. |

Die akustische Anweisung gilt ausschließlich für die jeweilige Flüsterzeile. Mundregeln, Wortlaut, Shot-Zeiten und die gemeinsame Schweigeregel bleiben erhalten. Die Promptprüfung unterscheidet die Flüsteranweisung von Hintergrundstimmen und erkennt die verneinte Anweisung zum Nebeneinanderstehen.

## Vergleich der geschätzten Tokens

| Verarbeitung | E | F |
|---|---:|---:|
| Entwurf des Assistenten | 816 | 1.056 |
| Director-Text | 1.680 | 1.920 |
| H3-Fenster | 1.726 | 1.966 |

Verwendet wurde Maestros Ersatzformel ohne Qwen-Tokenizer. Das Qualitätsziel liegt bei 1.024. Die räumlichen Wiederholungen haben in F Vorrang. Für diesen Vergleich wurden der Ortssteckbrief des verschneiten Parks, das Weinglas und die Referenzreihenfolge aus dem echten Test E rekonstruiert. Die früheren Prognosen in [Test E](Test-E.md) beruhten auf dem anderen Schauplatz aus D.

Der rekonstruierte E-Entwurf ergab nach der lokalen Maestro-Textaufbereitung exakt den H3-Text der MP4. Für F wurden dieselben Eingaben mit dem neuen Generator und Maestros Funktionen compile_h3_official_prompt und compile_ref2va_prompt_handoff verarbeitet. Alle drei Sprecherzuordnungen blieben erhalten. Die lokale Promptprüfung meldete im rekonstruierten F-Entwurf keine Warnungen. Zusätzlich wurden zwei Figuren am Sofa mit einem Buch geprüft. Die automatisierten Tests verwenden simulierte Planerantworten. Es gab keinen neuen GPU-Render.

## Abnahme auf dem eigenen PC

1. ZIP separat entpacken und START.bat starten. Test E duplizieren und mit unveränderten Bildern, Steckbriefen und Requisit neu planen. Ein vorhandener Prompt wird beim Öffnen nicht umgeschrieben.
2. Dieselbe Reihenfolge der Bilder, den 3D-Look, 544 × 960, Fused Turbo, 10,125 Sekunden und zweimal „Maestro wählt“ beibehalten. Emotionen in der Reihenfolge frech, empört, flüsternd einsetzen.
3. Schritt 7 prüfen. Bernd steht im Stand hinter der Theke, Dino davor. Die Theke bleibt in allen drei Shots dazwischen. Die Startzeiten sind 0 / 3,3 / 6,3 Sekunden. Erst nach persönlicher Freigabe den vollständigen Testclip rendern.
4. Vom ersten Bild bis zum Ende auf Positionen, zusätzliche Verkäufer, sichtbare Übergabe und leere Hände achten. Prüfen, ob Bernds letzte Zeile hörbar geflüstert wird und ob Zusatzlaute auftreten.
5. Für den Vergleich die MP4 und aus der Galerie das H3-Fenster mitbringen. Der Director kann den Seed wechseln. Ein einzelner Render belegt keine allgemeine Wirkung.
