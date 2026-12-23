# Test B6 · Handlungsliste ohne Handarbeit (Übergabe an Codex)

Stand 22.12.2026, Basis 61b85be (Test B5b), Zweig `feature/2.3.0`. Gebaut von Claude.

## Anlass

Batman/Harley-Test mit B4b. Die Liste in Easy war zu technisch. Ollama hatte eine Handlung erfunden („Batman throws Harley Quinn“),
zwei Handlungen fehlten, Bruchstücke wie „Above her head.“ und ein deutscher „fester Gegenstand“ standen im Prompt.

## Was neu ist

| Bereich | Änderung |
|---|---|
| `kurzregie.py` (neu) | Szenen werden im Code in Teilsätze zerlegt, das Subjekt wird übernommen. Ollama übersetzt nur noch: 1 Aufruf je Szene, höchstens 1 Nachfrage. |
| Prüfung | Vertauschte Figuren, deutsche Antworten, fehlende Sätze und ein Versuch, der als Gelingen übersetzt wurde, werden erkannt. Offene Zeilen bleiben sichtbar. |
| Easy Schritt 2 | Kurze Übersicht statt Formular. Die KI läuft spätestens vor dem Konzept selbst. Bei bestandener Prüfung wird die Liste automatisch bestätigt. |
| Profi | Editor unverändert. „Mit Ollama vorschlagen“ nutzt ebenfalls `kurzregie`. Der alte Weg ist nur noch über `gruendlich` in `/api/handlung` erreichbar. |
| Übergaben | „Bernd reicht …“ und „Dino nimmt …“ werden eine Zeile mit `vorgang=pass`. |
| Feste Gegenstände | Was das Drehbuch bewegt, wird mit Handlungsliste nicht mehr als fester Gegenstand in den Prompt geschrieben. |
| Ortswechsel | Der neue Platz ersetzt die Startposition. Auftritte bekommen einen weiteren Bildausschnitt. |
| Konzept in Easy | Kurze Zusammenfassung je Clip. Das Formular liegt unter „Details ändern“. Mit automatischer Liste entfällt der Regieaufruf (`dynamik`). |
| Deutsche Angaben | `eingaben_en.py` übersetzt Ausrüstung, Ort, Positionen und Ortsplan beim Planen. Das Formular behält den deutschen Text. |
| Zeitschätzung | An Bernd/Dino geeicht (passte real in 10 s): solo 1,0 · teil 0,3 · wechsel 1,5 · Sprecherwechsel 0,3 s. Bisher nur dieser eine Messpunkt. |
| Positionen | Steht eine von zwei Figuren hinter einem Element, wird die andere davor vorgeschlagen, sichtbar als Vorschlag. |
| Chat-Import | `null`, Zahlen als Text, fehlende Kürfelder und Szene 0 werden angenommen. |

- **Sperrfenster beim Rendern** (`#renderDialog`, `renderSperre()` in `static/index.html`): Testclip, ganzer Film, Nachdreh. Ausblendbar, erscheint nach F5 wieder, Abbruch mit Rückfrage (Testclip: `render.test_abbrechen`, neu).
- Statusabfragen (`test_status`, `job`, `nachdreh/status`) werfen bei einem gescheiterten Lauf nicht mehr. Vorher stand dort „Status nicht abrufbar“ statt des echten Fehlers.
- Aussehen von Nebenfiguren wird wörtlich übersetzt (`eingaben_en.phrase("look")`), ohne „no Santa hat“.

## Belegt

- Alle Tests grün. Acht Prompts ohne Handlungsliste sind bytegleich zu B3.
- Die Antworten in `tests/qwen_b6.json` stammen vom echten qwen3:8b (temperature 0, num_ctx 8192).
- Bernd/Dino und Batman/Harley laufen mit automatischer Liste bis zur Freigabe ohne roten Hinweis.

## Batman, Testclip 3 (Seed 542924845, 8 s)

