# Test 2.4.0-A · Startbild vor dem Rendern

- `startbild.py`: baut aus dem Prompt von Clip 1 den Auftrag für `image.edit` (Ortsbild zuerst, dann die Figuren, `image_prompt_type` „KI“, ohne Ortsbild „I“). Nur Zustände, keine Bewegungen. Figuren, die später auftreten, fehlen im Bild.
- Ablauf über `werkstatt._vorbereiten`, Freigabe und Start wie beim Bild bearbeiten. Der geprüfte Plan des Films bleibt unberührt.
- Offen: Erkennt man die Figuren im echten Bild? Erst danach entscheiden, ob Clip 1 damit rendern soll. Achtung: Mit einem Startbild gibt H3 keine Referenzbilder dazu. Figuren, die später auftreten, hätten dann nur ihre Beschreibung.

## Test B

- `zufall.py`, `/api/zufall`, `static/zufall.js`: 24 Begebenheiten (Deutsch und Englisch), ohne KI. Beginnt immer ein neues Projekt mit eigenem Namen. Gewählte Figuren und Orte bleiben, sonst Darsteller-Bibliothek.
- Profi-Seiten 2 bis 4: Speichern-Knopf und Strg+S. Gehört die Seite zu einem anderen Projekt als das Formular, wird nichts gespeichert.
- `kurzregie.teilsaetze`: „Ort, A und B …“ trennt den Ort ab. „bleibt plötzlich stehen“ ist eine Bewegung, „bleibt allein in der Gasse stehen“ nicht.

## Test C

- Startbild mit Rick und Nashville-Bar: Wohnzimmer und fremder Mann. Ursache: `native_creative.py` setzt bei Bildern `image_prompt_type`, `wgp.py` liest `image_refs` aber nur, wenn `video_prompt_type` ein „I“ enthält. `planer.bildvorlagen` setzt es jetzt für Startbild, Werkstatt und Gegenstand im Ortsbild. Betrifft auch 2.3.0 und älter. Mit echtem Maestro noch nicht geprüft.
- Easy Schritt 1: ohne Namen wird einer vorgeschlagen.

## Test D

- Rick-Projekt: „Szenen und Konzept werden geplant“ über 5 Minuten, dann „Ausgabe am Tokenlimit abgeschnitten“. FLUX hielt den Grafikspeicher (7,7 von 8 GB), nach „Unload“ in Maestro lief es. Entladen geht über Agent Access nur mit Admin-Rechten, also bewusst nicht automatisch.
- `dialogplan.schema(p)` begrenzt die Listen, `dialogplan.entwurf_fragen` versucht es zweimal und macht sonst ohne KI-Antwort weiter.

- Bestätigt mit Test D: Konzept lief mit echtem Ollama durch. Startbild zeigt Rick und die Nashville-Bar. Offen: Die zwei Gäste vom Ortsbild blieben im Bild (Satz dagegen seitdem im Auftrag, noch nicht geprüft), Rick wirkt etwas älter und ernster als auf dem Foto.

## Stand 23.12.2026, 22:45 · hier geht es weiter

- 2.3.1 ist veröffentlicht. 2.4 auf `feature/2.4.0`, zuletzt ausgeliefert Test D.
- Rick-Clip (Seed 73391162, 10 s): Rick, Bar und Apfel stimmen, keine Gäste vom Ortsbild. Zwei Bisse statt einem, der Apfel bleibt ganz, Kamera rückt trotz „stays steady“ näher. Mund bewegt sich und Ton ist bei 0–1 s, 4–5,5 s und ab 9 s da, im Drehbuch steht nur ein Satz. Vermutung: zu wenig Handlung für 10 Sekunden.
- Als Nächstes: Häkchen „Gäste vom Ortsbild behalten“ (zugesagt), Clip 1 auf Wunsch mit dem Startbild beginnen, Länge bei wenig Handlung kürzer vorschlagen, auch beim Zufalls-Drehbuch.

## Test E

- Nashville-Bar über „Aus Ortsbild“: 14 Ortselemente (erlaubt 10) und danach endlos „cups“. `kulisse.schema` begrenzt, `kulisse.eindeutig` kürzt. Listen auch in Konzept und Ortsplan-Vorschlag begrenzt. Mit echtem Bildmodell noch nicht geprüft.

## Test F

- `helfer.py`, `static/helfer.js`, `/api/helfer_auftrag`, `/api/helfer_antwort`: vier Kopieraufträge (song, drehbuch, ort, gegenlesen). Kein Schlüssel, keine eigene Verbindung. Im Easy-Modus nur mit „Externe KI-Chats anbieten“ sichtbar.
- Schutz: Drehbuch nur mit wortgleichem Dialog. Gegenlesen ersetzt nur eindeutige Stellen, nie Dialog, Shot-Marken oder Angaben, die in allen Clips gleich sind. Plan-Daten kommen aus dem geladenen Plan, nicht aus dem Formular.
- Startbild: Häkchen „Gäste vom Ortsbild behalten“ (nur Vorschau).
- „grün“ statt „gruen“ in der Freigabe, Knöpfe in Easy-Schritt 1 in einer Reihe.
- Offen: Antworten echter Chats auf alle vier Aufträge, Gäste-Häkchen mit echtem Maestro.

