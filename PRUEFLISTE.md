# Prüfliste für Maestro Assistent AI 1.37.0

| Prüfung | So testest du sie | Erwartetes Ergebnis |
|---|---|---|
| 1. Online-Update | Bei einem Verbindungsabbruch erneut prüfen. | Der Assistent versucht den Abruf bei vorübergehenden Fehlern bis zu dreimal. Bei falscher Prüfsumme wird nichts installiert. |
| 2. Sprecher ersetzen | Dino als Figur wählen. Unter eine nummerierte Szene „Dnio: Hallo!“ schreiben. In der Warnung Dino auswählen und „Sprecher ersetzen“ anklicken. | Nur die Sprecherangaben von Dnio ändern sich. Gesprochene Wörter und Szenenbeschreibungen bleiben gleich. |
| 3. Dialog im Prompt | Nach der Übernahme eine Dialogzeile aus dem englischen Prompt entfernen oder den Sprecher ändern. | Eine rote Meldung erscheint unter dem Prompt. Nach der Korrektur „Änderungen prüfen lassen“ wählen. Geprüft wird der Prompt vor dem Rendern. Die Tonspur muss separat angehört werden. |
| 4. Konzept | Konzept erstellen und vor Übernahme die Freigabe öffnen. | „Konzept noch nicht übernommen“ erscheint. Erst nach der Übernahme werden die Prompts erstellt. |
| 5. Referenzbild | Nur Dino als Bild wählen. „1. Bernd winkt Dino zu.“ eingeben und darunter „Bernd: Hallo!“ | Der Assistent meldet, dass Bernd spricht und kein Bild hat. Wenn Bernd eine eigene Figur ist, sein eigenes Bild hinzufügen. Bei einem Tippfehler stattdessen den Sprecher ersetzen. |
| 6. Werkstatt | Unter „Bild erzeugen“ Name und Beschreibung eingeben, prüfen lassen und den Text ändern. | Prompt und Übersetzung erscheinen vor der Freigabe. Nach Änderungen erneut prüfen. Erst „OK – erzeugen“ startet das Bild. Das Ergebnis wird unter Bilder im Medienordner gespeichert. |

Für unbekannte Namen ohne Bild die Zeile in der Form Name: „Gesprochener Text“ eingeben, falls der Name nicht in der Szene vorkommt. Nach Änderungen am Drehbuch das Konzept neu erstellen. Während eines Renders kein Update einspielen.

## 1.38.0 – Sprache

1. Im Kurzfilm unter „Dialogsprache“ Deutsch wählen und die Oberfläche auf Englisch stellen. „Hallo!“ bleibt im englischen Prompt mit der Marke [German] erhalten.
2. Unter „Automatisch je Dialogzeile“ einen deutschen und einen englischen Satz ausprobieren. Die Marken bei kurzen oder mehrdeutigen Zeilen kontrollieren.
3. In der Shotliste eine deutsche Regieanweisung ergänzen und erneut prüfen. Der englische Prompt behält Shot-Marken, Zeitangaben und die gesprochenen Sätze.
4. Eine falsche Dialogmarke eintragen und den Warnhinweis prüfen. Änderungen vor dem Rendern erneut freigeben.
5. Die deutsche Fassung mit allen Shots, dem Endzustand und der Geräuschkulisse vergleichen. Fehlt die Übersetzung, Ollama prüfen und „Änderungen prüfen lassen“ wählen.

## 1.40.0 – Ablauf in Easy und Profi

1. Im Easy-Modus zwischen Musikvideo und Kurzfilm wechseln. Songabschnitte nur im Musikvideo anzeigen. 4 und 301 Sekunden sowie Sprünge über fehlende Angaben abweisen.
2. In Schritt 7 die Clipkarten öffnen. Figuren und Requisiten mit dem Drehbuch vergleichen. Bei Bernd und Dino den Endzustand des ersten Clips in der nächsten Eröffnung prüfen.
3. Einen Clip für den Test auswählen. Auswahl ändern und erneut prüfen. Kein Render ohne separates OK. Zum Überspringen direkt zur Freigabe gehen.
4. Nach dem Häkchen das Briefing ändern und speichern. Der alte Plan muss gesperrt bleiben. Bei geänderten Prompts und Requisiten erst erneut prüfen.
5. In Profi frei zwischen allen vier Seiten wechseln. Promptprüfung und Testclip bleiben auf Seite 2, Renderfreigabe auf Seite 3. Deutsch und Englisch vergleichen.

## 1.40.1 – Sprachprüfung am Glühweinstand