- Gut: kein zweiter Batman, Seil fällt, Harley greift es und schwebt hinaus, Batman bleibt allein.
- Fehler im Prompt, behoben: Jokers Platz und die Kamerafahrt fehlten (`_nur_ort`), Joker ohne Aussehen, Harley stand trotz Abgang im Endzustand, „swaps her hand“ ohne Ersatzteil.
- Freigabe stoppt jetzt bei benannten Gästen ohne Aussehen (`steckbrief.gaeste_ohne_aussehen`).
- Bestehende Handlungslisten bleiben unverändert, bis in Schritt 2 „Neu erstellen“ geklickt wird.
- Wiederholung mit B6o (Seed 252837150): Joker auf dem Steg, Kamerarückfahrt, Seil, Abgang nach oben, Batman allein. Kein Baseballschläger. Schwach: Ersatzhand sieht aus wie die alte, keine erkennbare Winde. B6p übernimmt die Beschreibung der Ersatzhand (`_ersatzteile`).
- Clip 2 mit B6p (Seed 431878469): Handtausch klar lesbar. Harley steht dort rechts, in Clip 3 links. Daher feste Bildseiten (`requisiten.feste_seiten`), Reihenfolge der Besetzung = links nach rechts. Antworten aus Schritt 6 („batman steht links“) und das Drehbuch gehen vor (B6r).
- Ganzer Film mit B6r (Seed 562370840, 24 s): Clip 1 und 2 gut, Seiten bleiben gleich. Clip 3 beginnt als Nahaufnahme und zeigt einen Baseballschläger statt der Ersatzhand. B6s: Ersatzhand in der Handlung genannt, ein statt zwei Handschuhe im Aussehen, erstes Bild mit beiden Figuren. Noch nicht gerendert.
- Erster Lauf: Baseballschläger am Anfang, steht nicht im Prompt. Vermutlich aus dem Referenzbild. Neue Regeln noch nicht mit echtem Ollama geprüft.

## B6t: Bildgruppen

- `bildgruppen.py`, `static/bildgruppen.js`: Reiter in Galerie und Bildauswahl (Schritt 3). Reihenfolge: eigene Wahl, Rolle im Projekt, Datei- und Ordnername, sonst Sonstiges.
- Gespeichert in `projekte/bildgruppen.json`, damit die Wahl beim Kopieren von `projekte` mitkommt. Alte Zuordnungen aus dem Browser werden einmal übernommen.
- Die Werkstatt vererbt die Gruppe des Ausgangsbilds. Ein Bild aus „Orte“ kommt als Ort in die Besetzung.

## Maestro 4.6.1 (21.12.2026), im Quelltext geprüft

- Keine Änderung an Agent Access oder den H3-Leitfäden seit 4.6.0. Der Assistent braucht keine Anpassung.
- Referenzen gelten weiterhin für jeden Clip, eine Auswahl je Clip lehnt Maestro ab (`_ordered_reference_ids`). Der Director rendert weiter mit Seed −1.
- `finish_film` (Scope manage) kann Musik und Stimmen auf eigenen Spuren unter fertige Clips legen. Idee für später.

## B6u: Clip nahtlos anschließen

- Befund vom 23.12.2026: Clip 3 von Hand in Maestro mit Startbild gerendert (H3 Fused 4-Step, Frames, Seed 344724248, 8 s). Ersatzhand, Bildseiten und Teile am Boden bleiben, der Übergang zu Clip 2 ist nicht zu sehen. Schwach: Joker schwebt am Ende mit nach oben.
- `nahtlos.py`, Routen `/api/nahtlos/vorschlag|pruefen|starten`, Dialog `#nahtDialog`: letztes sichtbares Bild des vorigen Clips wird Startbild (`video.frames`), der Clip-Prompt wird in MiniMax' Startbild-Format umgeschrieben. Render erst nach Freigabe.
- Die Fassung steht mit `art: "startbild"` im Nachdreh-Verlauf. Maestros Nachdreh-Budget bleibt unberührt, übernommen wird wie beim Nachdreh.
- Nur Kurzfilm. Stimmproben wirken im Startbild-Modus nicht.
- Neues Feld `stimmtext` je Figur (Schritt 3), Satz `steckbrief.MARKE_STIMMEN` in jedem Clip, in dem die Figur ohne Stimmprobe spricht.