## Test G

- Film „Weihnachten im Loft“ (24.12.2026, 2.3.1, 3 Clips nahtlos ohne Pause, 960x544, 21 Minuten, Seeds 739573895 / 513026234 / 946614473): Figuren, Box, Übergabe und Übergänge stimmen. Abweichungen: Kamera rückt trotz „locked-off“ näher, dadurch ist der Baum links außerhalb und taucht am Ende rechts neu auf. Ab ca. 15 s helle Lampen im Fenster.
- `regieliste.wechsel`: Auftritt vor „holds“ bleibt. `steckbrief.moebel_alle`: eigener Tisch im Ortsplan. `/api/plan` bekommt `requisit_namen` aus dem Formular. `kontinuitaet`: Besitzer am Clipanfang zählt als Endzustand des ersten Takts, kein Hinweis „Geschenk ohne Beleg“ bei bekannter Requisite.
- Offen: Festes Ortselement, das im Bild nicht mehr zu sehen ist, am Clipende nicht mehr ansehen lassen.
- Ton von „Weihnachten im Loft“, Clip 2: H3 spricht Maries Satz sofort (0,4 s statt nach Aufstehen und Übergabe) und füllt die Pause bis zu Bernds Einsatz (7,9 s) mit einem erfundenen Satz. Bernds letzter Teilsatz kommt am Ende doppelt. Sprechzeit im Drehbuch ca. 4,5 s von 10 s. Folgerung: Bei Clips mit viel Handlung vor der Rede kürzer planen oder mehr Dialog, und nach dem Render die Sprechzeit im Ton mit dem Drehbuch vergleichen (Idee für eine automatische Warnung).

## Später (vom Nutzer am 24.12.2026 zugesagt bzw. zurückgestellt)

- Beim Neudrehen eines einzelnen Clips auch den Sprechtext ändern können. Bisher lehnt `nahtlos.pruefe_prompt` geänderte `<d>`-Zeilen ab. Drehbuch und Dialogplan des Clips müssen dann mitgeändert werden. Textbeispiel „Weihnachten im Loft“, Clip 2: Marie „Bernd! Wir wollten uns doch dieses Jahr nichts schenken!“, Bernd „Ich weiß, Marie. Aber dem hier konnte ich nicht widerstehen.“, Marie „Na gut, dann schaue ich mal hinein.“
- Nachdreh Clip 2 „Weihnachten im Loft“ (Seed 529840206, 18:11): stumme Handlung nach jeder Rede hilft, keine erfundenen Sätze mehr. Neu dafür: Marie nimmt die Box zu früh, Bernd hält ca. 1 s eine zweite in der Hand. Mögliche Ursache: „speaks while … takes it“ kam erst nach einer eigenen stummen Handlung, H3 hat die Übergabe vorgezogen und dann wiederholt.
- Fassung 2 von Gemini geprüft (24.12.2026): Dialog wortgleich mit dem Drehbuch, nichts erfunden. Ideen daraus: (1) leisen durchgehenden Raumton beim Schnitt unterlegen, (2) bei Kurzfilmen bewusst einen Schnitt vorschlagen („Clip neu mit Referenzbildern beginnen“), wenn die Kamera sonst über mehrere nahtlose Clips immer näher rückt, (3) Requisiten mit festem Aussehen beschreiben (z. B. „hinged lid with a fixed gold bow on top“) und „light glows“ nur, wenn ein Lichteffekt gewollt ist.

## Test H: Hände-Prüfung (24.12.2026)

Anlass: Musikvideo „Dam Dam Dudi“. Neun Clips verlangten Geigenspiel und zugleich ein Glas oder Mikrofon in der Hand, H3 malte eine dritte Hand.

- `haende.py`: erkennt je Shot und Figur drei nötige Hände, ein Ding an zwei Orten und ein gespieltes Instrument, das abgelegt ist. Repariert ohne KI.
- Eingebaut in Planung, Promptprüfung (rot, sperrt die Freigabe) und „Clip neu drehen“ (einzeln und als Reihe).
- Regel „TWO HANDS ONLY“ für Ollama, Regie-Konzept und externe Chats.
- Deutsche Einzelwörter wie „bernsteinfarbene“ werden erkannt, Farben ohne KI übersetzt.
- Geprüft mit den 24 echten Prompts des Videos: 20 Clips betroffen, nach der Reparatur keiner mehr. Mit echtem Maestro noch nicht gerendert.
- Bekannte Grenze: Hält jemand am Ende von Shot 1 ein Glas und spielt in Shot 2, ohne dass das Glas dort erwähnt wird, meldet die Prüfung nichts.

## Test I: Videoart „Bühnenauftritt“ (24.12.2026)

