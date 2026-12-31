# Test 2.4.1-A

Anlass: Testbericht vom 28.12.2026 (Test Z11, Pika Flex, 720p, 9:16, 8 Clips zu 14,4 s).

- **Nahtlos ab 10,1 s:** `minimax_h3_fused_turbo` hat ein Fenster von 243 Bildern. Maestro teilt längere `video.frames`-Aufträge in zwei Fenster und verlangt dann `windows`. `nahtlos.vorbereiten` gibt jetzt `sliding_window_size` mit. Mit Maestros eigenem Code (4.6.1) nachgerechnet: 12 GB, 704x1280, 345 Bilder = ein Fenster. 8 GB: weiter zwei, deshalb fragt `nahtlos.laenge_pruefen` vor Clip 1 nach.
- **Namen mit Nummer:** Das Anklicken eines Bildes vergab „Figur 1“. `drehbuch.kurzname` lässt solche Namen ganz.
- **Zu lange Clips:** `handlung.leerlauf` warnt unter 50 % Rede und ab 4 s Rest. Grundlage: Ein Satz auf 14,4 s ergab Fantasiesprache, gleiche Sätze auf rund 5 s (Maestro Studio) nicht.
- Offen: Wirkung im Render ist nicht geprüft. Schiff im Hintergrund, doppelte Figur und Truhe voller Essen brauchen die projekt.json.

# Test 2.4.1-B

Mit der projekt.json zum Bericht: Das Drehbuch nannte Suse_Schrubber und Erna_Nudelklotz, die Besetzung Figur_1 und Figur_2. Jeder Prompt beschrieb beide Personen doppelt (Referenzbild und Nebenfigur), im Film stand Suse bei 0:43 zweimal.

- `steckbrief.doppelte_namen` stoppt die Planung, Knopf „Namen angleichen“ in der Besetzung.
- `kurzregie.kulisse_satz`: Teilsätze ohne Figur und ohne Bewegung kommen je Clip in den Prompt. Deutsche Sätze übersetzt Ollama einmal (`kulissen_en`). Vorher fehlten Schiff, Fußspuren und „leer“ bei der Truhe.
- Das ganze Drehbuch mit richtigen Namen nachgebaut (ohne KI): 29 Bewegungen, keine Ortszeile darunter, Blickziel in Clip 1, 2, 5 und 6.
- Offen: Render steht aus. Schwert bleibt laut Prompt ab Clip 2 in der Hand, in Szene 13 wird es noch einmal gezogen (steht so im Drehbuch).

# Test 2.4.1-C

Anlass: Kurzfilm „Zufall_Begegnung“ (nahtlos, 5 Clips). Sven sprach bei 0:43 die Regieklammer mit, die Wunderkerze war eine normale Kerze.

- `drehbuch.ohne_regie`: Klammern mit Text in Dialogzeilen fallen aus der Rede, die Seite weist darauf hin. Reine Zahlen in Klammern bleiben.
- `prompt_sprache.begriffe`: Wunderkerze = handheld sparkler, Tischfontäne/Tischfeuerwerk/Tischvulkan = small tabletop firework fountain.

# Test 2.4.1-E

Anlass: Bericht vom 28.12.2026 zu Test A (11 Clips zu 10,1 s, Pika Flex, 720p).

- „Englische Fassung fehlt“ bei Clip 2: `kette.sprache_vorab` prüft alle Startbild-Prompts vor Clip 1, übersetzt Reste und nennt sonst Clip und Stelle. Das auslösende Wort ist ohne projekt.json unbekannt.
- Bewegung rot, obwohl vorhanden: Stehen alle Teilsätze vor derselben Sprechzeile, ist der Hinweis gelb. Eine einzelne Bewegung an falscher Stelle bleibt rot. Der Originalfall (B14) ließ sich nicht nachstellen.
- Renderzeit: Film vom 28.12. war auf 50 min geschätzt und brauchte 99 min. `renderzeiten.json` merkt jetzt Pixel und Modell.

# Test 2.4.1-F

Anlass: zweiter Plan von „Zufall_Begegnung“ (Test C, Handlungsliste noch aus Test A). Geprüft vor dem Render.