## B6w: Film von Anfang an nahtlos

- `kette.py`, `static/kette.js`, Routen `/api/kette/vorschlag|prompt|starten|weiter`. Auswahl auf der Freigabeseite, nur Kurzfilm ab zwei Clips. Voreinstellung bleibt der normale Render.
- Clip 1 läuft als eigener Director-Auftrag mit Referenzbildern (`render.einzelclip`, gemeinsam mit dem Testclip). Folgeclips laufen über `nahtlos.py`. Vorschlag für einen neuen Einstieg mit Referenzbildern: anderer Ort, neue Figur mit Bild, Clip über 14 s.
- Modus `pause`: Karte `#ketteKarte` nach jedem Clip (weiter, noch mal, Rest ohne Pause, Prompt ändern). Modus `durch`: eine Freigabe für alle Clips.
- Jeder Clip steht als `art: "startbild"` im `nachdreh_verlauf`, `uebernommen` heißt im Film. `kette.anschluss()` nimmt Folgeclips aus dem Film, wenn sie an einer anderen Fassung hängen.
- Vor jedem Start wird die Auflösung mit der bestätigten Tabelle verglichen. Fehlt das Startbild-Modell, startet auch Clip 1 nicht.
- Stehende Gäste bekommen im Startbild-Prompt „stays … until the last frame“. Figuren, die im vorigen Clip fehlen, stehen unter „Appearing later“ statt als Teil des Startbilds.

## B6x

- Renderfenster und Nahtlos-Dialog nutzen das Layout von `#arbeitDialog` (gemeinsame CSS-Regeln). Ohne bekannten Fortschritt bleibt der Balken ausgeblendet.

## B6y: nur einen Clip eines nahtlosen Films neu

- Meldung vom 23.12.2026: Film mit B6w komplett durchgelaufen, Ton in Clip 1 missraten, kein sichtbarer Knopf (Easy hatte keinen, Profi nur unter „Clips verbessern & Schnitt“). Jetzt steht die Karte auch beim fertigen Film.
- „Nur diesen Clip neu“: `video.frames` mit zwei Bildern, Maestro nimmt das erste als `image_start` und das letzte als `image_end` (`native_creative.py`). Ankerzeile nach MiniMax FL2VA (`nahtlos.ANKER_ENDE`). `endet_wie` hält fest, an welchem Bild die Folgeclips hängen.
- Nur bei Cliplängen, die H3 genau trifft (124 + 17k Bilder), sonst „Ab hier neu“. Mit echtem Maestro noch nicht geprüft.

## B6z: Stimmen im fertigen Film angleichen

- Meldung vom 23.12.2026: „Nur Clip 1 neu“ mit Start- und Endbild hat mit echtem Maestro funktioniert, der Übergang zu Clip 2 passt. Stimmproben wirken aber nur in Clips mit Referenzbildern, in nahtlosen Clips erfindet H3 je Clip eine Stimme.
- `stimmen.py`, `static/stimmen.js`, Routen `/api/stimmen/vorschlag|angleichen`. Maestros Revoice (SeedVC, `api.post_tools_revoice`, Recht generate) tauscht je Figur die Stimme im ganzen Film, danach mischt ffmpeg je Dialogzeile die passende Fassung. Bild wird nicht neu kodiert.
- Reihenfolge der Sprecher aus den Prompts, Clipgrenzen aus den Fenstern, Wechsel im Clip aus Pausenlänge und Textlänge. Am echten Film findet das den Wechsel bei 3,76 s richtig. Der Nutzer kann Zeiten ändern, danach wird nur neu gemischt.
- Verworfen: Revoice-Modus `two` (ordnet Sprecher nach automatischer Erkennung zu, die bei wechselnden Stimmen nicht passt).