- `buehne.py`: fester Ablauf je Clip aus Abschnitt, Energie und gesungenen Zeilen. Kamera, Licht, Gäste und Instrumentenwechsel kommen aus Bausteinen, ohne KI.
- Auswahl in Schritt 1 (`videoart`, `buehne_instrument`, `buehne_gaeste`, `buehne_details`). Briefing ist dort optional.
- Geige und Saxofon nur in Instrumentalteilen, Gitarre, Banjo und Akkordeon durchgehend. Mit Instrument singt die Figur am Mikrofonständer.
- Ändert der Nutzer eine Idee im Konzept, schreibt Ollama nur diesen Clip neu, mit den Bühnenregeln.
- Externe Chats, Briefing-Vorschlag und KI-Regie kennen die Videoart.
- Nebenbei behoben: „Cut:“ wird auch hinter den festen Sätzen erkannt, Gruppennamen werden nicht mehr verdoppelt.
- Offen: echter Render, Bühnenbild von vorn für „Dam Dam Dudi“, Mischung aus Geschichte und Bühne.

## Test J: Bild bearbeiten ohne graue Balken (25.12.2026)

- Ursache: `bildgroesse` las nur die ersten 64 KB. JPEGs von KI-Diensten haben davor oft mehr Herkunftsdaten. Ohne Größe rechnete Maestro 1024×1024 und füllte grau auf.
- Behoben: Abschnitte werden übersprungen, egal wie lang sie sind. Geprüft mit dem echten Bühnenbild (2688×1512 ergibt 1024×576).
- `zielaufloesung` wählt die Größe mit dem kleinsten Rand. Beim Einsetzen ins Ortsbild (`bildgen.py`) wird das Format jetzt mitgeschickt.
- Ist die Größe wirklich nicht lesbar, steht ein Hinweis in der Tabelle vor der Freigabe.
- Offen: echter Lauf in Maestro.

## Test K: Refrain wird gesungen (25.12.2026)

- Gefunden in der Bildschirmaufnahme von „Dam Dam Dudi Kopie“: Der Refrain hieß „Instrumental 3“, Rick sollte dort Geige spielen.
- `suno.zerlegen`: Eine lange Beschreibung in Klammern direkt unter einem leeren Abschnitt ist ein Hinweis, kein neuer Abschnitt.
- `buehne._gesungen`: Erkennt Whisper im Clip nichts, zählen geschätzte Zeilen bis 6 Sekunden Länge.
- Refrains ab Energie 0,5 bekommen die höchste Stufe (buntes Licht, tanzende Gäste).
- Der Zwischenspeicher der Songabschnitte wird einmal neu angelegt. Bitte „Abschnitte erkennen“ erneut drücken.

## Test L: Altes Fenster erkennen (25.12.2026)

- Unter Windows konnten zwei Versionen gleichzeitig auf Port 8766 starten. Der Browser zeigte dann weiter die alte.
- `app.Server` teilt den Port nicht mehr und meldet, wenn schon ein Assistent läuft. Unter Windows selbst noch nicht getestet.
- Der Testname steht oben neben der Versionsnummer.

## Test M: Liedtext mit unsichtbaren Zeichen (25.12.2026)

- Suno setzt beim Kopieren U+200B vor die Überschriften. `suno.zerlegen` entfernt solche Zeichen jetzt. Vorher fehlten bei „Dam Dam Dudi“ fast alle Abschnitte.
- Geschätzte Refrainzeilen zählen bis 12 Sekunden Länge als Gesang. Refrains bekommen ab Energie 0,4 die höchste Stufe.
- Clips vor der ersten Zeile heißen „Intro“.
- Songliste beginnt mit „bitte Song wählen“. Vorher sprang sie nach F5 still auf den ersten Song, während der Liedtext stehen blieb.
- Geprüft mit dem echten Liedtext und den Zeiten aus dem alten Projekt: 24 Clips, Gesang in Strophe, Refrain und Bridge, Geige in Intro, Solo und Schluss.

Nach Test M: Der Zwischenspeicher der Songabschnitte hing nur am Rohtext und lieferte deshalb weiter das alte Ergebnis. Der Schlüssel enthält jetzt den gelesenen Aufbau und das Whisper-Modell. Noch nicht in einem Paket. „Neues Konzept vorschlagen“ benutzt den alten Plan weiter, nach geänderten Eingaben ist „Plan erstellen lassen“ nötig.

## Test N: Letzter Refrain (25.12.2026)

- `suno._luecken_fuellen`: Bei langen Lücken wird der letzte unerkannte Abschnitt im normalen Tempo vor die nächste erkannte Zeile gelegt.
- Mikrofonsatz ohne „in front of them“, jetzt „a single fixed microphone on a stand directly in front“.
- Geprüft mit den echten Zeiten aus „Dam Dam Dudi Kopie“: Clips 22 und 23 singen, alle 24 Prompts ohne Warnung.

## Test O: Erste echte Bühnenclips und Profi-Leiste (25.12.2026)

