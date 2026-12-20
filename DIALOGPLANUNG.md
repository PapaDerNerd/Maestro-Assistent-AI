# Maestro Assistent AI 2.1.0 · Dialogplanung und Render-Tests

## Vergleich mit Bernd und Dino für 2.1.0

**Erster echter Vergleich abgeschlossen, Emotionen noch nicht abgenommen.** Beide MP4s enthalten denselben Dialog. Die B-Fassung enthält alle drei zusätzlichen Regieangaben. Bernds letzte Zeile ist in beiden Videos normal gesprochen. In B ist nach Dinos Antwort ein zusätzliches Sprachfragment hörbar. Dinos empörtes Aufplustern steht schon in der neutralen Handlung. Beide Prompts weisen das Modell an, auch Emotion und Vortragsweise der Stimmproben zu übernehmen. Ob das die abweichende Regie überlagert, ist offen.

| Messung | A – neutral | B – emotional |
|---|---|---|
| Seed | 308700587 | 632550484 |
| Mittlerer Pegel im Fenster 7,3–9,3 s (gesamte Tonspur, ffmpeg volumedetect) | −13,5 dBFS | −12,8 dBFS |

### Test D · Vergleich mit C

Bei C ohne Stimmproben blieben alle drei Emotionen im H3-Text erhalten. Bernd sprach die Pointe normal und wiederholte „zahlst“. Für D ändern sich ausschließlich die englischen Sprechhinweise der zweiten und dritten Zeile. Die erste bleibt als Kontrolle frech. Die beiden älteren Formen mit „says“ werden weiterhin gelesen.

1. Test C duplizieren. Beide Stimmen auf „Maestro wählt“ lassen. 3D-Look, Referenzbilder, Fused Turbo, 544 × 960, 10,125 s, Self Refiner aus und Shot-Starts 0 / 3,3 / 6,3 s beibehalten.
2. Mit dem emotionalen Drehbuch aus B neu planen. Ein schon gespeicherter Prompt wird beim Öffnen nicht umgeschrieben. Auf „exclaims indignantly“ (ruft empört) und „whispers softly“ (flüstert leise) achten.
3. Testclip in voller Länge prüfen und erst nach eigener Freigabe rendern. Die Kurzoption bleibt für Dialoge deaktiviert. Für den Director kann kein identischer Seed vorgegeben werden.
4. Im Ergebnis oder in der Galerie „Originalprompt der MP4“ öffnen. Zwischen gespeichertem Text und H3-Fenster wechseln. MP4 hat Vorrang, JSON bezeichnet eine separate Begleitdatei. Prüfen, ob die Reihenfolge Bernd, Dino, Bernd erhalten ist. Eine technische Zuordnung garantiert keine gelungene Stimme.
5. Hörprobe auf verständliches Flüstern, Wortwiederholung und zusätzliche Laute prüfen. Becherübergabe und Positionen mit C vergleichen. Die echte Abnahme für D steht noch aus.

Die automatischen Tests verwenden simulierte Planerantworten. Sie vergleichen die UTF-8-Bytes der neutralen Prompts für Bernd/Dino und Tom/Mallemaus mit den in 2.0.0 erzeugten Fassungen. Das gilt auch für eine ausdrücklich eingetragene Klammer „(neutral)“.

| Einstellung | Für beide Durchläufe |
|---|---|
| Projekt | Kurzfilm, 10 Sekunden, 9:16, 3D-Animation |
| Ort | Weihnachtsmarkt, Bernd im Glühweinstand hinter der Theke, Dino davor |
| Besetzung | Dieselben Bilder und dieselbe Stimmzuordnung in beiden Projekten |
| Shot-Starts im Test | 0,000 / 3,300 / 6,300 Sekunden |
| Seed | Maestro 4.6.0 Director setzt −1. Die tatsächlichen Seeds beider Videos aufschreiben. |

### A · Neutral

In Easy in Schritt 2 einsetzen. In Schritt 7 Wortlaut, Stimmen und Zeiten prüfen. Erst nach eigener Freigabe rendern.