1. Einen alten Plan öffnen und in der Promptprüfung „Änderungen prüfen lassen“ wählen. Ohne Bildpflicht im Workflow darf kein Bildprompt die Freigabe blockieren. Referenzbilder müssen erhalten bleiben.
2. „A wooden Glühwein stall“ und Bernds deutsche Dialogzeile prüfen. Im Regietext muss „mulled wine stall“ stehen. Die Rede muss unverändert bleiben.
3. Bei gescheiterter Übersetzung die rot markierte Stelle korrigieren und erneut prüfen. Kein Hinweis auf ein fehlendes Konzept, solange die Sprachprüfung blockiert.
4. „Cheerful holiday music“ soll keine Stimmenwarnung auslösen. „People cheering“ muss weiterhin erkannt werden.
5. „A single red mulled wine cup“ und den letzten „Final state“ kontrollieren. Die Anzeige liest Prompttext. Eine tatsächliche Übergabe kann nur am Video überprüft werden.

## 1.40.2 – Bernd und Dino

- [ ] Zwei Dialogzeilen ergeben zwei Shots mit je einem Final state. Bernd hebt erst den einzigen Becher von der Theke. Dino antwortet vor dem Griff. Nur bei ausdrücklicher Übernahme hält ihn danach Dino, Bernds Hände sind leer.
- [ ] Keine erfundenen Requisiten, Mikrofone, Stimmen, Musik oder Gläsergeräusche. Kein Gruppenhinweis für zwei Figuren in 9:16.
- [ ] Projekt duplizieren, erneut öffnen und prüfen. Original bleibt erhalten. Kopie braucht neue Freigabe. Look ändern und übrigen Prompt exakt vergleichen.
- [ ] Realistisch mit 3D-Bildbeschreibung wählen. Hinweistexte, Wortmarkierung, Übersetzungswiederholung, Seed-Anzeige und große Freigabe in beiden Sprachen kontrollieren.
- [ ] KI-Regie und alle Kopierwege mit Claude, Gemini und ChatGPT prüfen. Keine Dateien automatisch übertragen. Bei defektem Bild-JSON zweiten Versuch und vollständige Fehlermeldung prüfen.
- [ ] Auf dem Ziel-PC nach Freigabe die tatsächliche Sprecherfolge, Handbewegungen, Filmton und Kameraschnitte prüfen.

## 1.41.0 – KI-Regie

- [ ] Easy und Profi, Deutsch und Englisch. Bernd und Dino mit drei Szenen und drei Zeilen prüfen. Drehbuch nur einmal im Auftrag. Keine veralteten Kameravorschläge.
- [ ] Größenverhältnis, Ärmchen und Becherverlauf im Bericht prüfen. Fehlende Angaben von tatsächlichen Widersprüchen unterscheiden. Je Shot Sprecher, Kamera, Bewegung, Begründung und Endzustand überprüfen.
- [ ] Auswahl und eigene Antwort kombinieren. Dauer im Entwurf von 10 auf 15 s ändern. Erst Übernahme ändert Projektfelder. Danach speichern und neu prüfen.
- [ ] Bei allen Kopierwegen nach Drehbuchänderung veraltete Antwort abweisen. Lokale Bildanalyse und Referenzabgleich mit echten Bildern separat prüfen.

## 1.41.1 – Kontinuität

- [ ] Bernd und Dino, ein roter Becher. Start auf der Theke, nach Shot 1 und 2 bei Bernd, nach sichtbarer Übergabe bei Dino. Bernds Hände sind dann leer.
- [ ] Wechsel ohne Übergabe, falsche Besitzer, Glas statt Becher, freie Hände im festen Steckbrief, zusätzliche Bank und Kamerafahrten prüfen. Drehbuch mit ausdrücklich erlaubter Bank zum Vergleich.
- [ ] Clipkarten auf Deutsch und Englisch samt Wiederöffnen prüfen. Bei Rot keine Freigabe. Nach Korrektur neu prüfen.
- [ ] Beim Kürzen alle Dialoge, Zeitmarken und Endzustände vergleichen. Erst nach OK den Testclip prüfen.

## 1.42.0 – Szenenbaukasten

- [ ] Easy Schritt 4 und Profi auf Deutsch und Englisch öffnen. Ohne Vorgaben alte Projekte unverändert laden.
- [ ] Bernd hinter der Theke, Dino davor, Nacht, warmes Licht, Schnee. Quellen und abweichende Angaben prüfen. Vorschläge einzeln und gemeinsam übernehmen.
- [ ] Schwenk nur für Szene 2, eigene Geräusche, „KI entscheidet“ und „Wie Video“ testen. Speichern und neu öffnen. Szenentext ändern und Zuordnung kontrollieren.
- [ ] Angaben mit lokalem Modell und in den drei Kopieraufträgen prüfen. Konflikte erhalten, bereits beantwortete Fragen auslassen. Dialoge und Endzustände im Prompt vergleichen.
- [ ] Musikvideo mit Song und ohne Szenenwechsel prüfen. Geänderte Vorgaben müssen die Renderfreigabe zurücksetzen.