## B7: Lautstärke nach dem Angleichen

- B6z mit echtem Maestro bestätigt (23.12.2026, „klingt super“). Revoice liefert den Ton aber leiser: Geräusche rund 5 dB, Stimmen 6 bis 19 dB, der ganze Film -21,6 statt -10,6 LUFS.
- `stimmen.lautstaerke()` hebt jede laute Stelle wieder auf das Maß des Originals, danach Begrenzer. Am echten Film: -11,4 LUFS.
- Stimmproben: Revoice nutzt höchstens die ersten 25 s und reinigt sie nicht (`voice_clone._load_reference_voice`). H3 teilt sich 15 s für alle Stimmen eines Clips.

## B8: Probesatz in Clip 1

- Meldung vom 23.12.2026: Mit Stimmproben sprach H3 in Clip 1 den Satz aus der Probe. Nahtlose Filme schicken deshalb auch für Clips mit Referenzbildern keine Proben mehr (`render.einzelclip(ohne_proben=True)`). Die Stimmen setzt danach „Stimmen angleichen“.
- Offen: Der normale Render und der Testclip schicken die Proben weiter mit, dort kann es auch passieren.

## B9: fremder Satz am Anfang, Anzeige bei einem einzelnen Clip

- Meldung vom 23.12.2026: Harley sprach in Clip 1 zuerst „Was wird das?“ (Batmans Satz). Beim Umschreiben in den Startbild-Prompt fiel der Schutzsatz „Only the tagged lines …“ weg. Jetzt nennt der Prompt, wer zuerst spricht, dass die anderen bis dahin schweigen und dass jede Zeile genau einmal fällt. Noch nicht im Render bestätigt.
- Beim Erneuern eines Clips zeigt das Fenster „Clip N wird neu gerendert“ statt „Clip N / 3“, der Fortschritt gilt nur für diesen Clip (`kette.einer`).

## B10: Karte für den fertigen Film in jedem Reiter

- Meldung vom 23.12.2026: „Stimmen angleichen“ fehlte in Profi. Bei fertigen Filmen öffnet Profi den Reiter „Clips“, die Karte lag unter „Live“. Das betraf auch die Karte in der Pause zwischen den Clips. Beide liegen jetzt in `#filmKarte` über den Unterreitern und in Easy Schritt 11.
- Film mit B8 bestätigt: kein Probesatz mehr, Stimmen einheitlich (Batman 80 bis 92 Hz in Clip 1 und 2), -10,9 LUFS.

## B11: Café-Drehbuch, doppelte Figur

- Meldung vom 23.12.2026: Zweite Tante_Marie ab 3,5 s, ihre Antwort fehlte, Bernd saß nicht gegenüber, Endzustand falsch.
- Ursache: „3. Tante_Marie: Ja, setz dich gerne.“ galt wegen der Nummer als Handlung und wurde zu „Tante_Marie sits on the chair“. Nummerierte Zeilen mit einer Figur der Besetzung sind jetzt Dialog.
- „setzt sich ihr gegenüber“ wird ohne KI übersetzt, mit leerem Stuhl und Gegenüber. `kurzregie.neuer_platz()` führt Platzwechsel in den Endzustand. „die beiden“ und „beide“ werden zu Namen, „Reaktion:“ fällt weg, das Lächeln bleibt erhalten.
- Sitzt eine Figur und steht die andere, heißt der Ausschnitt „every head fully in the picture“. Eine Kamerafahrt widerspricht nicht mehr der festen Kamera.
- Noch nicht mit echtem Maestro geprüft.

## B12: Auftritt einer Figur

- „steps into the frame“ und Ähnliches: Die Figur steht bis dahin nicht mehr mit ihrem Platz aus Schritt 6 im Prompt (`requisiten.noch_draussen`). „walks toward the table“ zählt als Platzwechsel.
- Der Hinweis „Bildstil unklar“ sagt jetzt, dass er nur zur Info ist.