```text
1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.
Bernd: Einen Glühwein, kleiner Dino?
2. Dino plustert sich auf und zeigt auf sich.
Dino: Klein? Ich bin ein T-Rex!
3. Bernd reicht ihm den Becher über die Theke. Dino nimmt ihn mit beiden Ärmchen.
Bernd: Dann zahlst du auch wie ein Großer!
```

### B · Mit Emotionen

Projekt A duplizieren. In Schritt 2 nacheinander frech, empört und flüsternd wählen. So sollte das Drehbuch danach aussehen.

```text
1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.
Bernd (frech): Einen Glühwein, kleiner Dino?
2. Dino plustert sich auf und zeigt auf sich.
Dino (empört): Klein? Ich bin ein T-Rex!
3. Bernd reicht ihm den Becher über die Theke. Dino nimmt ihn mit beiden Ärmchen.
Bernd (flüsternd): Dann zahlst du auch wie ein Großer!
```

Erneut planen und prüfen. Erst nach erneuter Freigabe rendern. Beim Vergleich auf Bernds hochgezogene Augenbraue, Dinos empörte Stimme und Bernds leise, verständliche Pointe achten. Bleiben Sprecher, Übergabe und Endposition korrekt? Bei verschiedenen Seeds kann auch der Zufall Unterschiede verursachen.

### Regie im englischen Prompt

| Klammer | Englisch ohne Stimmreferenz | Bedeutung |
|---|---|---|
| neutral oder leer | says | ohne Zusatz |
| fröhlich | says cheerfully, smiling brightly | spricht fröhlich und lächelt breit |
| frech | says cheekily, raising one eyebrow | spricht frech und zieht eine Augenbraue hoch |
| empört | exclaims indignantly, puffing up | spricht empört und plustert sich auf |
| traurig | says sadly, lowering his/her gaze | spricht traurig und senkt den Blick |
| wütend | says angrily, frowning | spricht wütend und runzelt die Stirn |
| ängstlich | says nervously, eyes widening | spricht nervös und reißt die Augen auf |
| flüsternd | whispers softly, lips barely parted | flüstert mit kaum geöffneten Lippen |
| rufend | says in a loud call, chin raised | ruft mit erhobenem Kinn |

Bei „traurig“ steht im Prompt nur die passende Form oder der Figurenname. Der Text zwischen den Dialogmarken bleibt unverändert.

## Frühere Render bis 2.0.0

**Stand** · Vier Drehbücher werden mit simulierten Planerantworten im Hoch- und Querformat geprüft. Die Prompt-Erzeugung läuft mit dem Programmcode. Testfassung 2 scheiterte bei A. Testfassung 3 hat A im echten Render bestanden. B1 scheiterte bei Bild und Ton. B2 hatte sauberen Dialog, aber ein vorgeschaltetes Porträt und einen offenen Stand. B3 zeigt beide ab Bild 1, verliert aber ab ca. 3,2 Sekunden Bernds Position. B4 hat die Prüfung von Position, Übergabe und Dialog im echten Render bestanden. Die vier früheren Tom/Mallemaus-Videos gehören zu 1.46.2.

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

## Auswahl in Schritt 6

Bei neu geplanten Projekten schlägt die KI-Regie passende Positionen zum ersten Shot vor. Im Konzept wählst du pro Shot zuerst das Ortselement, dann die Richtung. Am Sofa kannst du zum Beispiel „Neben“ auswählen, am Verkaufsstand „Theke“ und „Vor“. Grundlage sind erkannte Elemente des Drehbuchs, übersetzte Anker und ein eindeutig zugeordneter Ortssteckbrief. Unbekannte Elemente kannst du auf Englisch ergänzen. Ältere Pläne behalten bis zur Neuplanung die allgemeine Auswahl. Rechts erscheint der englische Text für Maestro. Die Auswahl funktioniert lokal ohne KI-Aufruf. Die Felder für eigene Formulierungen erwarten weiterhin Englisch. Eine feste Richtung aus dem Drehbuch bleibt gesperrt. Leere Folgefelder derselben Figur übernehmen die Auswahl bis zur nächsten eigenen Position. Eine Änderung am Drehbuch erfordert eine neue Planung.