## 1.42.1 – Drehbuchtreue und Requisiten

- [ ] Bernd und Dino im Anime-Look ohne Handkorrektur. Drei Sätze, drei Shots. Der rote Becher bleibt bis einschließlich Shot 2 bei Bernd hinter der Theke. Nur in Shot 3 wechselt er sichtbar zu Dino.
- [ ] Tom und Mallemaus mit genau einer rot-weiß gestreiften Zuckerstange. Letzte Szene ohne Sprache. Zweites Exemplar, geänderter Name und Wechsel ohne Übergabe sperren die Freigabe.
- [ ] Nacht am festen Ort mit Tageslicht im Baukasten vergleichen. Widerspruch auflösen und erneut planen.
- [ ] In Schritt 6 zwischen Claude, Gemini und ChatGPT wechseln, eingefügte Texte prüfen. In Easy und Profi sowie Deutsch und Englisch wiederholen.

## 1.43.0 – Bildmodelle nach Hardware

- [ ] Werkstatt auf Deutsch und Englisch prüfen. Nur die von Maestro für jede Aufgabe angebotenen Modelle dürfen einen Stern erhalten.
- [ ] Bei 6, 10, 14 und 22 GB VRAM die Stufe und die Reihenfolge der installierten sowie ladbaren Modelle prüfen.
- [ ] RTX 40 und RTX 50 sowie 16 und 32 GB RAM vergleichen. Unbekannte, experimentelle und zugangsbeschränkte Modelle in der Liste belassen.
- [ ] Ohne geeignete Grafikkarte oder ohne passende Kandidaten keinen Stern anzeigen. Ohne Bestätigung kein Download.

## 1.43.1 – Arbeitsanzeige

- [ ] Easy und Profi, DE und EN. Bild analysieren und Prompts schreiben lassen. Phase und Laufzeit gut lesbar, Hintergrund gesperrt, auch mit Escape, Tab und Strg+S.
- [ ] Änderungen prüfen. Bis zum letzten Status gesperrt, nach Erfolg und Fehler wieder bedienbar. Nach F5 laufende Hintergrundaufgabe erkennen.
- [ ] Beim Tippen, Einfügen einer externen Antwort, Freigeben und Beobachten des Renders keine Sperre.

## 1.44.0 – Dialoge und Übergaben

- [ ] Bernd/Dino, drei Zeilen. Der einzelne rote Becher steht zuerst auf der Theke. Bernd hebt ihn, behält ihn in Shot 2 und übergibt ihn in Shot 3. Dino hält den Becher mit beiden Armen, Bernds Hände sind leer.
- [ ] Tom/Mallemaus, zwei Zeilen. Die rot-weiß gestreifte Zuckerstange bleibt bis nach „Danke!“ bei Tom. Die Übergabe folgt im selben Shot.
- [ ] Beide Fälle mit einer einzigen KI-Beschreibung testen. Zeitmarken, Sprecher, Endzustände und das Ende der Geräuschkulisse prüfen. Die beiden Vergleichstexte unter tests/ unverändert prüfen.
- [ ] Realistisch mit 3D-Referenz und umgekehrt. Warnung in Easy und Profi vor Testclip und Freigabe. Unbekannte Bildstile kennzeichnen. Keine automatische Änderung des Looks.
- [ ] Nach separater Freigabe die Ergebnisse in Maestro mit Ton prüfen. Bild und Sprache werden durch die automatischen Tests nicht bewertet.

## 1.45.0 – Gelernte Zeiten

- [ ] Bildanalyse zweimal mit derselben Konfiguration starten. Bildnummer, Lernphase und danach geschätzte Restzeit kontrollieren. Bei Kaltstart und bereits geladenem Modell getrennte Messreihen erwarten.
- [ ] Anderes Modell oder andere Auflösung wählen. Die Statistik trennt die Profile. Fehler und Abbrüche liefern keine neue Messung.
- [ ] Testclip, Video und Bildauftrag prüfen. Tatsächlicher Fortschritt von Maestro und Zeitschätzung bleiben unterscheidbar.
- [ ] Einstellungen → Gelernte Zeiten. Statistik ansehen, Löschung abbrechen, Fortbestand prüfen. Bestätigtes Zurücksetzen löscht nur die neuen Werte.
- [ ] Nach Update die lokale Datei daten/lernzeiten.json und die Erfahrungswerte kontrollieren.