## B13: fester Datenordner

- `datenordner.py`: Zeigerdatei `%LOCALAPPDATA%/Maestro Assistent AI/datenordner.txt` nennt den Ordner für `projekte`, `presets`, `daten`, `modelle`, `cuda-libs`, `config.json`, `darsteller.json`. Ohne Zeiger bleibt alles im Programmordner. Tests ignorieren den Zeiger immer.
- Einrichten in den Einstellungen: kopiert, verschiebt nie, passt Verweise auf den Programmordner an, schreibt den Zeiger zuletzt, startet neu. Liegt dort schon ein Datenordner, wird er unverändert benutzt.
- Ist der Ordner nicht erreichbar, startet das Programm nicht. Sonst entstünden zwei Datenstände.
- Sicherungen vor Updates enthalten den Datenordner. `logs`, `sicherungen` und `whisper-env` bleiben im Programmordner.

## B14: genau ein Auftritt

- Café-Render mit B11 (Seed 730481966): Dialog und Hinsetzen stimmen, aber Onkel_Bernd ist durchgehend doppelt. Der Prompt nannte ihn „in the foreground“ und ließ ihn danach „steps into the frame“. Der Satz „appear exactly once“ verhindert das nicht.
- B12 lässt den Platz bis zum Auftritt weg. B14 ergänzt „At first only … is in the picture“ und eine Seite für den Auftritt, wenn das Drehbuch keine nennt.

## B15: deutsche Lesehilfe im Ortsplan

- Unter jedem Feld in Schritt 4 steht die deutsche Übersetzung (`kulisse.deutsch`, `/api/deutsch`, gemerkt in `daten/deutsch.json`). Das Feld bleibt englisch, Maestro bekommt weiter diesen Wert. Während eines Renders gibt es nur schon bekannte Übersetzungen.

## B16: von Anfang an sitzen

- Café mit B14-Prompt gerendert (Seed 798993646): ein Bernd, eine Marie, Dialogfolge, Hinsetzen, Lächeln und Kamerafahrt stimmen. Rest: Marie stand im ersten Bild und setzte sich erst.
- `requisiten.sitzt_schon`: Im ersten Shot heißt der Ausgangszustand jetzt „is already seated at …“ statt „sits at …“. Hinsetzen als Handlung bleibt unverändert. Mit echtem Maestro noch nicht geprüft.

## B17: Ortswechsel nach draußen ohne eigenes Bild

- Vorher stand nach „gehen aus dem Cafe raus“ weiter „stands at the table“ im Prompt, und der Teil draußen bekam Ortsbild und Ortsplan von drinnen.
- `aussen.py`: Verlassen alle Figuren das Gebäude und nennt eine spätere Szene „draußen“, beginnt dort ein eigener Clip (`handlung.verteilen`, mindestens zwei Clips). Alte Plätze, Ortsbeschreibung, Ortsplan und feste Gegenstände entfallen.
- Nahtlos: Der Clip beginnt mit Referenzbildern ohne Ortsbild (`kette.neustarts`, `render.einzelclip`). Beim normalen Rendern geht das Ortsbild an alle Clips, darum ein gelber Hinweis.
- Mit echtem Maestro noch nicht geprüft.

## B18: Paar geht gemeinsam

- qwen3 lieferte für „Onkel_Bernd und Tante_Marie gehen raus“ zwei Sätze und meldete nur Bernd als weg. Marie blieb mit „stands upright“ im Endzustand und im Clip draußen stehen.
- `aussen.verschwindet`: alle genannten Figuren gelten als weg. `kurzregie.gemeinsam`: zwei gleiche Sätze werden zu „A and B walk … together“.

## B19: kein zweites Paar draußen