- `prompt_sprache.projekt_begriffe` zieht Handlungsliste und Gegenstandsnamen beim Planen nach, `KEIN_DING` streicht Funken, Rauch und Licht.
- `regieliste.wechsel` und `kurzregie.ARTEN`: „in die Hand drücken/legen/stecken“ ist eine Übergabe, „nimmt … von der Theke“ bleibt sichtbar.
- `kontinuitaet.bericht`: erst nehmen, dann weitergeben ist kein Fehler.

# Test 2.4.1-G

Anlass: Musikvideo „Nothing Is Impossible“ (25 Clips, 10 Orte, keine Ortsbilder). 24 von 24 Clips bekamen den Endzustand des vorigen Clips, auch nach einem Ortswechsel.

- `steckbrief.anderer_ort`: Ohne Ortsliste entscheidet der Kulissensatz am Clipanfang. Haben zwei Clips unter 35 % gemeinsame Inhaltswörter, entfällt die Übergabe. Fehlt der Satz, bleibt es beim alten Verhalten.
- `alles_einfuegen`: Ohne Ortsbild und Ortsplan stehen feste Gegenstände nur in Clips, die sie nennen, auch nach dem Speichern der Tabelle.

# Test 2.4.1-H

Anlass: Für „Nothing Is Impossible“ (Musical) gab es keinen passenden Stil, nur Filmgenres.

- `stil.MUSIK`: zehn Musikstile. Der kurze Baustein kommt in jeden Clip, die Regie-Vorgabe nur an Briefing-Vorschlag, KI-Regie und Prompt-Planer.
- Keine Lichtquellen, Orte, Mikrofone oder festen Instrumente in den Bausteinen. Die Regel gegen Disco- und Neonlicht gilt weiter.
- Oberfläche: eigene Reihe „Musikstil“, nur bei Musikvideos. Der Hinweis aus dem Suno-Style wählt nichts von selbst.

# Test 2.4.1-I

Anlass: Im Testfilm sangen Rick und Lena in Clip 8 und 14 mit, obwohl laut Prompt nur Tom singt. Vorbild sind die „Music performance roles“ aus Maestro 4.6.1 (`app/services/director/music_performance.py`), die nur gelten, wenn Maestro die Prompts selbst schreibt.

- `singen.py`: Rolle je Figur (`bilder[].singt`), Lage je Clip (Refrain, Gesang, instrumental, unbekannt), Lippen- und Bewegungssatz in Shot 1.
- Aktiv nur mit gewähltem Musikstil oder gewählter Rolle. Ältere Projekte, Kurzfilme und Bühnenauftritte bleiben unverändert.
- Die Zeiten kommen aus `gesang.messen`. Fehlt das Werkzeug, zählen Liedtext und Abschnitte. Unklare Stellen gelten nicht als instrumental.
- Noch offen: Wirkung mit H3 an Testclips prüfen.

# Test 2.4.1-J

- `steckbrief.einfuegen` lässt Lippen- und Bewegungssatz stehen. Testclip (`render.einzelclip`) und Nachdreh setzen die Steckbriefe neu ein und entfernten ihn dabei. Gefunden am 29.12.2026 vor dem ersten Testclip mit Test I.

# Test 2.4.1-K

- `steckbrief.moebel_alle`: Ohne Ortsbild und Ortsplan entfällt der feste Möbelsatz, wenn ein Prompt Form oder Art des Tisches nennt (`TISCH_FORM`). Der Satz stammt aus einem Weihnachtsfilm und passte nicht zur Küche.

# Test 2.4.1-L

Anlass: Wunsch von Digioso (29.12.2026).

- `werkstatt.bildmodell` liest `maestro_bild_erzeugen` und `maestro_bild_bearbeiten`. Genutzt in Werkstatt, Startbild und `bildgen`. Leer bleibt alles wie bisher.
- Ideogram 4.6 und Ming bekommen Vorlagen als Liste (`I`), alle anderen weiter mit Hauptmotiv (`KI`).
- Noch nicht mit echten Modellen erzeugt.

# Test 2.4.1-M