## Abnahme auf dem Maestro-PC

**A1 · echter Render der Testfassung 2 mit Seed 800726865, 10,125 s.** Beide Figuren stehen ab dem ersten Bild vor dem Stand an einem separaten Tisch. Zusätzlich zu den drei richtigen Sätzen ist von etwa 2,0 bis 3,1 s eine unverständliche Äußerung zu hören. Das einzige Weinglas wird sichtbar angehoben und übergeben. Im gesendeten Prompt stehen „red wine glass“ (Rotweinglas), nur „the counter“ (die Theke), beide Audioverweise für Bernd und die richtigen drei Zeitmarken. Der Ortssteckbrief beschreibt den Stand ohne Theke. Die Ursache der zusätzlichen Laute ist offen.

**A2 · bestanden mit Testfassung 3.** Der echte 3D-Render mit Seed 26348457 dauert 10,125 s bei 544 × 960 und 24 fps. Bernd bleibt im Stand, Dino davor. Die eingebaute Theke trennt beide durchgehend. Der einzelne rote Becher steht zu Beginn auf der Theke. Bernd hebt ihn sichtbar an. Zwischen etwa 8 und 9 s übernimmt Dino ihn mit beiden Händen. Alle drei Sätze sind verständlich und den richtigen Figuren zugeordnet. Keine zusätzliche Äußerung nach der Frage.

Der gesendete Prompt verwendet „inside the wooden mulled wine stall“ (im hölzernen Glühweinstand) und „the single red cup“ (der einzige rote Becher). Alle drei Shots binden die Theke an die Standfront. Zeitmarken 0 / 3,3 / 6,3 s und beide Verweise auf `<Audio 1>` sind vorhanden. Die Ähnlichkeit mit der ursprünglichen Stimmprobe wurde nicht separat geprüft. Der Bildausschnitt ist weiter als ab der Taille gewünscht. Wegen des geänderten Seeds lässt sich die Verbesserung keiner einzelnen Änderung sicher zuschreiben.

Die automatischen Tests verwenden simulierte Planerantworten und eine Testdatei für die Stimmzuordnung. Sie prüfen den Prompt, keine Ton- oder Bildqualität.

Entpacke das ZIP in einen eigenen Ordner und öffne START.bat. Übernimm deine lokalen Einstellungen und prüfe die Medienpfade. Plane neu, damit keine alten Prompts oder Audioverweise wiederverwendet werden. Gib jeden vollständigen Clip erst nach deiner Prüfung einzeln frei. Eine auf fünf Sekunden gekürzte Vorschau reicht für die Abnahme nicht aus.

| Einstellung | A · zuerst | B · erst nach bestandenem A |
|---|---|---|
| Look und Figuren | 3D-Animation, Bernd und Dino mit denselben Einzelbildern | unverändert |
| Technik | Ollama, dasselbe H3-Modell und dieselbe Auflösung wie beim Vergleich, 9:16, 10 Sekunden | unverändert |
| Schritt 3 | Bernds Stimmdatei auswählen. Bei Dino die bisherige Zuordnung beibehalten. | identische Stimmdateien und Reihenfolge prüfen |
| Ortssteckbrief | A Christmas market with a wooden mulled wine stall with a wooden counter. | A park with a wooden kiosk with a wooden counter. |
| Bedeutung | Weihnachtsmarkt mit hölzernem Glühweinstand und Holztheke | Park mit Holzkiosk und Holztheke |
| Schritt 6 · Ort der festen Elemente | inside the wooden mulled wine stall (im Glühweinstand) | inside the wooden kiosk (im Holzkiosk) |
| Requisite | Glühweinbecher = a single red mug | Lebkuchenherz = a single gingerbread heart |

Der Assistent schlägt den Ortsbezug aus dem Steckbrief vor. Prüfe ihn in Schritt 6 und ergänze „inside the …“, wenn Bernd im Stand stehen soll. Die Positionen „behind the counter“ (hinter der Theke) und „in front of the counter“ (vor der Theke) halten die Theke als Barriere zwischen beiden sichtbar im Prompt. Die Erkennung einfacher englischer Beschreibungen kann bei mehreren Orten oder unklaren Formulierungen eine manuelle Angabe erfordern.