- Café mit B18 gerendert: Clip 1 gut (Marie sitzt ab dem ersten Bild). Clip 2 draußen: gestellter Anfang, das Paar geht an der offenen Tür vorbei, dann kommt ein zweites Paar aus der Tür. Auslöser: „entrance door“ und „no part of the interior“ im Ortssatz, dazu feste Kamera bei 8 Sekunden Gehen.
- Ortssatz ohne Tür und Innenraum. Erstes Bild: schon im Gehen. Kamera fährt mit. Endzustand: „are still walking …“.
- Neu drehen: Referenzclips haben jetzt einen änderbaren Prompt (`kette._referenz_prompt`). Alte Außen-Prompts werden dabei neu gebaut (`kette._auffrischen`).

## Offen

- B6u über Agent Access gerendert (Seed 940076495): Startbild richtig, Handlung fehlt, ab 4,7 s fremde Person. Ursache: Maestro teilt Prompts mit Absätzen im Startbild-Weg an Zeilenumbrüchen und nahm nur die erste Zeile (`wgp.py`, `multi_prompts_gen_type`). B6v sendet `multi_prompts_gen_type: 2` und prüft den Wert vor der Freigabe. Bestätigt mit Seed 463016900: Ablauf vollständig, Joker bleibt auf dem Steg, echte Winde, Batman am Ende allein. Schwach: Das Seil erscheint schon im Konfetti, ein gelber Kasten taucht rechts auf.
- `stimmtext` ist noch nicht mit echtem Ollama geprüft.
- B6w (`kette.py`) ist nur mit nachgestelltem Maestro geprüft. Offen: erster echter Film, Abbruch eines Startbild-Clips (`api.post_cancel_by_job_id`), Wirkung von `weiter` nach Neustart des Assistenten.
- Offizielle Kamerabegriffe gelten bisher nur im Startbild-Prompt.

- Abbruch eines Testclips gegen echtes Maestro (bisher nur nachgestellt).


- Erster Render (Testvideo, Seed 581385075, 10,125 s): ein Take ohne Schnitt, drei Repliken in Reihenfolge, ein Becher, Übergabe sauber, Rede endet bei 9,25 s. Fehler: Bernd steht durchgehend vor der Theke statt in der Bude.
- Verdacht, nicht belegt: Look verlangte Jeans und Stiefel, obwohl die Theke den Unterkörper verdecken soll. Das ist jetzt bereinigt (`sichtbare_kleidung`). Test I hatte ebenfalls Stiefel im Look und klappte, das Ganzkörper-Referenzbild und die Bildreihenfolge (Ort zuerst) kommen also auch infrage.
- Zweiter Render (Seed 334534309): Ablauf, Zeigegeste, Übergabe mit beiden Händen gut, Bernd wieder vor der Theke, obwohl Prompt und Look bereinigt waren. Bild 0 übernimmt die Seitenansicht des Referenzbogens samt Jeans und Schürzenschleife. Starker Hinweis, dass das Referenzbild den Text schlägt. Nächster Versuch nur mit neuen Bildern: Oberkörper von vorn, Bude im Hochformat. Erst danach über eine Automatik entscheiden.
- Dritter Render (Seed 163158996, 10,125 s): bestanden. Bernd durchgehend in der Bude, kein Schnitt, ein Becher, Übergabe sauber, Rede endet bei 9,45 s. Geändert waren mehrere Dinge zugleich: Oberkörperbild ohne Beine, leeres Ortsbild im Hochformat, passende Ortsbeschreibung, Ort als drittes statt erstes Bild. Welcher Punkt den Ausschlag gab, ist nicht einzeln belegt.
- Daraus gebaut: Zuschnitt auf den Oberkörper in Schritt 3, sobald das Drehbuch eine Figur hinter eine Theke stellt. Offen: Einfrieren des Grinsens kaum sichtbar, Zeigegeste nicht eindeutig.
- Die Zerlegung arbeitet mit Wortmustern. Verschachtelte Nebensätze bleiben als ein Teilsatz stehen.
- Positionsvorschlag ohne Anker: Figur mit den meisten Handlungen vorn (seit B6j).
- `bewegung.planen` kann nach der Abnahme entfallen.