Anlass: Der Musical-Stil brachte im ganzen Film mehr Tanz, wirkte aber nicht wie ein Musical. Danach drei Testclips am 31.12.2026 (H3 Fused 4-Step References, 960x544).

- **`bausteine.py`:** `vorschlag` verteilt höchstens einen Baustein je Clip nach `singen.lage` (Refrainbeginn = Ensemble, davor Alltag oder Lichtwechsel, Strophen abwechselnd Ansingen, letzter Clip Schlusspose). Ohne erkannte Refrains zählt die Energie. Eigene Wahl in `projekt["bausteine"]`.
- **Planer:** `clip_text` geht als Pflicht in den Auftrag je Clip (Ollama und Kopierauftrag), `plan_text` ins Konzept.
- **Einsetzen:** `vorlage` ersetzt die Handlung, der Ortssatz bleibt. Steckbriefe, Stil und Lippen-Satz setzt die Prüfung ein.
- **Schluss-Satz:** Mit Tänzern heißt es „the dancers stay in the two rows behind them“, sonst weiter „no other person joins“.
- **Ortswechsel:** `steckbrief.kulisse_satz` überspringt reine Kamerasätze.
- **Testclip-Dauer:** bis zum Änderungsdatum der Videodatei.

Gerendert geprüft: Ansingen, Lichtwechsel, Ensemble, Schlusspose. Nicht gerendert: „Alltag wird zu Tanz“ und die Schrittfolge in drei Teilen (im Test waren die Arme schon nach 2 s oben).

# Test 2.4.1-N

Zwei Testclips mit Test M (31.12.2026): Das Ensemble mit „In the first part … In the middle part … Only in the last part …“ läuft in der richtigen Reihenfolge. „The walk turns into a dance step“ ergab nur Gehen im Gleichschritt.

- **`bausteine.vorlage("alltag")`:** drei Teile mit gestaffeltem Einsatz, Totale mit Füßen. Noch nicht gerendert.
- **`bausteine._allein`:** kein Ansingen, wenn im fertigen Prompt nur eine Figur steht. Eine eigene Wahl bleibt.
- **Testlauf:** `ohne_fehlalarm` auch in `render.testlauf_vorbereiten`.

# Test 2.4.1-O

Anlass: Stiltest Pop-Rock mit „Keep On Walking“ (31.12.2026), drei Ausschnitte als kurzer Film mit Song.

- **`stil.py`:** neuer Musikstil `poprock`. `auswahl` macht aus Pop + Rock Pop-Rock, die Seite ebenso (`genresMitPoprock`).
- **`bausteine.POPROCK`:** `strophe`, `groove`, `explosion`. `band` verteilt die Instrumente nach der Beschreibung der Figur, sonst Akustikgitarre, Bass, Schlagzeug, E-Gitarre. `_band_vorschlag` verteilt die Bausteine.
- **Doppelte Figur:** Im ersten Render saß Lena halb verdeckt am Schlagzeug und stand noch einmal daneben. Mit Anzahl („Exactly three people: …“) und freiem Platz rechts war sie nur einmal da.
- **`steckbrief`:** tragbare Instrumente sind kein Vorschlag für feste Gegenstände. Schon eingetragene ohne Lage verlieren „it never moves“.
- **`uebergabe_einfuegen(…, nr)`:** kein „Opening state“, wenn der Clip eine eingesetzte Baustein-Fassung hat.

Gerendert geprüft: alle drei Bausteine mit Tom (Akustikgitarre), Rick (Bass) und Lena (Schlagzeug). Nicht gerendert: E-Gitarre, andere Besetzungen und ein ganzer Film vom Planer.

# Test 2.4.1-P

- **`gegenstaende_vorschlagen`:** ein Schlagzeug wird nicht mehr vorgeschlagen. Gefunden beim Planen des ganzen Films „Keep On Walking“ (31.12.2026): Mit zwei Explosion-Clips landete der Halbsatz mit Lenas Haltung im Aussehen des Gegenstands.
- **`doppelte_weg`:** Prompts mit „One continuous take without any cut.“ werden nicht mehr mit dem vorigen Clip verglichen. In Clip 17 fielen vier Sätze weg, darunter Toms Platz und die Anzahl der Personen.