### A · Weihnachtsmarkt

```text
1. Bernd steht hinter der Theke, hebt den einzigen roten Glühweinbecher und lächelt Dino an.
Bernd: Einen Glühwein, kleiner Dino?
2. Dino plustert sich auf und zeigt auf sich.
Dino: Klein? Ich bin ein T-Rex!
3. Bernd reicht ihm den Becher über die Theke. Dino nimmt ihn mit beiden Ärmchen, sein stolzes Grinsen friert ein.
Bernd: Dann zahlst du auch wie ein Großer!
```

In der KI-Regie „Dino steht vor der Theke.“ als Regieentscheidung übernehmen. Den fertigen Prompt nicht von Hand korrigieren.

| Beginn im Prompt | Bild und Ton |
|---|---|
| 0,0 s | Der einzige Becher steht anfangs auf der Theke. Bernd hebt ihn an und spricht mit seiner Stimmprobe. |
| 3,3 s | Nur Dino antwortet. Bernd behält den Becher. |
| 6,3 s | Bernd spricht wieder allein. Dino übernimmt sichtbar denselben Becher. Bernds Hände sind danach leer. |

Die Zeiten sind Vergleichswerte für dieses Drehbuch. Der Assistent gewichtet Rede und Aktionen vor und nach dem Satz. Die Standtheke muss während des gesamten Clips sichtbar zwischen beiden bleiben, besonders nach 1,5 Sekunden.

### B · Kiosk im Park

**B1 · echter Render der Testfassung 3, Seed 744945560, 10,125 s.** Bernd steht vom ersten Bild an mit beiden Füßen im Schnee vor dem Stand. Das zusätzliche Brett unter dem Lebkuchenherz verschwindet nach dem Hochheben. Die Übergabe des einzigen Herzens gelingt. Nach Dinos Antwort sind ungefähr von 6,6 bis 7,7 s zusätzliche Laute zu hören. Der Prompt enthält nur drei Dialogzeilen und beide Audioverweise für Bernd. Er platziert Bernd in allen Shots im Kiosk. Der Steckbrief verwendet „wooden winter market stall“ (hölzerner Wintermarktstand), die Positionen verwenden „wooden kiosk“ (Holzkiosk). Ein ursächlicher Zusammenhang ist unbewiesen.

**B2 · Testfassung 4, echter Render mit Seed 719098419.** Drei verständliche Sätze ohne zusätzliche Laute und eine sichtbare Übergabe. Die ersten sieben Bilder bei 24 fps zeigen Bernd vor Grau und die Überblendung. Ab Bild 8 bei 0,292 s stehen beide an der Theke. Die Hütte ist an der Seite offen, Bernds Beine sind sichtbar. Der Ortssteckbrief beschreibt Dach und Schmuck, keine Wände. Der Prompt untersagt das Einblenden der Referenz bereits. Die Ursache bleibt offen. Der manuelle Schnitt der ersten sieben Bilder gilt nur für diese Aufnahme.

**B3 · Wiederholung mit Testfassung 5.** Gleiches Drehbuch und dieselben Stimmen. Für die gewünschte geschlossene Hütte in Schritt 3 ein passendes Ortsbild verwenden und prüfen, ob der Steckbrief die Bauweise beschreibt. Bei einem offenen Referenzbild kann sich dessen Aufbau durchsetzen. Der Assistent verändert das Bild nicht.

| Feld | Englisch | Deutsch |
|---|---|---|
| Schritt 3 · Ortssteckbrief | A wooden winter market stall in a snowy park with solid wooden side walls, a solid back wall and a full front wall. A single open serving window above a wooden counter is the only opening facing the camera. Snow covers the roof, with garlands and warm lights. | Holzstand im verschneiten Park mit geschlossenen Seitenwänden, Rückwand und durchgehender Front. Nur das Verkaufsfenster über der Holztheke ist zur Kamera hin offen. Schnee, Girlanden und warmes Licht auf dem Dach. |
| Schritt 6 · Ort | inside the wooden winter market stall | im hölzernen Wintermarktstand |