- Echte Testclips 9 (Refrain) und 20 (Geige) aus „Dam Dam Dudi Kopie“, 608x352: zwei Hände, eine Geige, ein Mikrofonständer, Bühne wie im Ortsbild. Clip 9 vom Nutzer abgenommen.
- Clip 20 begann 0,7 s halbnah und riss dann in die Totale. Ursache: „the previous clip ended on a …“ und „Cut:“ im Prompt. Beides entfällt beim Bühnenauftritt.
- In der Totalen erfand H3 links ein Leuchtschild. Totalen fahren jetzt nur noch heran oder stehen.
- Profi: `leisteSetzen` steuert die untere Leiste. „Neues Konzept vorschlagen“ entfällt beim Bühnenauftritt, weil dasselbe herauskäme.
- Der fehlende Sprung zum Testclip ließ sich im Testaufbau nicht nachstellen. Fokus und Sprung stören sich jetzt nicht mehr, die Karte leuchtet kurz auf.

## Test P: Singen und Spielen nach Gehör (25.12.2026)

- Ganzes Video „Dam Dam Dudi Kopie“ (24 Clips, 960x544) ausgewertet: Hände, Mikrofon und Bühne sauber. Rick geigte aber mehrfach während des Gesangs, in Clip 21 standen zwei Geigen im Bild.
- Ursache: Der Plan kannte nur den Liedtext. Einwürfe im Intro und Wiederholungen des Chors stehen dort nicht.
- `gesang_trennen.py` läuft als eigener Prozess mit Maestros Python und nutzt `audio-separator` und das RoFormer-Modell aus `ckpts/roformer`. Ergebnis liegt in `daten/gesang`. Klappt die Grafikkarte nicht, folgt der Prozessor, danach der Liedtext.
- `buehne.plan` rechnet mit `stimme_zeiten`: Pausen ab 5 s werden gespielt, Wechsel mitten im Clip als eigene Einstellung (2,5 s vom Ständer nehmen oder zurückstellen).
- `gesang.abgleich` (Knopf unter „Mehrere Clips neu drehen“) vergleicht gerenderte Prompts mit dem Song und legt Nachdreh-Vorlagen mit `fertig` an. Dort setzt der Nachdreh keinen alten Endzustand mehr ein.
- Trennung hier auf dem Prozessor mit dem echten Song geprüft. Offen: Lauf auf der RTX 4060 und echter Nachdreh.

## Test Q: ffmpeg für die Gesangstrennung (25.12.2026)

- Test P brach auf dem Windows-PC mit „WinError 2“ ab: `audio-separator` fragt beim Start `ffmpeg -version` ab, ffmpeg liegt dort nur im Pinokio-Ordner.
- `gesang._lauf` hängt den gefundenen ffmpeg-Ordner an PATH an. Ohne ffmpeg entfällt nur die Versionsabfrage. Die genaue Fehlerstelle steht jetzt in `logs/fehler.log`.
- Nachgestellt ohne ffmpeg im Pfad, mit MP3 und dem echten Modell. Auf der RTX 4060 noch nicht gelaufen.

## Test R: Schutz bei vollem Grafikspeicher (25.12.2026)

- Nachdreh von Clip 3 und 10 brach nach rund 80 s mit „insufficient VRAM“ ab. Maestros Protokoll: 0,2 bis 0,4 GB Grafikspeicher und unter 0,4 GB Arbeitsspeicher frei, PyTorch belegte nur 2 bis 4 GB. Nebenbei lief ein Spiel.
- `schutz.speicher_frei` prüft vor jedem Nachdreh, solange Maestros Modell nicht geladen ist. Nötig sind 5 GB frei, bei kleinen Karten 60 %.
- Scheitert ein Nachdreh, kommt die Vorlage zurück (`_vorlage_zurueck`). Bei Speicherfehlern hält die Reihe an.
- Maestro zählt gescheiterte Nachdrehs zum Budget (12 pro Projekt, 3 pro Clip), deshalb zählt der Assistent sie weiter mit.
- Grenze: Ist Maestros Modell schon geladen, lässt sich ein nebenbei gestartetes Spiel nicht erkennen.

## Test S: Sperrbildschirm beim Neudrehen mehrerer Clips (25.12.2026)

- `reiheSperre` nutzt das vorhandene Renderfenster, Art `reihe`. Es bleibt zwischen zwei Clips und beim Schneiden offen, erscheint nach einem Neuladen wieder und lässt sich ausblenden.
- `nachbearbeitung.reihe_stand` liefert offene Clips und Restzeit.
- Kein Abbrechen-Knopf: Den gibt es auch beim einzelnen Nachdreh nicht.
- Echter Nachdreh von Clip 3 nach dem Schließen des Spiels: 8 Min 22 s, Rick singt durchgehend, Geige bleibt im Ständer.
- Zeile in der Clipliste verwies bei einer Reihe auf einen Vergleich, der nicht sichtbar war. Jetzt stehen die Links zu beiden Fassungen in der Zeile (`reihe_stand` liefert `dateien`).

## Test T: Geige setzt pünktlich ein (26.12.2026)