## 1.46.0 – Dialog und Requisiten

- [ ] tests/tom_drehbuch.txt mit zwei Figuren und dem Ort Bar planen. Mit tests/tom_mallemaus.txt vergleichen. Stumme Handlung nach Zeile zwei, ein Besitzer und ein Name pro Requisite.
- [ ] In der Promptprüfung einen eigenen Satz ergänzen und die Requisite umbenennen. Dialog und eigener Satz bleiben unverändert. Erneut prüfen und freigeben.
- [ ] Figurenbogen und Regen in Innenräumen ausprobieren. Hinweise auf Deutsch und Englisch lesen.
- [ ] Nach persönlichem OK einen Testclip rendern und Blickrichtung, Übergabe, Sprache und Schluss überprüfen.

## 1.46.1 – Externe KI-Aufträge

- [ ] Kurzfilm im Hochformat und Musikvideo im Querformat bei allen drei Anbietern vergleichen. Bildaufbau, Ton und Endzustand kontrollieren.
- [ ] Pronomen in der Darstellerbibliothek speichern, erneut laden und in Regie, Konzept sowie Nachdreh kontrollieren.
- [ ] Mikrofonwahl bei Instrumentalmusik, Gesang und Handmikro prüfen. Nebenfigurenauftrag je Projektart kopieren.

## 1.46.2 – Projektart in Bildaufträgen

- [ ] Kurzfilm und Musikvideo abwechselnd öffnen. Vor der ersten Planung die Projektart im Auftrag für Figur und Ort prüfen, nach der Planung im Ortsplan.
- [ ] Auftrag 05 mit Bar, Weihnachtsmarkt und Strand vergleichen. In der Übergabedatei vier Tabellenzeilen kontrollieren.

## 1.46.3 – Dialogplanung

- [ ] Bei Tom und Mallemaus vor dem Kopieren den Hinweis auf lokales Ollama prüfen. Zwischen allen drei Anbietern wechseln. Bei einem reinen Musikvideo darf kein Hinweis erscheinen.
- [ ] Im 10-Sekunden-Test mit tests/tom_drehbuch.txt Shot 2 bei 00:04.375, beide Namen beim Lachen und die leeren Hände im jeweiligen Endzustand prüfen.
- [ ] Mit einem echten Testclip nach Freigabe prüfen, ob der erste Satz genug Zeit hat und das Ende vollständig sichtbar bleibt.

## 2.1.0 – Vergleich mit Bernd und Dino

- [x] Neutrale Video-Prompts von Bernd/Dino und Tom/Mallemaus gegen die UTF-8-Bytes aus 2.0.0 geprüft.
- [x] Zwei echte Render mit unveränderter Besetzung, gleichem Ort, Look, Stimmen und Format vergleichen. Anleitung in DIALOGPLANUNG.md.
- [x] Hörbarkeit der letzten Zeile, Sprecherwechsel, Mimik und Übergabe geprüft. Beide Seeds dokumentiert.
- [ ] Flüsternde Pointe und saubere Sprechpause nach Dinos Antwort im nächsten Render bestätigen.

## 2.0.0 – Render-Tests A und B4 bestanden

- [ ] Testfassung separat starten und den Ablauf in DIALOGPLANUNG.md durchführen.
- [x] A · Weihnachtsmarkt in 3D mit Bernds Stimmprobe. Zeitmarken 0 / 3,3 / 6,3 s, Theke im Stand, sichtbares Anheben, Übergabe und Sprecher einzeln prüfen.
- [x] B1 ausgewertet. Bernd steht draußen, Zusatzlaute vor dem letzten Satz.
- [x] B2 ausgewertet. Saubere Dialoge und Übergabe, sieben Bilder Porträt und Überblendung, offene Hütte.
- [x] B3 ausgewertet. Anfang und Übergabe gelungen, Position und Ton fehlerhaft.
- [x] B4 mit Testfassung 7 geprüft (Seed 35748736). Bernd bleibt im Stand, drei verständliche Sätze, sichtbare Übergabe. Abweichungen bei Hütte, Ausschnitt und Zeitpunkt der Übergabe siehe DIALOGPLANUNG.md.
- [ ] Lokal in der Werkstatt mit und ohne Ollama prüfen. Eingabesperre bei Prüfung und Erzeugung, freie Eingabe beim Warten auf OK. Fehler direkt im jeweiligen Block.
- [ ] Für beide Durchläufe den tatsächlich übermittelten Prompt, das MP4 und die Beobachtungen sichern.
- [ ] Erst nach bestandener Abnahme über die Veröffentlichung entscheiden.