Der Prompt soll beide Figuren bereits im ersten Bild zeigen und Bernd durch das Fenster rahmen. Der Assistent schneidet keine Clips automatisch. **B3 · echter Render, Seed 336121964, 10,125 s.** Beide Figuren ab Bild 1. Bernd hebt das Herz im Stand an. Bei 3,0 s stimmt die Position noch, bei 3,21 s steht er bereits draußen. Zwischen ca. 6,5 und 7,3 s ist eine zusätzliche unverständliche Äußerung zu hören. Übergabe um 8 s, danach hält Dino das Herz. Der gelieferte Text enthält drei Dialoge und Bernds Stimmverweis. Eine Ursache für die zusätzliche Stimme lässt sich daraus nicht belegen.

**B4 · Testfassung 7, echter Render, Seed 35748736.** Der Nutzer bewertet den Clip als gelungen und merkt eine leicht veränderte Hütte an. Im Video (544 × 960, 24 fps, 10,125 s) sind beide Figuren ab dem ersten Bild zu sehen. Bernd hebt das einzige Lebkuchenherz von der Theke und bleibt auch beim weiteren Bildausschnitt im Stand. Dino steht draußen. Um 9,5 s hält Dino das Herz allein und Bernds Hände sind leer. Alle drei Sätze sind verständlich. Zwischen dem zweiten und dritten Satz ist die deutliche Zusatzäußerung aus B3 nicht mehr hörbar.

Der Prompt setzt die Shots bei 0 / 3,3 / 6,3 s. Im Video beginnt Bernds letzter Satz schon vor Abschluss der Übergabe. Die Positionen und der Endzustand stimmen, die genaue Reihenfolge und der Bildausschnitt weichen ab. Anders als bei B3 sind zwei Stimmproben zugeordnet (Dino Audio 1, Bernd Audio 2). Auch der Seed und die Ortsbeschreibung haben sich geändert. Der Test belegt das Ergebnis dieser Kombination. Der Anteil der einzelnen Änderungen bleibt offen.

**Bei Neuanlage aus A**

Für den Vergleich bleiben drei Shots und dieselben Sprecher erhalten. Lege eine Kopie an, tausche den Ort samt Bild und Steckbrief aus und entferne den alten Becher aus der Requisitenliste. Übernimm wieder „Dino steht vor der Theke.“ und plane neu.

```text
1. Bernd steht hinter der Theke, hebt das einzige Lebkuchenherz und lächelt Dino an.
Bernd: Ein Lebkuchenherz, kleiner Dino?
2. Dino plustert sich auf und zeigt auf sich.
Dino: Klein? Ich bin ein T-Rex!
3. Bernd reicht ihm das Lebkuchenherz über die Theke. Dino nimmt es mit beiden Ärmchen.
Bernd: Dann zahlst du auch wie ein Großer!
```

Prüfe denselben Ablauf mit genau einem Herz und sichtbarer Kiosktheke. Achte auf Reste des Weihnachtsmarkts oder Bechers im Prompt.

### Stimme und Protokoll

In den Schritten 7 bis 9 die Stimmprüfung lesen. Bei Bernd muss für beide Sätze `<Audio 1>` stehen, wenn er die erste Stimmreferenz ist. Bei einer roten Meldung für Bernd in Schritt 3 Zuordnung und Dateipfad prüfen und neu planen. Bei „Maestro wählt“ ist keine Probe nötig. Eine eigene Stimmprobe kann den Klang über mehrere Clips stabilisieren. Nur nicht geladene Dateien oder fehlerhafte Audioverweise erscheinen rot. Die Warnung blockiert die Freigabe nicht. Ein korrekter Verweis bestätigt keine hörbare Ähnlichkeit.

Bitte jeweils den tatsächlich gesendeten englischen Prompt und das fertige MP4 sichern. Modell, Auflösung, Dauer, Stimmen und Abweichungen notieren. Bei einem Fehler in A zuerst diesen klären.