- Nachdreh der 9 Clips von „Dam Dam Dudi Kopie“ ausgewertet. Singen und Spielen passen, aber drei Fehler blieben.
- Clip 4, 10, 23: Die Figur nahm die Geige erst nach dem Gesang vom Ständer. Sie spielte 2,5 bis 3,5 s nach dem Einsatz. `_szenenfolge` kennt kein `nimmt` mehr, das Spielen beginnt mit einem harten Schnitt auf eine nahe Einstellung (`SPIEL_NAH`).
- Clip 17: 1,4 s heller Studiohintergrund in Shot 2. Vermutlich vom Figurenbild übernommen, weil Shot 2 keinen Ort nannte. Jeder Shot ab dem zweiten nennt jetzt die Bühne. Bewusst ohne Ortsnamen, sonst entfällt die Übergabe zum nächsten Clip (`orte_im_clip`).
- Clip 21: noch der alte Prompt von vor Test P mit zweiter Geige. Der leere Ständer steht jetzt in jeder Spielszene außer in Nahaufnahmen.
- `buehne_neu` hält für jeden Clip den aktuellen Prompt bereit, `nachdreh.vorlage` greift darauf zurück.
- Budget: `budget_freigeben` nur nach Klick. Maestro bekommt beim nächsten Nachdreh ein neues Budget, gezählt wird ab `budget_ab`.
- Offen: Rendern mit den neuen Prompts.

### Nachdreh mit Test T ausgewertet (26.12.2026, 11:26)

| Clip | Ergebnis |
|---|---|
| 17 | gut, kein heller Hintergrund mehr |
| 21 | gut, nur noch eine Geige, Ständer leer |
| 4 | Gesang endet bei 35,25 s, H3 schneidet erst bei 37,8 s auf die Geige |
| 10 | Gesang endet bei 93,5 s, H3 schneidet erst bei 96,7 s. Zusätzlich zwei Geigen auf Ständern |
| 23 | Rick geigt den ganzen Clip, die 2,6 s Gesang am Anfang fehlen |

- H3 hält Zeitmarken für harte Schnitte nicht genau ein (auch Clip 17: 1,7 s zu spät). Mit Prompts allein ist der Einsatz nicht verlässlich zu treffen.
- Windows-CI war seit Test H unter Python 3.10 rot (Backslash im f-String, `haende.py`). Unter 3.12 lief alles. Behoben und mit 3.10 geprüft.

## Test U: Vergleichsvideo „Skal to the Gods“ (26.12.2026)

- 21 Clips mit Konzept von Claude, 960x544, 2 Std. 26 Min. Ort und Figur durchgehend stabil, deutlich ruhiger als das Video vom 21.11.
- Fehler: Das Trinkhorn wird in Clip 7 bis 11, 19 und 20 zum Kelch. Im Prompt stand nur „the drinking horn“, der „empty holder“ auf dem Fass wurde zu einem zweiten Kelch. Im alten Video stand „curved ox drinking horn with a silver rim“, dort blieb es ein Horn. Neu: `gegenstand_look.py` und eine Regel im Auftrag für KI-Chats.
- Clip 3: Rückwärtsfahrt in die Totale vergrößert die Bühne. Zurückfahren ist auch außerhalb des Bühnenauftritts riskant.
- Whisper `medium` erkannte 7 von 23 Zeilen, `large-v3-turbo` 20. Standard geändert.
- Konzept von qwen3:8b: fünf Orte bei einem Ortsbild, sechs wortgleiche Ideen. Neu: `konzept.schwaechen` mit einem zweiten Versuch und Warnung.
- Falle: Ohne `fertig` setzt ein Nachdreh den Endzustand des alten vorigen Prompts wieder davor (`uebergabe_einfuegen`).
- Offen: Ergebnis des Nachdrehs von Clip 3, 7 bis 11, 19 und 20. Der zweite Konzeptversuch ist nicht mit echtem Ollama geprüft.

## Test V: Show-Lichter (26.12.2026)

- „Skal to the Gods“, beide Fassungen: Neonröhren und farbige Lichtstrahlen in einer Wikingerszene. Quelle war die planende KI (Look „cyan and magenta neon accents“, Ort-Steckbrief und Ortsbild des Strands mit Lichtstrahlen), abgeleitet aus „electronic dance“ und „Rave-Elemente“. H3 hat sie nicht erfunden.
- Negativ-Prompt: H3 Fused rechnet mit `guidance_scale` 1.0, ein Negativ-Prompt hätte dort keine Wirkung. Verneinung im Prompt („the neon tubes are unlit“) brachte die Röhren sogar ins Bild.
- Neu: `licht.py`. Regel für Konzept, Prompts, KI-Brücke und Briefing, danach `streichen` vor dem Render und Warnung `showlicht`. Automatisch erlaubt, wenn Briefing, Drehbuch oder Ort solche Lichter nennen, und beim Bühnenauftritt.
- `personen_ersetzen` änderte gesungene Zeilen („roaring crowd“ → „roaring Viking Crew“). Zitate sind jetzt geschützt.
- Offen: Wirkung mit echtem Ollama und im Render nicht geprüft.

## Test W: 5,2-Sekunden-Clips bei Kurzfilmen (27.12.2026)

- Quelle: Bericht eines Testers (Fassungen O und S, Pika Flex, 9:16). Zwei Folgen ließen sich nicht planen: „Mehr Clips als Dialogtakte“ oder überfüllte Clips.
- Ursache in Maestro 4.6.1: Pika Flex ist von den gemessenen Empfehlungen ausgenommen (`h3_duration_recommendations_enabled`). Es gilt die strengere Tabelle nach Pixeln und VRAM (`_H3_PRUNED_WINDOW_MEMORY_POLICY`). Mit Maestros Funktionen nachgerechnet: 832x480 ab 12 GB bis 14,4 s, 704x1280 bei 8 und 12 GB nur 5,2 s, 768x1344 bei 12 und 16 GB nur 5,2 s.
- Gegenprobe mit den Zahlen aus dem Bericht: 25 s → 12,96 + 12,25 s, 60 s → 12 Clips, 92 s → 18 Clips.
- Studio-Dauer und Benchmark haben keinen Einfluss. Zuständig ist im Director die Begrenzung je Modell; über Agent Access heißt sie `director_max_shot_frames` und wird nicht aus der Oberfläche übernommen.
- Neu: `cliplaenge.py`. Passt der erste Plan, ändert sich nichts. Sonst berechnet es Clip- und Filmlänge aus dem Dialog, zuerst innerhalb von Maestros Grenze, danach bis zur Empfehlung für die Karte (Pika Flex höchstens 10,1 s) mit Warnung.
- Offen: echter Render mit dem Parameter, und die Auflösung und Grafikkarte des Testers.

## Test X bis Z (27.12.2026)

- X/Y: `python-finden.bat`, `python-laden.bat` (Tester: leerer Windows-Platzhalter). CI prüft Platzhalter, Pfaddatei und eigenes Python unter Windows.
- Z: Whisper hörte im Intro von „Skal“ ein „the“ bei 1,3 s. Zeile 1 galt damit von 1,3 bis 45,7 s, Clips 1 bis 4 bekamen Lippensync. `suno._zusammenhang` zählt nur die größte Wortgruppe ohne Pause über 6 s.
- Z: Tester ohne Bild einer Figur bekam „Director maximum shot frames must be an integer of at least 1.“ (Maestro nimmt dann das Frames-Modell). Knopf bleibt grau, Hinweis „Noch nötig“, verständliche Meldung vom Server.
- Offen: `nebenfigur_uebersetzen` dichtet Requisiten dazu („all hold axes or spears“), obwohl der Text keine nennt.
- Z2: Rückmeldung des Pika-Flex-Testers (RTX 4070, 12 GB): 720p mit 12 bis 14 s läuft bei ihm. Deckel von 10,1 s für Pika Flex entfernt. Hauptproblem war `drehbuch.verteilen`: eine für den Clip zu lange Zeile übersprang alle Clips, der ganze Dialog landete im letzten. Behoben und mit Test abgesichert.
- Auto-tune in Maestro 4.6.1 lernt laut Quelltext Speicheraufteilung (Transformer-Budget, Head-Splitting). Ein Einfluss auf die Director-Clip-Länge über Agent Access wurde nicht gefunden.
- Z3: Ein Tester meldete, dass die Videoauflösung beim Laden nicht zurückkommt. Nachgestellt im Browser: „Automatisch“ (leerer Wert) wurde beim Öffnen durch die Empfehlung ersetzt. Das Modell ging nach einem Neustart verloren, weil die Modellliste erst nach dem Verbinden gefüllt ist. Speichern, Neustart und Öffnen mit drei Kombinationen geprüft. „Laden“ in der Planliste füllt das Projektformular weiterhin nicht. Antwort des Testers: 1080p, Knopf „Öffnen“. Ursache gefunden: Das Feld stand richtig auf 1920x1088, die farbige Auflösungsleiste zeigte nach dem Öffnen aber weiter die Empfehlung (`aufAmpelZeigen` lief zu früh). In Z3 behoben, mit Test Z und Z3 im Browser verglichen.

## Test Z4: Dialog, Clip-Länge, Zeitlupe (27.12.2026)

- Anlass: Codex-Prüfung von Z3. Bestätigt durch Ausführen: 2 und 18 Wörter statt 11 und 9, Film mit 303,75 s, Sprecherwechsel (0,3 s) fehlte in `cliplaenge.passt`.
- `drehbuch.zuordnen` liefert Dialoge und Szenen je Clip. Erst gleichmäßig wie bisher, nur bei zu vollem Clip nach Sprechzeit. `projekt["szenen_plan"]` sorgt dafür, dass Konzept und Prompts dieselben Szenen im Clip sehen. `handlung.verteilen` bleibt eigenständig.
- `clip_ueber_grenze`: eigener Haken in der Freigabe. Der Server prüft ihn beim Start des ganzen Films, beim Testclip fragt nur die Oberfläche nach.
- `cliplaenge.nachpruefen` vergleicht mit den Clips, die Maestro wirklich liefert.
- Ein aus dem Plan übernommenes Projekt zeigt wieder die gewünschte Länge in ganzen Sekunden. 94,79 s sperrte den Plan-Knopf.
- Zeitlupe: In „Skal to the Gods Nordlicht“ wurde Clip 5 verlangsamt, obwohl Sven dort singt. Nach einem ungeplanten Schnitt bleibt der Anfang jetzt stehen, wenn danach gesungen oder gesprochen wird.
- Offen: echter Render mit `director_max_shot_frames`. Ein ungeplanter Anfang von 1,2 s (Clip 1) wurde von der Prüfung nicht erkannt.

## Test Z5: Lichtregel (27.12.2026)

- Anlass: Codex-Prüfung. „A laser cuts the door open“ und „A neon sign points to the exit“ wurden gestrichen, „Nachtclub ohne Laser“ erlaubte Laser.
- `licht.verboten` liefert Lichtarten statt ja oder nein. `streichen` entfernt nur Sätze, in denen Licht das Subjekt ist und nur leuchtet. Schilder und alles, was etwas bewirkt, bleiben mit gelbem Hinweis (`showlicht`). 🔧 streicht einzeln, „alle korrigieren“ lässt solche Stellen in Ruhe.
- `licht_weg` je Clip mit Shot-Nummer, `/api/licht_behalten` holt zurück und verhindert ein erneutes Streichen.
- Offen: Lauf mit echtem Ollama und mehreren Genres.

## Test Z6: Projekt öffnen, Bilder, Python (27.12.2026)

- `/api/modelle` holt die Modelle ohne Neustart der Maestro-Sitzung, sobald die Einrichtungsprüfung Maestro als verbunden meldet.
- Projekte ohne `licht` oder `cliplaenge` öffnen mit `an` und `maestro`. Neue Projekte bleiben bei `auto`.
- Codex wollte ein Ortsbild nicht als Figurenbild zählen. Gesperrt wird weiter nur ganz ohne Bild, denn Videos ohne Personen sind erlaubt. Ohne Figurenbild erscheint ein Hinweis.
- `python-laden.bat` startet das neue Python einmal, bevor es den vorhandenen Ordner umbenennt, und nimmt die Umbenennung bei einem Fehler zurück.
- `python-finden.bat`: `call` verschluckt Prozentzeichen in Argumenten, deshalb laufen Pfade über eine Variable. CI prüft vier Ordnernamen mit &, !, Umlaut und %.

## Test Z7: falsche Clip-Anfänge (27.12.2026)

- Anlass: „Skal to the Gods Nordlicht“. Clip 1 (1,2 s leeres Deck) wurde nicht erkannt, weil ein späterer Schnitt stärker war. Das Standbild am Anfang von Clip 14 (14 Bilder) fiel dem Nutzer als Ruckler auf.
- `anfang.ungeplant`: mehr Schnitte als im Prompt und der erste mindestens 0,5 s vor dem geplanten. An 26 echten Clips geprüft: findet 1 (beide Fassungen), 5, 9 (zwei Bilder), 14, 16, 21, sonst keinen.
- `anfang.weg`: bis 0,75 s rückwärts laufende Bewegung, darüber Strecken mit `minterpolate` bis zum nächsten Schnitt (höchstens Faktor 2), sonst Standbild. Bei Gesang oder Rede wie in Z4, kurze Lücken bis 1,1 s ebenfalls rückwärts.
- Scheitert ffmpeg daran, schneidet der Assistent mit Standbildern noch einmal.
- Ganzer Film mit den echten Clips geschnitten: kein Standbild ab drei Bildern, Gesamtlänge bildgenau, rund 90 s Rechenzeit in der Entwicklungsumgebung.
- Grenze: Ein unbestellter Anfang ohne zusätzlichen Schnitt, etwa wenn H3 dafür eine geplante Einstellung weglässt, wird nicht erkannt.

## Test Z8: Gegenstände im Dialogfilm (27.12.2026)

- Anlass: Dialogfilm „Bernd und Dino“ mit echtem Ollama (Donut-Verhör im Café, 2 Clips). Dialoge gleichmäßig verteilt (3 + 3), Clip-Länge passend, Positionen richtig.
- `VORSCHLAG` und `_kopf` kannten „rests“ nicht: Gegenstand „the plate rests“, Endzustand zerstört, eigener Plan abgelehnt. `requisiten.platz_uebernehmen` trägt den Platz ein und lässt bewegte Gegenstände weg.
- „Holztisch“ kam als Requisite von Ollama („the single wooden table rests on the table“). „Zuckerstreusel kleben an seiner Schnauze“ landeten auf dem Tisch. Beides ausgeschlossen, bei Anhaftendem Hinweis auf das Aussehen.
- Fehlalarme `tisch`, `sitzen`, `haltung`, `outfit` („on top of“) behoben.
- Offen: Ollama lieferte zweimal eine unbrauchbare Regie-Handlung. Der abgelehnte Text steht jetzt im Protokoll. Der veraltete Hinweis „mindestens ein Bild“ nach dem Öffnen ist behoben.
- Render (ca. 18 Minuten, 960x544, 2 x 10,1 s): Figuren, Teller, Tisch und Streusel in beiden Clips gleich, nur der genannte Sprecher bewegt den Mund. Clip 1 begann mit vier Bildern des Referenzbildes auf Weiß. Test Z7 fand die Stelle und füllte sie beim Schnitt rückwärts.
- Offen: Die Prüfung der Clip-Anfänge läuft bei normalen Filmen erst beim neuen Schnitt. Das von Maestro verbundene Video zeigt das Aufblitzen.

## Test Z9: Bericht zur Piratenfolge, Test mit Z2 (27.12.2026)

- Bestätigt vom Tester (RTX 4070, 12 GB, Pika Flex, 720p): 11 Zeilen richtig verteilt, Clips mit 14,4 s laufen, Sprache wortgenau (faster-whisper).
- „with one hand“ wurde über `a single|one …` in `requisiten.inventar` zur Requisite. `KOERPER` kennt jetzt englische Körperteile.
- „steht da und blickt auf Palmen“ wurde in `ortsangaben` zu „on“. Blickverben beenden jetzt die Ortsangabe. Richtung frei wählbar, wenn der Anker nicht in `requisiten.ORTE` steht (`z["frei"]`).
- „in keinem Prompt“ hieß: `kurzregie.bewegt` hatte den Gegenstand aussortiert. Gehaltenes bleibt mit Aussehen drin (`beweglich`).
- `blickwechsel` übersah Adverbien („looks seriously towards“), dadurch „look at each other“ trotz Blick zum Gebüsch.
- `nahtlos.modell_fuer`: Rückfall auf `minimax_h3_fused_turbo`. Mit Pika Flex noch nicht gerendert.
- Nicht nachgestellt: B3, B4 und B14 rot, obwohl sie wörtlich im Prompt stehen. Vergleich ignoriert jetzt Artikel und „single“, die Meldung unterscheidet „fehlt“ und „an anderer Stelle“. Projektdatei angefragt. Auch „the bushe“ ist nicht nachgestellt, wird im Ortsplan aber korrigiert.
- Ortsbild „Piratenschiff“ bestimmt die Szene in jedem Clip. Für die Insel braucht der Tester ein Inselbild.

## Test Z10: Regie auf Deutsch (27.12.2026)

- Z8 mit echtem Ollama: Das ursprüngliche Donut-Drehbuch (Holztisch, Streusel an der Schnauze) ging ohne Handkorrektur durch, Maestro nahm den Plan an.
- Es fehlten Bernds Zeigen und die Streusel. Protokoll zeigte die Ursache: qwen3:8b lieferte `vor` auf Deutsch, vermutlich wegen `language: German`.
- Neue Regel mit Beispiel, Feld heißt jetzt `hint_language`. Direkt an qwen3:8b geprüft, 5 Szenen: 4 englisch, 1 deutsch. Dafür `dynamik.englisch_machen`. `ohne_platz` streicht reine Standortangaben.
- Hinweis auf Anhaftendes kommt aus dem Drehbuch, nicht mehr aus der Ollama-Antwort.
- Z10 auf dem PC des Nutzers: Drehbuch unverändert geplant, Zeigen, Blick und Streusel im Prompt, Plan von Maestro angenommen, Dauer 1,5 Minuten.

## Update-Test 2.3.1 auf 2.4.0 (27.12.2026)

- Linux, Chromium, Ordnername mit Leerzeichen, & und Umlaut. Einmal mit Daten im Programmordner, einmal mit festem Datenordner.
- 2.3.1 gestartet, Kurzfilm, Musikvideo, geplantes Projekt und Darsteller angelegt, über „Update einspielen“ aktualisiert, Neustart von selbst.
- Projekte, Einstellungen und Darsteller bytegleich. Sicherung vollständig. Alle Felder nach dem Öffnen gleich, Licht und Clip-Länge wie früher. Alter Plan mit Prompt sichtbar.
- Gefunden und behoben: Jeder Plan aus 2.3.1 galt als „geändert“, weil sechs neue Felder fehlten. Duplizieren, Prüfen und Freigabe waren gesperrt (`NEUE_FELDER` in `index.html` und `planung.py`).
- Rückweg: Sicherung über den Ordner entpackt, 2.3.1 läuft wieder, Projekte gleich.
- Nicht geprüft: START.bat auf Windows nach dem Update und der Download direkt von GitHub (geht erst mit dem Release).

## Test Z12: Projekt löschen (27.12.2026)

- Wunsch des Nutzers. `papierkorb.py` verschiebt den Projektordner nach `daten/papierkorb` (Umbenennen, also ganz oder gar nicht). Updates fassen `daten` nicht an, Sicherungen enthalten es.
- Läuft am geöffneten Projekt eine Aufgabe oder ein Render, wird nicht gelöscht. Ist das Projekt offen, wird das Formular geleert, sonst legte Strg+S es sofort wieder an.
- Der Papierkorb wird nie von selbst geleert.

## Test Z13: Export mit Vorschau (28.12.2026)

- Wunsch des Nutzers. Die Liste zeigte nur Dateinamen, selbst geschnittene Filme fehlten, und nach einem neuen Schnitt blieb das alte Maestro-Video gewählt.
- `export.auswahl` liefert alle fertigen Videos, `/api/export/info` gibt sie als `videos` aus. Einzelne Clips, Exporte und hochskalierte Fassungen fehlen absichtlich.
