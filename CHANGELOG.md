# Änderungen

Vollständige Versionsliste des Maestro Assistenten (auch in der Hilfe des Programms).

## 2.5.0 (Test A)

- Seite 1 passt sich der Projektart an. Du wählst zuerst Musikvideo Solo, Musikvideo Band, Bühnenauftritt oder Kurzfilm, danach erscheinen nur die Felder, die dazu gehören. „Serie“ ist schon zu sehen, kommt aber erst später.
- Selten gebrauchte Felder liegen unter „Mehr Einstellungen“. Hast du dort etwas geändert, steht es schon in der Kopfzeile, zum Beispiel „Self Refiner an“.
- „Musikvideo Solo“ gilt auch für die KI: Sie erfindet keine Band und keine weiteren Sänger mehr. Die Pop-Rock-Bausteine, die eine Band brauchen, werden dann nicht vorgeschlagen.
- Den Musikstil wählst du direkt neben dem Song.
- Das Instrument wählst du bei der Figur aus einer Liste. Bisher musste „spielt E-Bass“ von Hand in die Beschreibung.
- Die gewählten Figuren stehen jetzt über der Bildauswahl. Ist schon jemand gewählt, bleibt die Bildauswahl beim Öffnen des Projekts zugeklappt.
- Deine bisherigen Projekte öffnen sich mit allen Angaben. Ihre fertigen Pläne bleiben gültig.

## 2.4.1 (Test P)

- Stehen zwei Clips mit derselben Band hintereinander, streicht die Prüfung im zweiten nicht mehr die Plätze und Instrumente als „doppelte Sätze“.
- Das Schlagzeug aus „Refrain-Explosion“ wird nicht mehr mit einer falschen, viel zu langen Beschreibung als fester Gegenstand eingetragen, wenn es in mehreren Clips vorkommt.
- Neuer Musikstil Pop-Rock mit eigenen Regie-Bausteinen: Lässige Strophe, Nah am Instrument und Refrain-Explosion. Wer welches Instrument spielt, liest der Assistent aus der Beschreibung der Figur, zum Beispiel „spielt E-Bass“.
- Wählst du Pop und Rock zusammen, wird daraus Pop-Rock. Bisher standen zwei Stilsätze im Prompt, die sich widersprachen.
- Umgehängte Gitarren gelten nicht mehr als fester Gegenstand, der sich nie bewegt.
- Setzt du einen Regie-Baustein ein, beginnt der Clip nicht mehr mit der Haltung aus dem vorigen Clip.
- „Alltag wird zu Tanz“ beschreibt den Tanz jetzt in drei Teilen: Eine Figur schnipst beim Gehen, fängt an zu tanzen, und erst am Schluss steigen die anderen ein. Im Testclip war es vorher nur beschwingtes Gehen.
- „Ansingen“ wird nicht mehr für Clips vorgeschlagen, in denen nur eine Figur zu sehen ist.
- Beim Testclip mit dem Ensemble erscheinen keine unzutreffenden Hinweise zu den Tänzern mehr.
- Neue Regie-Bausteine für den Musical-Stil: Alltag wird zu Tanz, Ansingen, Lichtwechsel, Ensemble in V-Formation und Schlusspose. Der Assistent verteilt sie passend zum Song auf die Clips. Du kannst sie ändern, abwählen oder als fertige Fassung in den Prompt einsetzen.
- Bei der Freigabe steht, welcher Baustein in welchem Clip steckt. Fehlt einer im Prompt, erscheint ein gelber Hinweis.
- Wechselt der Ort, übernimmt ein Clip nicht mehr die Schlussszene vom alten Ort, auch wenn der Prompt mit einem Kamerasatz beginnt.
- Die Renderzeit eines Testclips zählt bis zum fertigen Video. Bisher lief sie weiter, bis jemand nachsah, und die Schätzungen wurden zu hoch.
- Beim Testclip steht jetzt, dass er ohne deinen Song läuft.
- Bildmodell wählbar: In der Werkstatt stellst du unter „Bildmodelle“ ein, womit Maestro Bilder erzeugt und womit es sie bearbeitet. Bisher nahm Maestro immer seinen Standard.
- Beschreibt ein Prompt seinen Tisch schon genau, ergänzt der Assistent keinen „langen dunklen Holztisch mit Stühlen“ mehr.
- Testclip und Nachdreh behalten den Lippen-Satz. Bisher ging er beim Neueinsetzen der Steckbriefe verloren.
- „Wer singt?“ für jede Figur im Musikvideo: Hauptstimme, singt im Refrain mit, spielt ein Instrument oder singt nicht. Automatisch singt bei Musical und Schlager die Gruppe im Refrain mit, sonst nur die Hauptstimme.
- Der Assistent hört heraus, wann im Song wirklich gesungen wird. In Instrumentalteilen bleiben die Lippen geschlossen.
- Bewegungen laufen bis zum Ende des Clips weiter, statt früh in einer Pose stehen zu bleiben. Bei Balladen gilt das nicht.
- Neuer gelber Hinweis, wenn ein Prompt jemanden singen lässt, der an dieser Stelle nicht singt.
- Neue Stile für Musikvideos: Musical, Pop, Rock, Metal, Hip-Hop, Dance & Trance, Schlager & Party, Country, Ballade sowie Nordisch & Folk. Jeder Stil bringt Stimmung und Kamera in die Prompts und sagt der KI-Regie, wie Strophe, Refrain und Finale erzählt werden.
- Steht der Musikstil im Suno-Style, nennt der Assistent dir den passenden Stil.
- Musikvideos ohne Ortsbild: Wechselt der Ort, beginnt der neue Clip nicht mehr mit der Haltung aus dem alten Ort.
- Speicherst du dort einen festen Gegenstand, kommt er nur in die Clips, die ihn nennen. Bisher stand der Wecker aus der Küche dann in jedem Clip.
- „Drückt ihm die Wunderkerze in die Hand“ ist jetzt eine Übergabe. Bisher hielt laut Prompt weiter der Geber den Gegenstand.
- Nimmt jemand etwas von der Theke, steht das im Prompt. Bisher tauchte der Gegenstand einfach in der Hand auf.
- Falsch übersetzte Begriffe wie „wonder candle“ werden auch in schon angelegten Projekten ersetzt. Funken, Rauch und Licht zählen nicht mehr als Gegenstand.
- „Dreht sich um“, „winkt ab“ und Plätze wie „Auf der Theke“ kommen genauer im Prompt an.
- Deutsche Reste in den Prompts werden bei nahtlosen Filmen schon vor Clip 1 gefunden und übersetzt. Klappt das nicht, nennt die Meldung Clip und Textstelle.
- Eine Bewegung, die im Prompt auf mehrere Sätze verteilt ist, sperrt den Plan nicht mehr.
- Die Renderzeit wird nach Auflösung und Modell geschätzt. Bisher zählte ein kleiner Testclip wie ein 720p-Film, dadurch war die Schätzung viel zu kurz.
- Bei „Passend zum Dialog“ widersprechen sich die Hinweise zur Filmlänge nicht mehr, und der Hinweis auf zu wenig Text kommt erst, wenn es wirklich kritisch ist.
- KI-Browser lesen den Prompt nicht mehr doppelt.
- Läuft Maestro noch nicht, sagt der Assistent das klar. Die lange Fehlermeldung im schwarzen Fenster beim Neuladen der Seite ist weg.
- Regieanweisungen in Klammern mitten im Dialog, etwa „(sieht Rick entschlossen an)“, werden nicht mehr mitgesprochen.
- Wunderkerze und Tischfontäne kommen richtig im Prompt an. Bisher wurde daraus eine normale Kerze oder ein Tischbrunnen.
- Heißt dieselbe Person im Drehbuch anders als in der Besetzung (Suse_Schrubber und Figur_2), warnt der Assistent und gleicht die Namen auf Klick an. Bisher zeigte Maestro sie dann doppelt.
- Was laut Drehbuch nur zu sehen ist, steht jetzt im Prompt: das Schiff im Hintergrund, Fußspuren im Sand, die leere Truhe.
- Wer auf etwas zeigt, schaut beim Sprechen auch dorthin.
- Nahtlose Kurzfilme gehen jetzt auch mit Clips über 10 Sekunden. Bisher brach der Render nach Clip 1 ab. Schafft deine Grafikkarte die Länge nicht am Stück, sagt der Assistent das schon vor dem ersten Clip.
- Ein angeklicktes Bild wie „Suse_Schrubber.png“ gibt der Figur gleich ihren Namen. Sonst heißt sie „Figur_1“ statt „Figur 1“. Auch alte Projekte mit „Figur 1“ und „Figur 2“ verwechseln die beiden nicht mehr.
- Hinweis, wenn ein Clip viel länger ist als sein Text. Die Figuren füllen die Zeit sonst gern mit Wiederholungen oder Fantasiesprache.
- Englische Ortszeilen im Drehbuch gelten nicht mehr als Bewegung, und Sätze wie „The two women walk along the beach“ gehen nicht mehr verloren.
- Nach einem Satz über das Schiff zieht wieder die Figur das Schwert und nicht das Schiff.
- Wer zum Busch schaut, blickt beim Sprechen weiter dorthin.
- Figuren mit eigenem Bild tauchen nicht mehr zusätzlich als Nebenfigur ohne Bild auf.

## 2.4.0 (28.12.2026)

- Startbild ansehen: Vor dem Rendern zeigt der Assistent das erste Bild von Clip 1 mit Ort und Figuren. Vorschau ohne Einfluss auf den Film.
- Zufalls-Drehbuch für Tests von 10 Sekunden mit Figuren und Orten aus der Darsteller-Bibliothek.
- Speichern-Knopf in der Profi-Ansicht auch auf den Seiten 2 bis 4.
- „Ort, Tom und Mia tanzen“ und „bleibt plötzlich stehen“ werden richtig gelesen.
- Fehler behoben: „Bild bearbeiten“ und Startbild übergaben die Vorlagenbilder so, dass Maestro sie nicht benutzte.
- Easy geht auch ohne Projektnamen weiter.
- Endlosantworten von Ollama beim Konzept werden begrenzt. Danach zweiter Versuch, sonst Konzept aus dem Drehbuch.
- Ortsplan aus dem Ortsbild: Listen begrenzt, Doppeltes entfernt, zweiter Versuch bei unbrauchbarer Antwort.
- Externe KI-Chats helfen jetzt an vier weiteren Stellen, alles freiwillig und zum Kopieren: Song anhören, Drehbuch prüfen, Ortsbild lesen und den fertigen Plan vor dem Rendern gegenlesen. Übernommen wird nur, was du anklickst.
- Startbild: Mit einem Häkchen bleiben die Gäste vom Ortsbild im Bild.
- Beim Weihnachtsfilm gefunden und behoben: Auftritte mit einem Gegenstand in der Hand gehen nicht mehr verloren, kein falscher zweiter Tisch, und englische Gegenstandsnamen bleiben beim Planen erhalten.
- Hände-Prüfung: Spielt jemand Geige, Gitarre oder ein anderes Instrument, darf er nichts anderes in der Hand halten. Der Assistent erkennt das vor dem Rendern, stellt Glas oder Mikrofon ab und zeigt dir die Änderung. Das gilt auch für „Clip neu drehen“ und verhindert die dritte Hand.
- Ein Gegenstand kann nicht mehr zugleich in der Hand und auf der Theke sein. Einzelne deutsche Wörter in englischen Prompts werden erkannt und übersetzt.
- Musikvideo als Bühnenauftritt: In Schritt 1 wählst du „Bühnenauftritt vor Gästen“ statt einer Geschichte aus dem Songtext. Der Assistent plant Kamera, Licht und Gäste nach den Songabschnitten, auf Wunsch mit Instrument. Ein Briefing ist dafür nicht nötig.
- Bild bearbeiten: Bilder von KI-Diensten mit vielen Zusatzdaten behalten ihr Format. Bisher wurden sie quadratisch und bekamen graue Balken. Auch beim Einsetzen von Gegenständen ins Ortsbild bleibt das Format jetzt erhalten.
- Bühnenauftritt: In Refrains mit Chor oder Mitsing-Zeilen wie „Dam Dam dudi“ singt die Figur jetzt. Bisher hielt der Assistent sie für instrumental, wenn unter [Chorus] noch eine Musikbeschreibung in Klammern stand.
- Läuft noch ein altes Fenster, startet die neue Version nicht mehr unbemerkt daneben. Du bekommst einen klaren Hinweis. Testversionen zeigen oben ihren Namen, zum Beispiel „Test L“.
- Liedtexte von Suno werden richtig gelesen, auch mit unsichtbaren Zeichen vor [Verse] oder [Chorus]. Bisher fehlten dadurch Abschnitte. Nach einem Neuladen der Seite springt die Songauswahl nicht mehr auf den ersten Song.
- Bühnenauftritt: Versteht Whisper den letzten Refrain nicht, legt der Assistent ihn hinter das Solo statt ihn wegzulassen. Songabschnitte kommen nach einer Änderung nicht mehr aus dem alten Zwischenspeicher.
- Profi-Ansicht aufgeräumt: Unten rechts steht immer der nächste Schritt, erst „Plan erstellen“, dann „Konzept übernehmen“, dann „Weiter zu Prompts & Testclip“. „Als Testclip auswählen“ und „Testlauf prüfen“ springen zur richtigen Stelle.
- Bühnenauftritt: Clips beginnen sofort im neuen Bild. Vorher war kurz noch der Ausschnitt des vorigen Clips zu sehen. Im Saal fährt die Kamera nicht mehr zurück oder zur Seite, damit keine erfundenen Schilder ins Bild kommen.
- Bühnenauftritt: Der Assistent hört jetzt heraus, wann im Song wirklich gesungen wird. Singen und Spielen wechseln sekundengenau, auch mitten im Clip. Dafür nutzt er die Gesangstrennung, die Maestro mitbringt.
- Neuer Knopf „Singen und Spielen mit dem Song abgleichen“ unter „Mehrere Clips neu drehen“: findet bei fertigen Bühnenvideos die falschen Clips und bereitet neue Prompts vor.
- Gesang heraushören: ffmpeg aus dem Pinokio-Ordner wird jetzt gefunden. Vorher brach die Erkennung mit „WinError 2“ ab.
- Clips neu drehen: Belegt ein Spiel den Grafikspeicher, startet der Assistent gar nicht erst und sagt es dir. Scheitert ein Clip trotzdem am Speicher, bleibt sein vorbereiteter Prompt erhalten und die Reihe hält an.
- Mehrere Clips neu drehen: Jetzt mit Sperrbildschirm wie beim Film. Er zeigt den aktuellen Clip, die Restzeit und den Fortschritt und bleibt bis zum fertig geschnittenen Video offen.
- Clipliste beim Neudrehen: Neue und bisherige Fassung lassen sich direkt in der Zeile ansehen, auch während die Reihe noch läuft. „Zum Nachdreh“ öffnet jetzt immer den Vergleich.
- Bühnenauftritt: Setzt das Instrument ein, spielt die Figur jetzt sofort. Bisher nahm sie es erst sichtbar vom Ständer und kam dadurch mehrere Sekunden zu spät. Der Abgleich findet solche Clips.
- Bühnenauftritt: Jede Einstellung nennt jetzt die Bühne als Hintergrund, damit kein heller Studiohintergrund dazwischenkommt. Der leere Ständer steht in jeder Spielszene, damit keine zweite Geige auftaucht.
- Nach dem Abgleich liegt für jeden Clip ein neuer Prompt bereit, auch wenn der Assistent ihn nicht beanstandet. Reichen die Nachdrehs nicht, kannst du unter „Plan zeigen“ zwölf weitere freigeben.
- Gegenstände behalten ihr Aussehen: Unter „Mehrere Clips neu drehen“ beschreibst du einen Gegenstand einmal, zum Beispiel „gebogenes Ochsenhorn mit Silberrand“. Der Assistent schreibt dafür neue Prompts in allen Clips, in denen er vorkommt. Auch KI-Chats sollen ihn jetzt von Anfang an genau beschreiben.
- Schwache Konzepte von Ollama werden erkannt: gleiche Ideen in mehreren Clips, mehr Orte als Ortsbilder oder volle und zugleich freie Hände. Der Assistent versucht es einmal neu und warnt dich sonst vor dem Übernehmen.
- Liedtext-Erkennung: „large-v3-turbo“ ist jetzt der Standard. Bei „Skal to the Gods“ erkennt es 20 statt 7 von 23 Zeilen. Kurze Musik-Hinweise in Klammern wie „(Single heavy drum hit)“ gelten nicht mehr als Liedtext.
- Easy-Modus: Ist die Auswahl „Planen mit“ gesperrt, steht jetzt dabei, wo du die KI-Chats einschaltest.
- Nur Lichter, die zum Ort passen: Electronic oder Rave als Musikstil bringt keine Neonröhren, Laser oder bunten Lichtstrahlen mehr ins Bild. Unter „Stil“ stellst du das ein: Automatisch, Nie oder Erlaubt. Findet der Assistent trotzdem welche im Prompt, streicht er sie vor dem Rendern oder warnt dich.
- Gesungene Zeilen bleiben beim automatischen Korrigieren wortgleich. Nebenfiguren bekommen ihr Aussehen wirklich auf Englisch beschrieben.
- Antwortet Maestro während des Renderns kurz nicht, bleibt der Film im Assistenten verbunden. Bisher galt er nach einem einzigen Aussetzer als „fertig (frühere Maestro-Verbindung)“, obwohl er noch lief.
- Kurzfilm mit Dialog: Der Assistent stimmt Clip-Länge und Filmlänge auf den gesprochenen Text ab. Vorher lieferte Maestro bei manchen Modellen und Bildgrößen nur Clips von 5,2 Sekunden, und die Planung brach mit „Mehr Clips als Dialogtakte“ ab. Abschaltbar unter „Clip-Länge“.
- Start: Der Assistent sucht jetzt selbst nach einem Python, das wirklich läuft, und fällt nicht mehr auf den leeren Windows-Platzhalter aus dem Store herein. Liegt Python woanders, reicht der Pfad in der Datei python-pfad.txt neben START.bat.
- Kein Python auf dem PC? START.bat bietet jetzt an, ein eigenes Python nur für den Assistenten zu laden (etwa 21 MB). An Windows und anderen Programmen ändert sich nichts.
- Liedtext und Whisper: Ein falsch gehörtes Wort im Intro verschiebt den Anfang der ersten Zeile nicht mehr. Vorher sang die Figur dadurch schon in Clips ohne Gesang.
- Der Knopf „Plan erstellen lassen“ bleibt grau, bis alles Nötige da ist. Daneben steht, was noch fehlt, zum Beispiel ein Bild einer Figur. Vorher kam in diesem Fall nur eine englische Fehlermeldung aus Maestro.
- Dialoge verteilen sich wieder auf alle Clips einer Szene. Bei kurzen Clips landete vorher der ganze Dialog im letzten. Neu unter „Clip-Länge“: „Möglichst lange Clips“ für ruhigere Bilder.
- Beim Öffnen eines gespeicherten Projekts kommen Auflösung und Modell jetzt richtig zurück. Vorher wurde aus „Automatisch“ ein anderer Wert. Beim Wechsel des Formats bleibt außerdem die Stufe erhalten, zum Beispiel 720p.
- Dialoge ohne Handlungsliste verteilen sich nach Sprechzeit auf die Clips, auch über mehrere Szenen hinweg. Vorher konnte der letzte Clip zu voll werden.
- Clips, die länger sind, als Maestro empfiehlt, brauchen in der Freigabe einen eigenen Haken. Der Assistent berechnet keine Filme über 300 Sekunden mehr und prüft, ob Maestro die Clip-Länge wirklich übernommen hat.
- Beim Zusammenschneiden läuft eine Einstellung nicht mehr in Zeitlupe, wenn darin gesungen oder gesprochen wird. Vorher passten die Lippen dort nicht mehr.
- Die Regel gegen Disco- und Neonlichter streicht nur noch reine Beleuchtung. Gegenstände und Handlungen wie „Ein Laser schneidet die Tür auf“ oder ein leuchtendes Schild bleiben. Unklare Stellen meldet der Assistent gelb, und du entscheidest.
- Unter dem Prompt steht, welche Beleuchtung entfernt wurde. „Wieder einfügen“ holt den Satz zurück. Bei Nachtclub, Raumschiff oder Science-Fiction sind solche Lichter von selbst erlaubt, und „Nachtclub ohne Laser“ verbietet nur die Laser.
- Beim Start füllt sich die Modellliste von selbst, sobald Maestro verbunden ist.
- Ältere Projekte behalten beim Öffnen ihr bisheriges Verhalten bei Lichtern und Clip-Länge. Der Assistent weist darauf hin, wo du das ändern kannst.
- Ohne Bild einer Figur erscheint vor dem Planen ein Hinweis. Steht eine gespeicherte Auflösung nicht zur Auswahl, sagt der Assistent das jetzt.
- Eigenes Python: Ein vorhandener Ordner „python“ wird umbenannt statt gelöscht. Ordnernamen mit Prozentzeichen funktionieren. Updates lassen python-pfad.txt in Ruhe.
- Falsche Clip-Anfänge: Der Assistent vergleicht die Schnitte im Clip mit den geplanten und findet so auch kurze unbestellte Einstellungen am Anfang, sogar einzelne Bilder.
- Beim Zusammenschneiden füllt er solche Lücken mit Bewegung aus der richtigen Einstellung statt mit einem Standbild. Das ruckelte bisher sichtbar. Wird dort gesungen oder gesprochen, bleibt alles im Takt.
- Gegenstände, die nur daliegen, behalten Namen und Platz in jedem Clip. Tische und Theken gelten nicht mehr als beweglich. Weniger falsche gelbe Hinweise beim Sitzen auf dem Tisch.
- Testbericht zur Piratenfolge: Körperteile sind keine Gegenstände, Richtung der Plätze wählbar, gehaltene Gegenstände behalten ihr Aussehen, Blickziel beim Sprechen, „Nahtlos“ mit Pika Flex über H3 Fused.
- Antwortet Ollama bei der Regie auf Deutsch, wird übersetzt statt weggelassen.
- Projekte löschen mit Rückfrage und Papierkorb.
- Export und Hochskalieren mit Vorschaufenster und Auswahl aus allen fertigen Videos.

## 2.3.1 (23.12.2026)

- „Bild bearbeiten“ in der Werkstatt und das Einsetzen von Gegenständen ins Ortsbild benutzen jetzt wirklich dein Bild. Bisher übersah Maestro die Vorlage und malte nur nach dem Text.
- Verläuft sich Ollama beim Konzept in einer Endlosantwort, versucht es der Assistent noch einmal und macht sonst mit dem Drehbuch weiter. Bisher brach das Planen nach mehreren Minuten ab.

## 2.3.0 (23.12.2026)

- Kurzfilme lassen sich nahtlos rendern. Jeder Clip beginnt mit dem letzten Bild des vorigen. Du wählst, ob der Assistent nach jedem Clip auf dich wartet oder alles durchlaufen lässt. Am Ende schneidet er den Film zusammen.
- Im fertigen nahtlosen Film lässt sich ein einzelner Clip neu drehen, auf Wunsch mit geändertem Prompt. Die anderen Clips bleiben.
- Stimmen angleichen: Im fertigen Kurzfilm bekommt jede Figur mit Stimmprobe in allen Clips dieselbe Stimme. Figuren ohne Stimmprobe kannst du eine Stimme in Worten geben.
- Die KI bereitet die Bewegungen aus deinem Drehbuch in Easy selbst vor und fragt nur bei Stellen nach, die sie nicht lesen konnte. Reihenfolge und Dialoge kommen direkt aus dem Drehbuch. Die ausführliche Liste bleibt in der Profi-Ansicht.
- Figuren erscheinen seltener doppelt. Der Prompt nennt pro Figur genau einen Auftritt. Wer am Anfang sitzt, sitzt schon im ersten Bild. Wer sich setzt oder geht, bleibt auch danach am richtigen Platz.
- Ortswechsel nach draußen: Verlassen alle Figuren ein Gebäude und geht es draußen weiter, beginnt dort ein eigener Clip. Ein Bild von außen ist nicht nötig. Bitte dafür „Nahtlos“ wählen.
- Positionen halten von Clip zu Clip: gleiche Bildseite, gleicher Platz hinter der Theke, getauschte Teile bleiben getauscht. In Schritt 6 kannst du links oder rechts wählen.
- Weitere Figuren aus dem Drehbuch ohne Bild stehen in Schritt 8 bei den Nebenfiguren. Dort legst du ihr Aussehen auf Deutsch fest.
- Ausrüstung, eigenen Ort, Positionen und Ortsplan kannst du auf Deutsch eintragen. Unter englischen Angaben im Ortsplan steht die deutsche Übersetzung.
- Der Konzept-Schritt zeigt in Easy nur noch eine kurze Zusammenfassung. Alle Felder stehen unter „Details ändern“. Ein übernommenes Konzept lässt sich wieder öffnen.
- Galerie und Bildauswahl haben Reiter für Videos, Personen, Orte, Gegenstände und Sonstiges. Neue Bilder werden vorsortiert und erscheinen ohne F5.
- In der Werkstatt lassen sich auch Ortsbilder bearbeiten, ohne dass eine fremde Figur hineingerät.
- Beim Rendern von Testclip, Film und Nachdreh erscheint ein Sperrfenster mit Laufzeit und Restzeit. Du kannst es ausblenden und den Render von Testclip oder Film dort abbrechen.
- Fester Datenordner: einmal in den Einstellungen einrichten, danach findet jede neue Version Projekte und Einstellungen von selbst.

## 2.2.2 (22.12.2026)

Kurze Dialogzeilen berücksichtigen die Projektsprache. Die Promptprüfung bietet eine Korrektur pro Sprachmarke an.

## 2.2.1 (21.12.2026)

- Im neuen Easy-Schritt 4 und in der Profi-Ansicht unter der Besetzung kannst du Ortsplan und feste Gegenstände vor der KI-Regie festlegen. Der Schritt ist optional.
- Übernimm Einträge aus einem gespeicherten Projekt oder lass Ollama Vorschläge aus Ortsbild oder Drehbuch machen. Deutsche Angaben kannst du vor der Planung ins Englische übersetzen.
- Die KI-Regie und die Konzeptplanung erhalten die Angaben. Der Assistent setzt sie auch ohne Ortsbild in die Clips ein. Nachträgliche Korrekturen findest du aufklappbar in der Promptprüfung.

## 2.2.0 (21.12.2026)

- Schritt 6 funktioniert ohne Ortsbild und ohne Ortsangabe. Prüfe die vorgeschlagenen Bildebenen oder wähle passende Elemente aus Drehbuch, Briefing und Ortssteckbrief. Die Besetzung gibt die Schreibweise vor.
- Easy zeigt die Konzeptübernahme nur unten. Der Renderbalken wechselt von Rot über Gelb zu Grün. Schätzungen sind gekennzeichnet. 100 % erscheint erst nach Abschluss.
- Zeitprognosen nutzen bei fehlenden direkten Treffern ähnliche Aufgaben anderer Projekte auf demselben Rechner. Die Messwerte bleiben lokal.
- In der Galerie kannst du Bilder den Gruppen Orte, Personen und Gegenstände zuordnen und danach filtern. Die Zuordnung bleibt im jeweiligen Browser gespeichert.

## 2.1.0 (20.12.2026)

- Dialogtests behalten die volle Länge. Test I setzt bei ortsfesten Dialogen die Kamera, Positionen und Barrieren einmal am Anfang. Prüfung und Nachdreh erhalten die Dialogtakte. Die Prüfung verfolgt das Anheben und Weitergeben auch ohne wiederholte Endzustände. Promptprüfung und Galerie zeigen geschätzte Tokens. Galerie und Ergebnis zeigen bei verfügbaren H3-Daten die Fassung je Zeitfenster und die Sprecherzuordnung.
- In Ergebnis und Galerie lässt sich der eingebettete Originalprompt einer Maestro-MP4 öffnen und kopieren.
- Drehbuch und Easy-Schritt 2 unterstützen eine Emotion pro Dialogzeile. Beispiel „Dino (empört): Klein? Ich bin ein T-Rex!“ Neutral entfernt die Klammer. Der Wortlaut und die berechnete Sprechzeit bleiben gleich.
- Die englische Regie verwendet das Pronomen der Figur. Kopieraufträge und Nachdreh übernehmen die Vorgaben. Bei unbekanntem Pronomen kann der Name die Zuordnung klären.
- Der Import externer KI-Antworten erkennt das erste JSON-Objekt, korrigiert typische Zeichenfehler und meldet abgeschnittene Antworten. Bei Fehlern erscheinen Zeile, Spalte und das erkennbare Feld.
- Unter Einstellungen kannst du „Externe KI-Chats anbieten“ einschalten. Easy plant Dialoge und Übergaben automatisch mit erreichbarem Ollama. Ohne Verbindung werden Chats angeboten. Profi behält alle Anbieter.

## 2.0.0 (20.12.2026)

- Bei Dialogen und Übergaben liefert der Planer englische Requisitennamen und Ortsangaben. Der Assistent setzt Shots, Zeitmarken, Sprecher, Übergaben und Endzustände aus dem Drehbuch zusammen.
- Die KI-Regie fragt nach fehlenden Startpositionen. In Schritt 6 wählst du Ortselement und Position mit englischer Vorschau. Requisiten lassen sich ohne Neuplanung umbenennen. Prüfe die Änderungen vor der Freigabe.
- Die Regie berücksichtigt Aktionen vor dem Sprechen und verankert feste Elemente wie Theken am Drehort. Bei Verkaufsfenstern fordert sie einen gleichbleibenden Blickwinkel an.
- Maestro kann die Stimme wählen. Eigene Stimmproben bleiben optional. Fehlerhafte Dateien und Audioverweise werden rot markiert. Neue Symbole kennzeichnen externe Chats.
- Die Werkstatt zeigt Fehler direkt bei der Stimm- oder Bildbeschreibung an. Beim Prüfen und Erzeugen sind Eingaben gesperrt. Die Anzeige zeigt die Laufzeit und lernt jetzt auch die Dauer der Stimmerzeugung.

Echte 3D-Render mit Bernd und Dino bestätigten die Übergabe von Becher und Lebkuchenherz. Beim letzten Test mit zwei Stimmproben blieb Bernd im Stand. Hütte, Bildausschnitt und Zeitpunkt der Übergabe wichen leicht ab. Die automatischen Tests verwenden simulierte Antworten von Maestro und Ollama.

## 1.46.3 (20.12.2026)

- Vor dem Kopieren erklärt ein Hinweis, welche Teile der Dialogshots der Assistent selbst baut. Für die Planung reicht dann auch lokales Ollama. Details stehen in DIALOGPLANUNG.md.
- Stumme Folgehandlungen bekommen einen Teil der freien Clipzeit. Bei Tom und Mallemaus beginnt Shot 2 früher. Beide werden beim Lachen namentlich genannt. Im ersten Endzustand stehen bei eindeutiger Zuordnung auch die leeren Hände der zweiten Figur.

## 1.46.2 (20.12.2026)

- Die externen Aufträge für Figurenbild, Ortsbild und Ortsplan nennen je nach Projekt „short film“ oder „music video“. Das gilt für Claude, Gemini und ChatGPT.
- Die Übergabedatei zeigt den Vergleich von Auftrag 05 mit getrennten Tabellenzeilen und erklärt, wie der Assistent die Geräuschkulisse auswählt.

## 1.46.1 (19.12.2026)

- Kürzere externe Aufträge für Claude, Gemini und ChatGPT. Die Konzeptplanung trennt Musikvideo und Kurzfilm, berücksichtigt das Bildformat und verwendet eine einheitliche Schreibweise für Requisiten. Der Tonvorschlag richtet sich nach dem Ort.
- Die KI-Regie prüft Größe und Reichweite bei Übergaben über Möbel. Die Besetzung und Darstellerbibliothek speichern Pronomen für Regie, Konzept und Nachdreh. Mikrofonregeln erscheinen in externen Aufträgen nur bei Gesang oder Mikrofonbezug.
- Nebenfiguren bekommen den richtigen Projekttyp. Beim Laden eines wartenden Projekts mit vorhandenem Kontext werden die Kopieraufträge aktualisiert.

## 1.46.0 (19.12.2026)

- Dialoge beginnen standardmäßig im Hüftausschnitt mit Blick zueinander. Positionen, Pronomen pro Figur, die Übergabe der Zuckerstange und stumme Folgehandlungen bleiben im Tom/Mallemaus-Test erhalten. Ein eigener stummer Shot ist bei passender Drehbuchszene zulässig.
- Unter Promptprüfung → Requisite ohne Neuplanung umbenennen kannst du den englischen Namen ändern. Die Änderung schont Dialoge und eigene Korrekturen und erfordert eine neue Prüfung und Freigabe.
- Die Tonkulisse berücksichtigt Ort und Musikwunsch. Hinweise warnen vor möglichen Figurenbögen und Niederschlag in Innenräumen. Die deutsche Lesehilfe zeigt Zuckerstange.

## 1.45.0 (19.12.2026)

- Die Arbeitsanzeige lernt aus erfolgreichen Durchläufen auf diesem PC. Bildanalyse, KI-Regie, Konzept, Prompts, Übersetzung und Prüfung zeigen eine geschätzte Restzeit. Bei der lokalen Bildanalyse erscheint die aktuelle Bildnummer.
- Testclip, Video und Bildgenerierung verwenden eigene Vergleichswerte nach Modell, Hardware und Auflösung. Gemeldete Restzeiten von Maestro haben Vorrang. Beim lokalen Ollama unterscheiden wir geladene Modelle und Kaltstarts sowie CPU, GPU und Mischbetrieb, soweit erkennbar.
- Unter Einstellungen → Gelernte Zeiten kannst du die Statistik ansehen und nach Bestätigung zurücksetzen. Die Lernphase dauert bis zur ersten passenden Messung. Ab vier Werten gibt es einen Erfahrungswert und ab zehn eine typische Zeitspanne. Messwerte bleiben bei Updates lokal erhalten.

## 1.44.0 (19.12.2026)

- Dialoge und Übergaben im Drehbuch aktivieren automatisch eine kompakte Regie. Jede Dialogzeile erhält einen Shot mit Zeitmarke ab 00:00.000, Sprecherregel und Endzustand. Stumme Übergaben bleiben im Ablauf. Reine Musikvideos behalten die freie Kamera.
- Bernd und Dino sowie Tom und Mallemaus dienen als Prüffälle für Startposition, einheitliche englische Requisitennamen und sichtbare Übergaben. Die Prüfung akzeptiert ältere Prompts ohne erste Zeitmarke.
- Vor Testclip und Freigabe zeigen Easy und Profi mögliche Abweichungen zwischen Bild-Look und Referenzen. Hinweise stammen aus der optionalen lokalen Bildanalyse, dem Steckbrief, der Beschreibung oder dem Dateinamen. Unklare Bilder werden gekennzeichnet.

## 1.43.1 (19.12.2026)

- Easy und Profi zeigen bei der Bildanalyse, KI-Regie, Konzeptplanung, Prompterstellung und Prüfung vor dem Rendern den Arbeitsschritt und die verstrichene Zeit. Bei Hintergrundaufgaben erscheint die letzte Meldung.
- Während der Vorbereitung sind Eingaben im Assistenten gesperrt. Die Anzeige schließt nach Abschluss oder Fehler automatisch. Externe Chat-Antworten, Freigabe und laufende Render bleiben bedienbar.

## 1.43.0 (19.12.2026)

- Werkstatt → Maestro-Funktionen → Funktionen prüfen zeigt die Empfehlung und, wenn verfügbar, eine Alternative für Bilderzeugung und Bildbearbeitung. Die Auswahl berücksichtigt die erkannte Grafikkarte, VRAM, RAM und Maestros aktuelles Angebot. Installierte Modelle der jeweiligen Stufe werden bevorzugt.
- NVFP4 und Nunchaku FP4 sind RTX-50-Karten vorbehalten. Unter 32 GB RAM kommen bei großen Modellen nur INT4 oder GGUF Q4 infrage. Gesperrte, experimentelle und nicht freigegebene Varianten bleiben ohne Stern.
- Nur FLUX.2 Klein 9B auf der gemeldeten RTX 4060 mit 8 GB VRAM und 32 GB RAM gilt als getestet. Alle weiteren Empfehlungen sind Startwerte. Es gibt keinen automatischen Download oder Modellwechsel.

## 1.42.1 (19.12.2026)

- Easy Schritt 6 und Profi bieten bei externen Konzeptaufträgen Claude, Gemini und ChatGPT direkt zur Auswahl. Beim Wechsel bleiben eingefügte Antworten je Anbieter bis zum Verlassen des Auftrags erhalten. Der Austausch läuft weiterhin über Kopieren und Einfügen.
- Der Kurzfilmplaner baut Shot-Marken, Dialoge, Mundregeln und Endzustände aus dem Drehbuch. Erkannte Positionen und Übergaben werden fortgeschrieben. Bei roten Kontinuitätsfehlern wird ein neu erzeugter Entwurf ohne die freien KI-Beschreibungen erneut geprüft. Verbleibende rote Fehler sperren die Freigabe.
- Neue Gegenstände im Konzept mit einem festen englischen Namen angeben, zum Beispiel „Zuckerstange = a single red-and-white striped candy cane: Tisch → Tom → Mallemaus“. Sichtbare Handlungen im Drehbuch bestimmen den Besitzer. Die Erkennung nutzt Textmuster. Bitte mehrdeutige Aktionen und alle Übergaben im Testclip kontrollieren.
- Der Szenenbaukasten meldet klare Widersprüche zu Tageszeit, Wetter, Licht und Bildstil vor der Planung. Feste Steckbriefe bleiben erhalten. Die deutsche Anzeige vereinheitlicht erkannte Requisitennamen.

## 1.42.0 (19.12.2026)

- Der optionale Szenenbaukasten steht in Easy bei Schritt 4 „Stil & Technik“ und in Profi im Projekt. Wähle Tageszeit, Licht, Wetter, Kamerabewegung, Bildausschnitt, Perspektive, Übergang, Stimmung, Bewegung der Figuren, Geräusche und Positionen. Eigene Angaben und „KI entscheidet“ sind in jedem Bereich möglich.
- Die Vorschau zeigt Vorgaben für das gesamte Video. Bei Kurzfilmen kannst du einzelne Szenen auswählen und mit „Wie Video“ wieder die allgemeinen Vorgaben verwenden. Nach Änderungen am Szenentext bitte die Zuordnung erneut prüfen. Übergänge sind Regievorgaben. Der Schnitt bleibt beim Export einstellbar.
- Vorschläge aus Drehbuch, Briefing, Stil, Steckbriefen und vorhandenen lokalen Bildanalysen zeigen ihre Quelle. Nur ausgewählte Angaben werden gespeichert. Die KI-Regie, die Kopieraufträge und der Planer erhalten diese Vorgaben. Die KI-Regie soll nur offene Punkte und Konflikte nachfragen. Änderungen erfordern eine neue Prüfung vor dem Rendern.

## 1.41.1 (19.12.2026)

- Die Promptprüfung zeigt Figuren, Requisiten und die Endzustände pro Shot in Easy und Profi. Bei eindeutiger Dialogzuordnung erscheint der erwartete Besitzer aus dem Drehbuch. Die deutsche Ansicht nutzt die vorhandene Übersetzung und zeigt das englische Original auf Wunsch.
- Ein klarer Widerspruch bei der Becherart, dem Besitzer oder leeren Händen blockiert die Freigabe. Unklare Übergaben, fehlende Endzustände, zusätzliche Möbel und mögliche weitere Gegenstände erscheinen als Hinweise. Das sind Textvergleiche für häufige Formulierungen. Bitte den Verlauf vor dem Rendern prüfen.
- „Kein Mikro“ lässt die Hände frei für Requisiten. Bei neu geplanten Kurzfilmen mit einem einzigen Becher wird die Bezeichnung vereinheitlicht. Zusätzliche reine Kamerafahrten werden reduziert. Beim Kürzen erhält Ollama nur freie Textabschnitte. Dialog, Zeitmarken und Endzustände bleiben geschützt.
- Bestehende Projekte zuerst duplizieren. Für die neuen Regieanweisungen die Prompts neu erstellen. Änderungen am Text erneut prüfen lassen und ausdrücklich freigeben.

## 1.41.0 (19.12.2026)

- KI-Regie in Easy und Profi mit Ollama oder über die Kopierfunktion für Claude, Gemini und ChatGPT. Die Prüfung umfasst Handlungslogik, Körpermerkmale, Größenverhältnisse, Requisiten, Dialog, Ton, Zeit und Referenzen. Bilder im externen Chat selbst anhängen.
- Die Kameraübersicht zeigt Einstellung, Bewegung, Begründung und Endzustand pro Shot. Im Drehbuch erhält jede Dialogzeile einen Shot. Die Sprechzeit wird mit 2,8 Wörtern pro Sekunde geschätzt. Unter 0,8 Sekunden Restzeit je Shot erscheint ein Hinweis.
- Rückfragen einzeln beantworten oder eigene Antwort eingeben. „Antworten in den Entwurf einarbeiten“ wählen und prüfen. Für eine neue Analyse mit den Antworten erneut analysieren oder einen neuen Auftrag kopieren. Erst „Briefing durch diesen Vorschlag ersetzen“ übernimmt Entwurf und Filmlänge. Anschließend speichern und neu planen. Kein automatischer Renderstart.
- Bereits übernommene Drehbuchkopien am Anfang des Briefings und alte automatische Kameravorschläge werden beim nächsten Auftrag herausgefiltert. Antworten aus 1.40.2 bleiben lesbar.

## 1.40.2 (19.12.2026)

- Im Kurzfilm erhält jede Dialogzeile einen eigenen Shot mit Endzustand. Die Regie trennt die Handlung vor und nach der Rede. Kurze Geräuschkulisse ohne ungefragte Musik oder Gläserklirren.
- Das Konzept zeigt die Positionen der Requisiten im Verlauf. Verneinte Mikrofone und die Hochformatregel lösen keine falschen Hinweise auf Gegenstände oder Gruppen mehr aus.
- Unter Projekt duplizieren einen neuen Namen eingeben. Die Kopie behält Eingaben, Besetzung, Konzept und Prompts und verweist auf dieselben Medien. Bei geänderten Eingaben zuerst neu planen. Für einen reinen Look-Wechsel unter Stil & Technik „Nur Bild-Look ändern“ wählen. Danach Änderungen prüfen lassen und neu freigeben.
- Bei realistischem Look weist der Assistent auf Comic- oder 3D-Merkmale in Dateinamen und Beschreibungen hin. Die Renderbestätigung ist größer. Der Director von Maestro 4.6.0 nutzt den Zufallsseed −1.
- Einzelne deutsche Wörter wie Becher und stolz werden in englischen Regieanweisungen ersetzt. Wortgenaue Markierungen und ein zweiter Versuch bei fehlender deutscher Anzeigeübersetzung helfen bei der Prüfung.
- KI-Regie mit Claude, Gemini oder ChatGPT per Kopieren. Anbieter wählen, Auftrag kopieren, Bilder selbst im Chat anhängen und JSON-Antwort einfügen. ChatGPT steht auch in den weiteren Kopierfunktionen bereit. Die lokale Bildanalyse versucht ungültiges JSON erneut und zeigt bei erneutem Fehler die ganze Modellantwort.

## 1.40.1 (19.12.2026)

- Ein Bildprompt wird nur angefordert, angezeigt und geprüft, wenn der Maestro-Workflow ihn verlangt. Figurenbilder bleiben zugeordnet.
- Die Sprachprüfung schützt Dialoge, übersetzt Glühwein in Regieanweisungen und wiederholt fehlgeschlagene Übersetzungen gezielt. Problemstellen werden rot markiert.
- Klare Hinweise bei gesperrter Freigabe. „Cheerful“ gilt nicht mehr als Stimme. Clipkarten erkennen häufige Requisiten und melden einen fehlenden Endzustand im letzten Shot.

## 1.40.0 (19.12.2026)

- Profi hat vier frei anwählbare Schritte. Prompts und Testclip haben eine eigene Seite vor der Freigabe. Aufklappbare Clipkarten zeigen den englischen Prompt, die Übersetzung, Dialoge und Hinweise zum Übergang. Der Textvergleich erkennt keine Bildfehler.

## 1.39.0 (19.12.2026)

- Easy führt durch zehn Schritte. Songabschnitte, Stil und Technik sind direkt erreichbar. Der Testclip ist optional.

## 1.38.1 (19.12.2026)

- Änderungen an Projekt, Prompts und Testauswahl machen alte Freigaben ungültig. Kurzfilme akzeptieren 5 bis 300 ganze Sekunden.

## 1.38.0 (19.12.2026)

- Sprachprüfung für Video- und Bildprompts vor der Freigabe. Ollama übersetzt erkannte deutsche Regieanweisungen ins Englische. Bleiben sie deutsch, muss der Prompt erneut geprüft werden.
- Neben dem englischen Prompt steht die deutsche Übersetzung des gesamten Textes. Bei fehlender Übersetzung erscheint ein Hinweis. Änderungen erfordern eine neue Prüfung.
- Kurzfilm → Dialogsprache. Automatisch je Zeile, Deutsch oder Englisch, unabhängig von der Oberfläche. Unklare oder widersprüchliche Sprachmarken werden gemeldet. Die gesprochenen Worte bleiben unverändert.

## 1.37.0 (18.12.2026)

- Online-Update mit bis zu drei Abrufversuchen bei Verbindungsabbrüchen und unvollständigen Downloads.
- Unbekannte Sprecher im Drehbuch erkennen und per Auswahl gezielt ersetzen.
- Dialogprüfung pro Clip für Wortlaut, Reihenfolge, Wiederholungen und Sprecher im H3-Prompt.
- Hinweis „Konzept noch nicht übernommen“ vor der Freigabe.
- Eigener Hinweis für sprechende Figuren ohne Referenzbild.
- Werkstatt → Bild erzeugen. Beschreibung und Name eingeben, Prompt und Übersetzung prüfen, dann mit OK starten. Nach Änderungen erneut prüfen.

[Prüfliste](PRUEFLISTE.md)

## 1.36.1 (18.12.2026)

- Kurzfilm mit Drehbuch. Die KI-Regie übernimmt die Szenen wortgetreu und ergänzt Kameravorschläge. Sprecher ohne Bild werden auch ohne Anführungszeichen erkannt, wenn ihr Name in der zugehörigen Szene steht. Fehlende Bilder werden angezeigt. Der Prompt ordnet Mundbewegungen dem jeweiligen Sprecher zu.

## 1.36.0 (17.12.2026)

- KI-Regie in Easy und Profi. Songtext, Stil und erkannte Abschnitte lokal auswerten, optional Bilder untersuchen, Rückfragen beantworten und den bearbeiteten Vorschlag ins Briefing übernehmen. Kein automatischer Renderstart.

## 1.35.3 (17.12.2026)

- Eigener Update-Cache für PapaDerNerd/Maestro-Assistent-AI. Die App akzeptiert nur den exakten Downloadpfad zum gemeldeten Release und prüft SHA-256 sowie die ZIP-Version.
- Fehlende Releases werden gesondert angezeigt. Bei erneuter Prüfung wird ein alter Downloadknopf ausgeblendet. Testszenen sperren ebenfalls die Installation.

## 1.35.2 (17.12.2026)

- Python 3.10 und 3.11 können die Steckbriefregeln laden.
- Beim Update den Zielpfad und den Basisordner vor dem Vergleich auflösen.
- Vor der FFmpeg-Prüfung beim Export zuerst nach dem fertigen Video suchen.

## 1.35.1 (17.12.2026) · Maestro Assistent AI

- Fortsetzung des Web-Assistenten 1.35.0 unter eigenem Namen, lokalem Port 8766 und eigener Updatequelle. Automatische Updateprüfung anfangs aus.
- Client-ID verdeckt eingeben oder beim Einfügen aus dem Local-MCP-Befehl übernehmen. Ungespeicherte Einstellungen vor dem Verbindungstest erkennen.
- FFmpeg erhält bei verketteten Überblendungen eine feste Bildrate.

## 1.35.0 (16.12.2026)

- 🔧 Neuer Knopf „Alle Clips automatisch korrigieren“ in der Shotliste: geht alle Clips der Reihe nach durch, zeigt, was geändert wurde, und lässt sich komplett rückgängig machen. Übernommen wird erst mit „Änderungen prüfen lassen“
- Personen ohne Namen („the crowds“, „people“, „guests“ …) werden automatisch ersetzt: durch die Gruppen-Nebenfigur des Projekts (z. B. „the Market Friends“) oder, ohne Gruppe, „through the crowds“ → „through the softly out-of-focus surroundings“. Verneinungen („no other people“) und Dialoge bleiben unberührt
- „the two“, „the couple“ … werden jetzt auch durch Nebenfiguren ersetzt (z. B. „Dino and the Verkäufer“), nicht nur durch Figuren mit Referenzbild
- Zu viele Sätze: doppelte Sätze im Clip und wortgleich aus dem vorigen Clip übernommene Sätze fliegen raus; ist der Clip danach noch zu voll, kürzt Ollama ihn auf höchstens zwei Handlungsmomente. Shot-Marken, feste Sätze (Aussehen, Ort, Stil, Endzustand) und Dialoge bleiben wortgleich – sonst wird die Kürzung verworfen
- Beim Prüfen korrigiert der Assistent Personen ohne Namen, Paare und doppelte Sätze gleich selbst (ohne KI) und meldet es im Protokoll
- Fehlwarnungen behoben: der eigene Hochformat-Satz („…people stand upright…“) löste „Nebenfigur ohne Aussehen“ aus; „his eyes reflecting the warm light“ galt als Spiegelbild – jetzt nur noch echte Spiegel, Fenster, Glas oder Wasser

## 1.34.0 (16.12.2026)

- 📥 Bilder & Songs importieren: Knopf unter der Bildauswahl (Easy-Modus „Figuren & Ort“ und Profi-Ansicht) und „📥 Song importieren“ neben der Song-Auswahl – oder Dateien einfach auf die Bilder ziehen. Sie werden in den Medienordner unter „Import“ kopiert, die Originale bleiben, wo sie sind
- Beim Import wird nichts überschrieben (gleicher Name → „_2“), nur Bilder (png, jpg, webp, bis 50 MB) und Songs (mp3, wav, flac, m4a, ogg, bis 300 MB); neue Bilder sind in der Auswahl mit 🆕 markiert
- 🔎 Update direkt von GitHub (Einstellungen → Aktualisieren): zeigt Version, Datum und Änderungen des neuesten Releases; erst nach deinem Klick wird update-X.Y.Z.zip geladen
- Sicherheit beim Online-Update: nur aus PapaDerNerd/Maestro-Assistent-AI, SHA-256 der Datei muss zur Prüfsumme auf GitHub passen, die Version im ZIP zum Release – sonst wird nichts eingespielt. Danach wie gewohnt: Sicherung, einspielen, Neustart; während eines Renders gesperrt
- Beim Start schaut der Assistent höchstens einmal am Tag still nach einem neuen Release und zeigt oben einen Hinweis (abschaltbar). Eingespielt wird nie automatisch; der ZIP-Upload von Hand bleibt

## 1.33.0 (16.12.2026)

- 🎨 Stil-Auswahl beim Anlegen (Easy-Modus Schritt „Idee“ und Profi-Ansicht unter dem Briefing), für Musikvideo und Kurzfilm: Genre & Stimmung bis zu drei antippen (💛 Romantisch · 🚀 Sci-Fi · 🤠 Western · 💥 Action · 😂 Komödie · 👻 Horror · 🧙 Fantasy · 🕵️ Krimi) und einen Bild-Look (📷 Realistisch · 🌸 Anime · 🎬 3D-Animation · 📼 Retro). Ohne Auswahl bleibt der bisherige Standard-Look
- Der Stil steht als fester englischer Satz „Style (identical in every clip): …“ wortgleich in Shot 1 jedes Clips – auch beim Nachdreh und Testclip. Er beschreibt nur Stimmung, Farbgebung und Kamera; fester Ort, Tageszeit und Gegenstände bleiben unberührt
- Briefing-Vorschlag, Regie-Konzept und Prompt-Planer (Ollama, Claude, Gemini) bekommen den Stil als Vorgabe
- Prompt-Check: neue Warnung „Stil“, wenn der Text einem gewählten Bild-Look widerspricht (z. B. „photorealistic“ bei Anime) – 🔧 streicht die Angabe; beim Prüfen räumt der Assistent solche Stellen automatisch weg und meldet es
- Freigabe-Zusammenfassung und Technik-Tabelle zeigen den gewählten Stil; er wird mit dem Projekt gespeichert

## 1.32.0 (14.12.2026)

- 🩺 Einrichtungs-Check (Einstellungen, ganz oben): Maestro-Ordner, Verbindung und Client-ID, Grafikkarte und Grafikspeicher, Ollama mit Sprach- und Bildmodell, ffmpeg, Whisper, Ordner und freier Speicher – je Punkt grün/gelb/rot mit einem Knopf zur Lösung (Feld öffnen, Modell laden, Grafikspeicher übernehmen, Verbindung testen). Ein laufender Render wird dabei nicht gestört
- Beim Start prüft der Assistent still; fehlt etwas Wichtiges, erscheint oben ein rotes Band mit Sprung zum Check. Die Anzeige „Maestro verbunden · Ollama bereit“ oben rechts stimmt jetzt gleich nach dem Start
- Tabelle der festen Gegenstände: Aussehen bekommt mehr Platz, die Knöpfe stehen untereinander – auch in schmalen Fenstern lesbar
- 📋 Diagnosebericht zum Kopieren: Versionen, Hardware, Check-Ergebnis, Einstellungen und die letzten Fehler – ohne Client-ID, ohne private Pfade (nur Dateinamen) und ohne Schlüssel
- GitHub: automatische Tests bei jedem Push unter Windows (Python 3.10 und 3.12), LICENSE-Datei, README aktualisiert (Maestro 4.5/4.6, über 120 Tests, Ortsplan, feste Gegenstände, Einrichtungs-Check), SHA-256-Prüfsumme im Release-Text

## 1.31.0 (14.12.2026)

- Sicherheit: Der Assistent nimmt Aktionen nur noch von seiner eigenen Seite an – zufälliges Token pro Start, Prüfung von Host und Herkunft. Vorher hätte eine fremde Webseite im selben Browser Aktionen auslösen oder sogar ein Update einspielen können
- Update nur noch nach der Rückfrage in Einstellungen → Update einspielen
- Standard-Farbschema: zehn Farben verwiesen auf sich selbst und waren dadurch ungültig (Eingabefelder, Hinweisfarben, Leiste) – jetzt mit echten Werten
- Freigabe-Seite: oben eine verständliche Zusammenfassung (Auflösung, Clips, Videolänge, Renderzeit, Grafikspeicher, Modell, Besonderheiten); die Maestro-Technik ist darunter aufklappbar
- Renderzeit über eine Stunde als „ca. 6 Std. 38 Min.“ statt „398 Minuten“
- Bedienung: sichtbarer Tastatur-Fokus, Bild-Knöpfe auch per Tastatur und auf Touch-Geräten, größere Klickflächen, Statusmeldungen für Screenreader, Einstellung „Weniger Bewegung“
- Sicheres Speichern: Projekt, Einstellungen, Zeiten und Benchmark werden erst in eine temporäre Datei geschrieben und dann ersetzt; die vorige Fassung bleibt als .bak und wird bei einer beschädigten Datei automatisch gelesen

## 1.30.2 (13.12.2026)

- Feste Gegenstände für jedes Lied: Der Vorschlag nimmt jetzt jeden Gegenstand, den die Prompts mit „a single …“ beschreiben (Auto, Sofa, Laterne, Brunnen …), wenn er in mindestens zwei Clips vorkommt oder eine genaue Lage hat – nicht mehr nur Statuen und Bäume. Requisiten in der Hand (Becher, Mikro, Handy) und Kleidung bleiben außen vor, sie wandern mit
- Ein Vorschlag, der schon unter anderem Namen angelegt ist („the fir tree“ = „the small fir tree“), kommt nicht doppelt dazu
- Warnung „steht mal links, mal rechts“ prüft auch alle festen Gegenstände

## 1.30.1 (13.12.2026)

- Vorschlag fester Gegenstände: nimmt die häufigste Beschreibung statt der längsten und schneidet bei Bäumen, Brunnen und Karussells angehängte Orts- und Aufzählungsteile ab („… with golden baubles on its counter and the Santa statue“ → „… with golden baubles“)

## 1.30.0 (13.12.2026)

- 🗺 Fester Ortsplan (Seite 2): große feste Elemente des Ortes mit ihrem Platz im Bild („the carousel to the left of the stall, in the left background“) – wortgleich in jedem Clip, jedes Element genau einmal (Einer geht noch: Karussell in 10 Clips auf der falschen Seite, mal ein, mal zwei Bäume)
- Ortsplan-Vorschlag aus dem Ortsbild: lokal mit einem Ollama-Bildmodell (z. B. qwen3-vl:8b-instruct) oder über Claude/Gemini zum Kopieren
- Beim Prüfen werden widersprechende Seiten im Handlungstext an den Ortsplan angeglichen („carousel in the right background“ → „left“); neue Prüfung „Widerspruch zum Ortsplan“ (rot)
- Ohne Ortsplan: Warnung, wenn ein Element mal links, mal rechts steht; nach einem Wechsel des Ortsbilds Hinweis, den Ortsplan zu prüfen
- Feste Gegenstände: Vorschlag jetzt auch für Bäume, Brunnen und Karussells („the small fir tree … at the right end of the counter“); neue Vorschläge kommen zu bestehenden dazu, entfernte bleiben weg
- Nebenfiguren mit Requisiten: Vorschläge (Ollama/Claude/Gemini) geben Gruppen passende Dinge in die Hand („each holding a plain brown ceramic mug of mulled wine“); neue Prüfung „Requisit wie das der Hauptfigur“
- Planung (Ollama/Claude): Regeln für Ortsplan-Seiten und Nebenfiguren, die tun, was die Szene nahelegt

## 1.29.1 (13.12.2026)

- 🏞 Ins Ortsbild: Der Prompt beschreibt jetzt das ganze Zielbild (Ort-Steckbrief + Gegenstand) – „Edit this photo: add …“ hatte bei Maestros Bildmodell eine ganz neue Tagesszene ergeben
- Erzeugte Bilder heißen „Santa statue - Ortsname“ (vorher wurde der Zusatz bei langen Ortsnamen abgeschnitten)
- Nach einem neuen Orts- oder Gegenstandsbild holt „Änderungen prüfen lassen“ den Maestro-Kontext neu, damit das neue Bild sicher als Referenz ankommt
- Eine einzelne Nebenfigur („Jonas = one of the Market Friends: a man …“) wird nicht mehr wie eine Gruppe in den unscharfen Hintergrund gesetzt

## 1.29.0 (13.12.2026)

- Feste Gegenstände (Seite 2): Statuen und Figuren bekommen Aussehen, genaue Lage und feste Haltung („facing the camera, both carved arms resting straight down at its sides“) – wortgleich in jedem Clip, in dem sie vorkommen. Beim Prüfen schlägt der Assistent sie aus den Prompts vor (Einer geht noch: Weihnachtsmann wechselte Seite und Armhaltung)
- Ein fester Gegenstand wird pro Shot nur noch einmal beschrieben: Im Handlungstext steht nur der kurze Name („the Santa statue“), ungenaue Lagen dahinter („at its corner“) fallen weg (Clip 5 hatte zwei Weihnachtsmänner)
- Neue Prompt-Prüfung „Partner ohne Namen“: Arm in Arm, Umarmung oder Tanz mit „one Market Friend“/„a guest“ – im nächsten Clip erfindet H3 eine andere Person. Rot, wenn die Berührung in den nächsten Clip übergeht
- Neue Prompt-Prüfungen „Ungenaue Lage“ („at its corner“, „nearby“ bei Statuen/Figuren) und „Gegenstand doppelt vorgestellt“
- Neue Bildrolle „Gegenstand“: Das Bild geht als Objekt-Referenz an Maestro (H3 behält Form, Farben und Details) – in der Besetzung oder als Bild eines festen Gegenstands
- 📷 Bild erzeugen: Referenzbild eines Gegenstands über Maestro (image.generate); 🏞 Ins Ortsbild: Gegenstand an seiner Stelle in eine Kopie des Ortsbilds einsetzen (image.edit) und als Ortsbild übernehmen. Erst nach „OK, Bild erzeugen“, nie während eines Renders
- Planung (Ollama und Claude): Regeln für feste Gegenstände (einmal vorstellen, genaue Lage) und Berührungen nur mit benannten Personen
- Anzeige beim Rendern: Bricht die Verbindung kurz ab, steht dort ein Hinweis auf F5 statt einer hängenden „⏳“-Meldung; nach dem Neuprüfen wird der Start-Knopf sofort neu bewertet

## 1.28.1 (12.12.2026)

- Neu geprüfter Plan bleibt „wartet auf Freigabe“: Vorher setzte die Abfrage des alten, fertigen Renders das Projekt nach einem Neustart wieder auf „fertig“, sodass ein neuer Komplett-Render nicht gestartet werden konnte
- Prompt-Prüfung „Outfit“: Kleidung einer Statue/Figur („red painted coat“) gilt nicht mehr als Kleidung der Hauptfigur

## 1.28.0 (12.12.2026)

- Gruppen werden jetzt positiv inszeniert („spread out in small clusters of two or three at different depths, chatting with each other, turned partly away from the camera“) – „never in a line“ hatte H3 als Reihe gelesen
- Prompt-Prüfung „Verneinung“ erkennt auch „never in a line“ und „not looking at the camera“
- Feste Möbel: Ein Stehtisch bekommt in jedem Clip dieselbe Form („one round high wooden table on a single central post“); neue Prüfungen „Tisch ohne Form“ und „Mehrzahl im Ortstext“
- Neue Prüfungen für Statuen/Figuren: ohne Gesicht und Farben (H3 erfindet sie jedes Mal neu) und ohne feste Bildseite (rutscht im Bild herum)
- Tageszeit fest: Nennt die Ortsbeschreibung Nacht, Abend, Sonnenuntergang oder Tag, steht in jedem Clip z. B. „it is night in every shot and the sky stays dark“ (gegen Lichtsprünge)
- Planung (Ollama und Claude): Regeln für positive Gruppen, feste Möbelform, festes Aussehen und Bildseite von Statuen sowie gleiche Tageszeit

## 1.27.6 (12.12.2026)

- Prompt-Prüfung „Verneinte Person“: „not a person“, „no people“ u. Ä. rufen bei H3 oft erst eine Person herbei – Hinweis, positiv zu beschreiben
- Prompt-Prüfung „Lebensgroße Figur“: Weihnachtsmann-, Schaufenster- oder Engelsfiguren ohne Material/Sockel werden leicht zu echten Menschen und verdoppeln sich – Hinweis auf „carved wooden statue on a round wooden base“
- Prompt-Prüfung „Seite aus Sicht der Figur“: „the statue on his right“ ist bei Blick zur Kamera die linke Bildseite – Hinweis auf „on the right side of the frame“
- Gruppen (Gäste, Freunde …) bekommen automatisch „they stand loosely in small groups, never in a line, and do not look at the camera“
- Nachdreh: Lippensync-Satz auch beim Neudrehen einzelner Clips
- Beim Prüfen eine Warnung, wenn in einem Clip die Ortsbeschreibung fehlt

## 1.27.5 (12.12.2026)

- Nebenfiguren mit Artikel im Namen („the Market Friends“) werden auch gefunden, wenn der Prompt „the blurred Market Friends“ schreibt – vorher fehlte in solchen Clips ihr festes Aussehen (Einer geht noch: Clip 7 und 20)

## 1.27.4 (12.12.2026)

- Neues Rendern nach einem Abbruch oder einem verwaisten Auftrag: Der neue Auftrag wird wieder normal verfolgt (vorher blieb die Markierung „frühere Maestro-Verbindung“ hängen)

## 1.27.3 (12.12.2026)

- Lippensync: Clips, in denen laut Whisper gesungen wird, deren Prompt den Sänger aber nicht singen lässt, bekommen beim Prüfen „Lip-sync: Michael sings the words heard in this part …“ (vorher fehlte der Lippensync z. B. in Clip 2 von „Einer geht noch“)
- Nebenfiguren: Neben 🤖 Ollama gibt es jetzt ✨ Claude und ✨ Gemini (kostenlos per Kopieren) für das Aussehen
- Nebenfiguren: Gruppen bekommen abwechslungsreiche, zum Ort passende Kleidung je Person statt alle Pullover und Jeans
- Einzelstücke: Auch Figuren, Statuen und Schneemänner („the single … Santa Claus figure“) bekommen „exactly one … in the whole scene“ – gegen einen zweiten Weihnachtsmann

## 1.27.2 (12.12.2026)

- Update wird abgelehnt, solange Maestro für das geladene Projekt rendert: Der Neustart beendet die Maestro-Sitzung, danach darf der Assistent den laufenden Auftrag nicht mehr verfolgen oder abbrechen (Maestro bindet Aufträge an die Sitzung)

## 1.27.1 (12.12.2026)

- Neuer Knopf „⏹ Rendern abbrechen“ im Reiter „Live“, solange gerendert wird (mit Rückfrage). Der Assistent stoppt den Auftrag in Maestro über Agent Access; fertige Clips bleiben erhalten. Danach kann man den Plan ändern (z. B. Gäste), neu prüfen lassen und neu rendern

## 1.27.0 (12.12.2026)

- Fluss zwischen den Clips: Die Übergabe am Anfang jedes Clips nennt jetzt auch den Bildausschnitt, auf dem der vorige Clip endete („the previous clip ended on a close-up“)
- Prompt-Prüfung „Fluss“: gelbe Warnung, wenn der Ausschnitt ohne gewollten Schnitt springt (z. B. Totale → Nahaufnahme) oder eine Bewegung abreißt (voriger Clip endet im Gehen, dieser beginnt im Stand). Gewollte Schnitte beginnen Shot 1 mit „Cut:“
- Planung (Ollama und Claude): Regel „FLOW“ – die Clips sind eine durchgehende Aufnahme, Shot 1 beginnt im Ausschnitt und in der Kamerarichtung des vorigen Endes, unfertige Bewegungen laufen weiter, neue Totalen nur beim Wechsel des Liedabschnitts

## 1.26.4 (12.12.2026)

- Ort im Prompt: Heißt der Ort im Konzept „Weihnachtsmarkt (fest)“ und das Ortsbild „Weihnachtsmarkt“, ist das jetzt derselbe Ort. Vorher fehlte die Ortsbeschreibung in allen Clips, weil der Prompt den Ort nicht beim Namen nannte – jetzt kommt sie aus dem Ortsbild
- Ort-Übersetzung: Bleibt Ollamas „Übersetzung“ deutsch, wird sie nicht mehr übernommen (H3 versteht nur Englisch)
- Einzelstücke: Bei Bäumen bleibt die volle Beschreibung („exactly one small decorated fir tree“), damit ein großer Christbaum daneben erlaubt bleibt; „in the whole scene“ statt „in the whole room“ (passt auch draußen)
- Prompt-Prüfung: keine Fehlalarme mehr bei „at the left end of the table“, „on his left“ (beschreibt einen anderen) und „puts his left arm around …“

## 1.26.3 (11.12.2026)

- Feste Möbel: Kommt in irgendeinem Clip eine Sitzbank oder Stühle am Tisch vor, steht beim Planen in JEDEM Clip mit diesem Tisch der Satz „Fixed furniture (identical in every clip): … one long wooden bench along its back side, present even when empty“ – vorher war die Bank nur da, wo jemand saß
- Planung (Ollama und Claude): Regel „Bank oder Stühle am Tisch stehen in jedem Clip, auch leer“

## 1.26.2 (11.12.2026)

- Song & Briefing: Das Briefing steht jetzt unter dem Liedtext – erst Song und Text, dann die Idee (der Vorschlag aus dem Songtext braucht den Text ohnehin vorher)

## 1.26.1 (11.12.2026)

- Anfangsprüfung: erkennt jetzt auch Clips, die mit dem weißen Studio-Hintergrund des Figuren-Referenzbildes beginnen (Figur doppelt, wie ein Charakterblatt) und erst nach Sekunden in den Ort schneiden oder blenden. Geprüft werden die ersten 5 s statt 3,5 s
- Reparatur beim Schnitt: Ist der kaputte Anfang länger als 1 s, läuft die erste gute Einstellung bis zum nächsten Bildschnitt in Zeitlupe (höchstens halbe Geschwindigkeit) statt als Standbild. Ab dem Schnitt läuft alles in Originalzeit, der Lippensync der Nahaufnahmen bleibt. Sonst wie bisher Standbild, jetzt bis 4,5 s statt 3 s

## 1.26.0 (11.12.2026)

- Prompt-Prüfung „Bildseite“: Steht eine Figur laut vorigem Clip links, in Shot 1 aber rechts (ohne sichtbares Hinübergehen), gibt es eine gelbe Warnung. Ebenso, wenn sich mehrere Figuren bewegen, aber nirgends steht, wer links und wer rechts im Bild ist
- Prompt-Prüfung „Sitzen am Tisch“: Fehlt die Angabe, wo der Körper endet, ergänzt 🔧 „knees under the tabletop, bodies fully behind the table edge, never passing through the table“ (gegen Figuren, die im Tisch sitzen)
- Planung (Ollama und Claude): Jeder „Final state“ nennt jetzt, wer links und wer rechts im Bild steht; der nächste Clip behält die Seiten. Sitzen am Tisch bekommt den Satz „hinter der Tischkante“
- Zeitleiste: Strophe, Pre-Chorus, Refrain, Bridge usw. kommen jetzt aus den Abschnitten im Liedtext und den von Whisper erkannten Zeilenzeiten – mit eigenen Start- und Endzeiten statt Maestros grober Einteilung. Intro, Instrumental-Teile und Outro werden ergänzt, Refrains sind farbig hervorgehoben
- Zeitleiste: Bei einer Nachdreh-Reihe sind alle Clips der Reihe lila (wird neu gedreht) bzw. gelb (fertig zum Vergleichen), nicht nur der gerade laufende
- Schnitt: Einschub – ab einem Zeitpunkt läuft in einem Clip ein Ausschnitt aus einem anderen Clip (z. B. statt einer Wiederholung). Gilt nur für die Fassung, an der die Zeit gemessen wurde

## 1.25.1 (11.12.2026)

- Nachdreh-Vergleich: Das „Vorher“-Video blieb bei der Nachdreh-Reihe leer – jetzt wird immer die vorherige Fassung des Clips gezeigt
- Nachdreh: Nach dem Fertigwerden stand weiter „läuft seit …“ mit wachsender Zeit; jetzt steht dort die tatsächliche Renderzeit
- Großer grüner Knopf (z. B. „Übernehmen & Video neu schneiden“, „Rendern starten“): Schrift ist jetzt dunkel auf Grün bzw. weiß im hellen Schema – vorher orange auf Grün und kaum lesbar

## 1.25.0 (11.12.2026)

- Hardware-Empfehlung: Einstellungen → „🖥 Hardware & Empfehlung“ erkennt Grafikkarte, VRAM und RAM und schlägt die passende Stufe vor (Einstieg, Mittel, Stark, Sehr stark): Planungsmodell (qwen3:8b / 14b / 30b), Whisper-Modell, Self Refiner für neue Projekte und die Auflösung (über VRAM/RAM)
- Tabelle „jetzt ↔ empfohlen“; „Empfehlung übernehmen“ zeigt alle Änderungen und ändert erst nach Bestätigung
- Knopf „⬇ Modell herunterladen“: lädt das empfohlene Ollama-Modell über Ollama selbst, mit Fortschritt in Prozent
- Easy-Modus: Hinweis mit Link, wenn es für den PC eine passendere Einstellung gibt
- Nur die Stufe „Einstieg“ ist getestet (RTX 4060, 8 GB, 32 GB RAM); die anderen Werte stammen aus Maestros Empfehlungstabelle und sind als „Startwert, ungetestet“ markiert

## 1.24.1 (11.12.2026)

- Galerie: Nachgedrehte Clips sind jetzt deutlich zu erkennen – grünes Clip-Schild mit ✦, grüner Rahmen und „(nachgedreht)“ im Titel. Ältere Fassungen haben ein graues Schild und sind leicht abgeblendet (in allen Farbschemata; vorher überdeckte das Farbschema die Unterscheidung)

## 1.24.0 (10.12.2026)

- Prüfung „leerer Anfang“: Unter „Clips verbessern & Schnitt“ prüft der Assistent die ersten Sekunden jedes Clips (auch fertige Nachdrehs) und meldet ungeplante Schnitte (leeres Ortsfoto vor der Szene) und graue Überblendungen. Eingestellt an „My Wife, My Life, My Destiny“: erkennt Clip 4 und 9 und den grauen Testclip, sonst keinen
- Beim Neu-Schneiden wird ein kaputter Anfang auf Wunsch mit dem ersten guten Bild überdeckt (Standbild) – Länge und Lippensync bleiben gleich. Abschaltbar in derselben Karte
- Fehlervorbeugung im Prompt-Check (aus dem gerenderten Video): Warnungen für Lehm-/Schmutzspuren ohne „floor stays clean“ (🔧 ergänzt es), Spiegelbilder mit Figuren, ungenaue Sitzplätze, Wege zu Möbeln ohne „around“, Ablegen ohne „until it touches“, Umarmungen mit Gegenstand in der Hand und Figuren, die laut vorigem Clip da sind, in Shot 1 aber fehlen
- Einzelstücke: Beschreibt ein Clip „a single candelabra / mirror / table …“, setzt der Assistent in den Ortssatz automatisch „exactly one candelabra and one mirror in the whole room“ (gegen doppelte Kerzenleuchter)
- Planung: Ollama, Claude und Gemini bekommen dieselben Regeln zur Fehlervorbeugung

## 1.23.2 (10.12.2026)

- Fehler „write to closed file“ behoben: Lief eine Abfrage genau während die Verbindung zu Maestro neu aufgebaut wurde (z. B. nach einem Update), stürzte sie ab. Jetzt verbindet der Assistent einmal neu und wiederholt die Abfrage
- „Mehrere Clips neu drehen“: Clips mit vorbereitetem Nachdreh sind mit 📝 markiert und schon angehakt; jeder nimmt seinen eigenen Prompt und seine eigene Fehlerbeschreibung

## 1.23.1 (10.12.2026)

- Nachdrehs vorbereiten: Geänderte Prompts und Fehlerbeschreibungen für einzelne Clips werden im Projekt gespeichert. Beim Nachdreh (einzeln oder als Reihe) stehen sie automatisch im Prompt- und Problemfeld; nach dem Start ist die Vorlage verbraucht

## 1.23.0 (10.12.2026)

- Haltungs-Übergabe: Jeder Clip beginnt jetzt mit „Opening state (continues from the previous clip): …“ – dem letzten Endzustand des vorigen Clips (z. B. „Raven and Viktor seated side by side“). So springt eine Figur nicht mehr vom Sitzen ins Stehen. Nur am selben Ort; ein Ortswechsel bleibt ein gewollter Schnitt
- Gilt beim Prüfen des Plans, beim Testlauf und beim Nachdreh; bei Änderungen am vorigen Clip wird die Übergabe beim nächsten Prüfen aktualisiert
- Prompt-Check „Haltung“: Warnt, wenn der vorige Clip im Sitzen/Knien/Liegen endet und Shot 1 die Figur ohne Aufstehen stehen oder gehen lässt
- Planung: Ollama, Claude und Gemini lassen jeden Clip in der Haltung des vorigen beginnen und zeigen das Aufstehen zuerst
- Hinweis: Maestros „Seamless“ gibt es nur für H3 First / Last (durchgehende Aufnahme ohne Referenzbilder), nicht für H3 Fused References

## 1.22.2 (10.12.2026)

- „Rendern starten“ schien im Easy-Modus nicht zu reagieren: Maestro kannte den geprüften Plan nach einem Neustart nicht mehr, die Fehlermeldung stand aber nur in der Profi-Ansicht. Jetzt zeigt der Knopf direkt darunter „⏳ Rendern wird gestartet …“, den Fortschritt und jeden Fehler – auch im Easy-Modus
- Abgelaufener Plan bei Maestro: Der Assistent lässt ihn automatisch mit denselben Prompts und Einstellungen neu prüfen. Gerendert wird erst nach erneutem Häkchen und „Rendern starten“

## 1.22.1 (10.12.2026)

- Aufgeklappte Auswahllisten (z. B. „gespeichertes Projekt wählen“) waren im Standard-Schema hellgrau auf Weiß kaum lesbar – sie folgen jetzt dem Farbschema (dunkle Liste bei Standard und Schwarz & Orange, helle bei Hell & Schwarz)

## 1.22.0 (10.12.2026)

- Einstellungen → Darstellung: drei Farbschemata – Standard (Dunkelblau & Cyan), „Schwarz & Orange“ (schwarzer Hintergrund, schwarze Knöpfe mit oranger Schrift und Rand, beim Darüberfahren orange) und „Hell & Schwarz“ (heller Hintergrund, schwarze Knöpfe mit weißer Schrift)
- Das Schema wirkt sofort als Vorschau und bleibt nach „Einstellungen speichern“ erhalten; beim Start wird es ohne Aufblitzen gesetzt
- Rund 40 feste Farbwerte der Oberfläche (Eingabefelder, Ampeln, Warnungen, Protokoll, Zeitleiste, Ablaufgrafik) auf Farbvariablen umgestellt, damit alle Schemata stimmig sind

## 1.21.8 (09.12.2026)

- Prompt-Check „Hände“: Hält eine Figur einen Gegenstand und gleichzeitig jemandes Hand, ohne dass gesagt wird welche Hand, gibt es eine gelbe Warnung; ist es dieselbe Hand, eine rote (aus Testclip 21: Rose und Händchenhalten in einer Hand)
- Planung: Ollama, Claude und Gemini legen den Gegenstand dann in die Außenhand und nennen beide Hände und wer links im Bild steht
- „the couple“-Erkennung erweitert: auch „the embracing couple“ und „the two hold …“

## 1.21.7 (09.12.2026)

- Prompt-Check: „the couple“, „the pair“, „both of them“ u. Ä. statt Namen wird jetzt eigens erkannt. Mit 🔧 setzt der Assistent die beiden Namen ein (z. B. „Raven and Tom embrace“) und passt das Verb an
- Planung: Ollama, Claude und Gemini werden ausdrücklich angewiesen, Figuren immer beim Namen zu nennen statt „the couple“
- Englisch-Modus: Die Hinweise im Prompt-Check (🟡/🔴) erscheinen jetzt englisch; Claude/Gemini schreiben auch Titel und Idee der Clips auf Englisch

## 1.21.6 (09.12.2026)

- Easy-Modus: Im Schritt „Figuren & Ort“ wählst du jetzt, wer das Konzept plant – Ollama (lokal), Claude oder Gemini. Bisher galt still die zuletzt in der Profi-Ansicht gewählte Einstellung
- Englisch-Modus: weitere 31 Server-Meldungen übersetzt (u. a. „Whisper hat verstanden …“, Whisper-Status, Maestro-Phasen, Selbsttest); die Erkennung deutscher Texte im Test wurde erweitert, damit solche Lücken auffallen

## 1.21.5 (09.12.2026)

- Easy-Modus: „💾 Speichern“ jetzt in jedem Schritt (neben „Zurück“), mit kurzer Bestätigung
- Englisch-Modus: Steckbrief-Überschriften („festes Aussehen (empfohlen)“, Ort-Steckbrief), die Meldung nach „Aus Bild beschreiben“ und die Mikrofon-Wahl „KI entscheidet“ sind englisch; neue Figuren heißen „Character 1, 2 …“ statt „Figur 1, 2 …“
- Fix: Meldet die Bild-KI „None“ oder „nichts“, steht nicht mehr „Schwer zu erkennen: None“ da

## 1.21.4 (09.12.2026)

- Nebenfiguren genauer (aus dem Testlauf Clip 13): Gruppen bekommen die genaue Personenzahl aus den Prompts (z. B. „eight Party Friends“) und eine feste Aufteilung statt „gemischt“ (z. B. four men and four women)
- Einzelne Figuren und Tiere beginnen mit „A single …“ – H3 zeigte sonst z. B. zwei Katzen
- Ollama verbietet ausdrücklich Teile des Hauptfiguren-Outfits, auch Mützen und Accessoires (z. B. „no Santa hats“)

## 1.21.3 (09.12.2026)

- Fix Testlauf: Wie beim Nachdreh werden Steckbriefe, Ort und Nebenfiguren (mit „Gruppen unscharf im Hintergrund“) frisch in den Prompt eingesetzt – bisher testete der Testlauf ältere Projekte mit dem alten Prompt ohne Gäste-Beschreibung. Die Tabelle zeigt die Zeile „Feste Beschreibungen“
- Zeitleiste: Zeiten wie 1:59,6 werden als 2:00 statt 1:60 angezeigt

## 1.21.2 (09.12.2026)

- Englische Oberfläche, Teil 3: Meldungen und Tabellen vom Server sind im Englisch-Modus englisch – Fortschritt, Fehler, Maestro-Status und Phasen, Freigabe- und Benchmark-Tabelle, VRAM-Ampel, Renderzeit, Prompt-Check-Hinweise, Protokoll-Arten (Wörterbuch werkzeuge/uebersetzung_server.tsv → static/sprache/en_server.js; ein Test prüft, dass jede Meldung eine englische Fassung hat)
- Aufträge an Claude/Gemini: Die fein abgestimmten Anweisungen bleiben deutsch; im Englisch-Modus steht oben ein englischer Hinweis, dass alle Texte der Antwort englisch sein sollen
- Fortschritts-Protokoll wird Zeile für Zeile übersetzt (auch mit Uhrzeit davor)
- Neu: ANLEITUNG_EN.txt (englische Kurzanleitung)

## 1.21.1 (09.12.2026)

- Englische Oberfläche, Teil 2: Galerie, Werkstatt (Funktionen, Stimme erzeugen, Bild bearbeiten), Einstellungen, Aktualisieren & Selbsttest, Benchmark und die komplette Hilfe sind im Englisch-Modus englisch
- Versionsliste: im Englisch-Modus englische Änderungslisten ab 1.19.3; ältere Einträge bleiben deutsch (mit Hinweis)
- Test prüft jetzt die ganze Seite: jeder Text hat eine englische Fassung
- Noch deutsch (Teil 3): Meldungen und Tabellen vom Server (Fortschritt, Fehler, Prompt-Check-Hinweise, Freigabe- und Benchmark-Tabelle, Protokoll-Arten) und die Aufträge an Claude/Gemini

## 1.21.0 (08.12.2026)

- Englische Oberfläche, Teil 1: Kopfzeile, Navigation, Easy-Modus, Projekt, Prüfen & Freigeben, Rendern & Export (Live, Clips & Schnitt, Nachdreh, Export, Protokoll) sind im Englisch-Modus englisch – inklusive der Meldungen, die die Seite selbst erzeugt
- Technik: Die Seite bleibt deutsch geschrieben; static/sprache.js übersetzt beim Anzeigen über ein Wörterbuch (static/sprache/en_seite.js, en_skript.js). Ein Test prüft, dass jeder Text der Seite eine englische Fassung hat
- Noch deutsch (folgt in Teil 2 und 3): Galerie, Werkstatt, Einstellungen, Hilfe, Benchmark sowie Meldungen und Tabellen, die vom Server kommen (Fortschritt, Fehler, Prompt-Check-Hinweise, Freigabe-Tabelle)
- Zum Ausprobieren ohne Umstellen: Adresse mit ?lang=en öffnen (z. B. http://127.0.0.1:8766/?lang=en)

## 1.20.0 (08.12.2026)

- Neu: Einstellungen → Sprache des Assistenten: automatisch (nach der Windows-Sprache), Deutsch oder English
- Im Englisch-Modus schreibt die KI (Ollama und der Auftrag für Claude/Gemini) Konzept, Shot-Ideen, Titel, Zusammenfassungen, Briefing, Drehbuch-Szenen und Nachdreh-Erklärungen auf Englisch; die Spalte „Deutsch“ wird zur englischen Kurzfassung
- Englische Eingaben laufen ohne Übersetzungsschritt durch (übersetzt wird nur, was deutsch ist); Prompts für Maestro sind wie immer englisch
- Die Sprache von Liedtext und Dialogen bleibt unabhängig von der Einstellung (ein deutscher Song bleibt deutsch)
- Die Oberfläche selbst ist noch deutsch – die komplette englische Oberfläche folgt mit v1.21

## 1.19.3 (08.12.2026)

- Fix Benchmark: Clip A fließt nicht mehr in die Renderzeit-Statistik der Musikvideos (der schlichte Studio-Clip rendert schneller als echte Szenen). Ein schon eingetragener Benchmark-Wert wird beim Öffnen der Benchmark-Seite automatisch entfernt
- Self-Refiner-Aufschlag aus dem eigenen Benchmark: statt fest +55 % gilt der gemessene Wert (Verhältnis B/A, Median der letzten 5 Benchmarks) in Renderzeit-Schätzung, Freigabe-Tabelle und Hinweisen
- Benchmark-Bericht zeigt die RAM-/VRAM-Spitze je Test (A, B, C) und den gemessenen Refiner-Aufschlag

## 1.19.2 (08.12.2026)

- Fix „Läuft seit“ bei älteren fertigen Aufträgen: Maßgeblich sind jetzt Maestros Clips dieses Auftrags, nicht spätere Exporte oder Nachdrehs im selben Ordner (zeigte z. B. 82 Std)
- GitHub-Vorbereitung: README (Deutsch/Englisch), CHANGELOG, .gitignore; keine persönlichen Pfade mehr in den Standardeinstellungen – ein neuer Assistent sucht Maestro selbst in den üblichen Pinokio-Ordnern

## 1.19.1 (08.12.2026)

- Fix Benchmark: Die VRAM-Ampel nutzt wie überall die Werte aus den Einstellungen (Windows meldet 31,8 statt 32 GB RAM – dadurch stand bei 960x544 fälschlich Rot)

## 1.19.0 (08.12.2026)

- Neu: ⏱ Benchmark unter Einstellungen – misst A einen 10-s-Clip (H3 Fused 4-Step, 960x544), B denselben mit Self Refiner, C FlashVSR 2× auf 1080p und D den ffmpeg-Export. Erst Tabelle mit allen Einstellungen, gerendert wird nur nach OK
- Die Messungen verbessern die Schätzungen (Renderzeit pro Frame, Hochskalieren); RAM- und VRAM-Spitze werden mitgemessen
- Benchmark-Bericht zum Kopieren: GPU, VRAM, Treiber, CPU, RAM, Windows, Maestro- und Assistent-Version und die vier Zeiten – keine Pfade, Namen oder Projektinhalte; frühere Messungen als Tabelle
- Fix: „Läuft seit“ zählt bei fertigen Aufträgen nicht mehr bis jetzt weiter (zeigte z. B. 55 Std)
- Fix: Ein nachträglich ins Projekt aufgenommenes Bild (z. B. Ortsbild) steht jetzt auch in den gespeicherten Formulareingaben und fehlt bei einem neuen Plan nicht mehr

## 1.18.0 (07.12.2026)

- Neu: ★ Easy-Modus – geführt in 8 Schritten bis zum Rendern (Projekt, Song, Idee, Figuren & Ort, Konzept, Prüfen, Go, Ergebnis). Er nutzt dieselben Felder wie die Profi-Ansicht und zeigt nur, was im jeweiligen Schritt gebraucht wird; Song-Abschnitte, Titelkarten, Werkstatt und Protokoll bleiben der Profi-Ansicht vorbehalten
- „Weiter“ prüft jeden Schritt (z. B. Song gewählt, Briefing vorhanden, mindestens eine Figur) und erinnert an fehlende Steckbriefe; „Konzept erstellen lassen“ und „Prompts schreiben“ laufen direkt aus dem Easy-Modus
- Abläufe springen im Easy-Modus zum passenden Schritt (Konzept fertig → Konzept, Plan geprüft → Prüfen, Render gestartet → Ergebnis); die freigegebene Regel bleibt: gerendert wird nur mit Häkchen und „Rendern starten“
- Der Assistent startet in der zuletzt benutzten Ansicht (Easy oder Profi)
- Profi-Ansicht aufgeräumt: „Auslastung des PCs“ und „Maestro-Funktionen“ zum Aufklappen (Kurzanzeige CPU/RAM/VRAM; bei vollem RAM klappt sie von selbst auf), lange Erklärtexte zeigen nur den ersten Satz mit „ⓘ mehr“, Reiter heißt jetzt „Clips verbessern & Schnitt“

## 1.17.1 (06.12.2026)

- Bessere Gesichter bei Menschengruppen: Kleine Gesichter im Hintergrund werden bei H3 matschig, Hochskalieren hilft dabei nicht. Die Regie-Regeln (Ollama, Claude, Gemini) halten Gruppen in Totalen jetzt weich unscharf im Hintergrund; höchstens zwei Nebenfiguren sind scharf und dann groß im Bild
- Der Nebenfiguren-Satz ergänzt bei Gruppen automatisch „in wide shots they stay in the softly blurred background“
- Prompt-Check: neue gelbe Warnung „gruppe_scharf“ bei einer Totalen mit scharf sichtbarer Gruppe
- Einstellungstabelle: Hinweis „Self Refiner empfohlen“, wenn Gruppen vorkommen und der Refiner aus ist
- Nachdreh (einzeln und in Reihe): Hinweis, dass Clips mit Gruppen ohne Self Refiner oft matschige Gesichter bekommen

## 1.17.0 (06.12.2026)

- Nebenfiguren bekommen ein festes Aussehen: Gäste, Tante, Tänzer … aus dem Konzept werden einmal von Ollama auf Englisch beschrieben (Seite 2, „👥 Nebenfiguren“, änderbar) und wortgleich in jeden Clip gesetzt, in dem ihr Name vorkommt – mit dem Satz, dass nur die Hauptfigur ihr Outfit trägt. Grund: Bei „Christmas Time Again“ trugen viele Gäste dieselbe Santa-Jacke wie Chris
- Gilt auch beim Nachdreh: ältere Projekte bekommen die Nebenfiguren beim ersten Nachdreh automatisch
- Prompt-Check warnt (gelb), wenn „guests“, „crowd“, „friends“ & Co. im Prompt stehen, aber keine Nebenfigur mit festem Aussehen genannt ist
- Neu: Mehrere Clips neu drehen – Clips anhaken, Problem einmal beschreiben, Plan mit Budget und Dauer ansehen, OK. Der Assistent dreht sie nacheinander und übernimmt danach auf Wunsch alle neuen Fassungen und schneidet neu
- Nachdreh zeigt jetzt vorher: Maestros Nachdreh rechnet ohne Self Refiner; die Dauer kommt aus echten Messungen statt „ca. 30 Minuten“
- Export: geschätzte Dauer des Hochskalierens vorab (FlashVSR: rund 16 Min pro 13 s Video auf einer RTX 4060), während des Laufs „Abschnitt x von ~N“ mit Restzeit statt der springenden Prozentanzeige
- Nachdreh und Hochskalieren merken sich ihre echte Dauer (daten/zeiten.json) und schätzen danach als Spanne aus den eigenen Läufen
- Die Wartegrenze beim Hochskalieren wächst mit der Videolänge (bisher fest 6 Std – zu knapp für Songs ab ca. 4:45 Min)

## 1.16.4 (05.12.2026)

- Ort- oder Figurenbild lässt sich nachträglich in einen fertigen Plan aufnehmen (z. B. ein Ortsbild, wenn H3 den Raum in jedem Clip anders baut). Danach 'Änderungen prüfen lassen' – Maestro bekommt das Bild als Referenz, der Ort-Steckbrief steht wortgleich in jedem Clip, die Prompts bleiben erhalten

## 1.16.3 (04.12.2026)

- Fehler behoben: Bei Figurennamen aus mehreren Wörtern (z. B. 'Chris Santa ohne Brille') hielt der Prompt-Check 'Chris' für abgeschnitten, und die automatische Korrektur hängte den Rest jedes Mal erneut an – bis zu 22× pro Clip ('… Santa ohne Brille Santa ohne Brille …'). Die Prüfung erkennt mehrteilige Namen jetzt richtig
- Verdoppelte Namensteile werden vor jeder Prüfung durch Maestro automatisch zusammengefasst (betroffene ältere Projekte heilen sich beim nächsten 'Änderungen prüfen lassen')
- Seite 2: Self Refiner lässt sich für einen fertigen Plan nachträglich ein- oder ausschalten (danach 'Änderungen prüfen lassen'); er steht in der Einstellungstabelle, die Renderzeit-Schätzung rechnet ihn mit ein (×1,55 aus dem A/B-Test)
- Testläufe mit Self Refiner verfälschen die gelernte Renderzeit nicht mehr

## 1.16.2 (04.12.2026)

- Korrektur: Ein fester Seed wirkt nicht – Maestros Director setzt bei jedem Clip seed=-1 (zufällig), auch über die Agent-Schnittstelle (im A/B-Test festgestellt). Das Seed-Feld im Testlauf ist deshalb entfernt; die Vergleichstabelle zeigt stattdessen den Seed, den Maestro tatsächlich benutzt hat (aus dem Dateinamen)
- Testlauf-Tabelle sagt jetzt ehrlich: Seed zufällig. A/B-Vergleiche zeigen deshalb immer auch etwas Zufall (Bildaufbau, Kamera)

## 1.16.1 (04.12.2026)

- Testlauf für A/B-Vergleiche: Auflösung wählbar (bisher immer die kleinste), Self Refiner an/aus und fester Seed. So lässt sich derselbe Clip mit genau einer geänderten Einstellung vergleichen
- Bisherige Testläufe stehen als Tabelle unter dem Testlauf (Auflösung, Self Refiner, Seed, Renderzeit, Video) und werden im Projekt gespeichert
- Fester Seed wird an Maestro übergeben (params.seed) und in der Einstellungstabelle angezeigt

## 1.16.0 (03.12.2026)

- Neue Zeitleiste unter 'Clips & Schnitt': Song-Wellenform mit Zeitachse, darüber die Song-Abschnitte (Intro, Strophe, Refrain …) und je Clip ein Standbild. Ein farbiger Streifen zeigt den Stand jedes Clips; Klick auf das Bild spielt den Clip ab. Während des Renderns füllt sich die Leiste Clip für Clip
- Die Zeitleiste zeigt die Fassung, die tatsächlich ins Video kommt (Original, übernommener Nachdreh oder Ersatz für ein fehlendes Original)
- Auflösungsleiter auf Seite 1: alle Auflösungen des Formats als grüne/gelbe/rote Felder nach Maestros Empfehlung für deine Grafikkarte – Klick wählt. (Bewusst keine erfundenen GB-Werte: echte Speicherwerte gibt es erst beim Rendern im Live-Reiter)
- Export: Ablaufgrafik zeigt, was mit den gewählten Einstellungen passiert (Hochskalieren → Format → Lautheit → Vorschaubild); abgeschaltete Schritte sind ausgegraut. Dazu eine Mini-Skizze, wie 16:9, Shorts mit Unschärfe oder Shorts-Ausschnitt aussehen
- Clips & Schnitt: kleine Grafik erklärt den Unterschied zwischen ✂ eigenem Schnitt und 🔗 Maestros Rejoin
- Hilfe: Ablaufgrafik von Projekt bis Export, mit dem Rückweg 'Clip passt nicht? neu drehen'
- Zeitleiste steht jetzt vor dem Ergebnis (erst Überblick, dann Einzelclips); Links sind auf dem dunklen Hintergrund wieder gut lesbar

## 1.15.0 (03.12.2026)

- Übersichtlicher: Die Reiter 1 · 2 · 3 zeigen mit ✓, wie weit das Projekt ist (z. B. 'wartet auf OK', 'läuft', '✓ exportiert'); oben rechts stehen Name und Stand des aktuellen Projekts – ein Klick springt zum passenden Schritt
- Feste Aktionsleiste unten auf jeder Arbeitsseite: Speichern und 'Plan erstellen lassen' (Seite 1), Freigabe-Haken und 'Rendern starten' mit VRAM-Ampel und Renderzeit (Seite 2), 'Einstellungen speichern' und 'Verbindung testen'. Kein Scrollen mehr bis ganz nach unten
- Seite 1 in zwei Spalten: rechts eine mitlaufende Zusammenfassung (Song, Format, Modell, Grafikspeicher, Besetzung, Briefing …) mit 'Fehlt noch: …' und darunter der Fortschritt
- Song-Abschnitte und Titelkarten sind einklappbar und zeigen eingeklappt eine Kurzinfo; sie öffnen sich von selbst, sobald etwas drinsteht
- Strg+S speichert (Projekt bzw. Einstellungen); '● ungespeichert' zeigt geänderte Eingaben an
- Seite 3 heißt jetzt 'Rendern & Export' und hat Unterreiter: Live · Clips & Schnitt · Export · Protokoll. Ohne laufenden Auftrag steht dort ein Hinweis statt sechs leerer Kästen. Die Auftragsauswahl steht jetzt oben
- Einstellungen gegliedert (Maestro, Ollama, Ordner & Rechner, ffmpeg, Whisper) mit Status-Plaketten ✅/❌ ganz oben
- Hilfe mit Sprungleiste; nur die letzten 3 Versionen sind aufgeklappt (die Seite war über 13.000 Pixel lang)
- Fehler behoben: Der Knopf 'Speichern' in den Einstellungen war wirkungslos (gleiche interne Kennung wie 'Projekt speichern') – Einstellungen wurden nur beim Verbindungstest übernommen
- Kleinigkeiten: KI-Vorschlagsknöpfe in einer Reihe, Farbfelder der Titelkarten sichtbar, Hinweis bei leerem Bildordner, einheitliche Knöpfe
- Neuer Selbsttest: prüft, dass jede Kennung nur einmal vorkommt und kein Knopf beim Umbau verloren geht

## 1.14.0 (03.12.2026)

- Neu (Maestro 4.3): Häkchen '✨ Self Refiner' auf Seite 1 – Maestro verfeinert jeden Clip (nur H3 Fused, mehr Renderzeit). Experimentell; lehnt Maestro es ab, gibt es eine klare Meldung statt eines Absturzes
- Neu (Maestro 4.3): Knopf '🔗 Maestro fügt zusammen (Rejoin)' – Maestro setzt seine aktuellen Clip-Fassungen selbst zusammen, ohne neu zu rendern. Unser eigener Schnitt (mit Übergängen, Fassungswahl, Lautheit beim Export) bleibt daneben
- Neu im Export: Hochskalieren mit 'Kandinsky Video SR 2×' (experimentell, Maestro richtet beim ersten Mal eine eigene Umgebung ein)
- Modell-Downloads aus der Werkstatt gehen jetzt (seit Maestro 4.3 erlaubt); der Hinweis nennt bei älterem Maestro die nötige Version
- Alle drei neuen Funktionen sind bisher nur simuliert getestet – bitte beim ersten Einsatz Rückmeldung geben

## 1.13.2 (29.11.2026)

- Neu: eigenes Programm-Icon (Dirigentenstab mit Lichtspur und Play-Symbol) – im Browser-Tab, in der Kopfzeile und als Desktop-Icon
- Desktop-Verknuepfung.bat setzt jetzt das Icon (einmal erneut ausführen); für 16/24/32 Pixel gibt es eine vereinfachte Fassung, damit es auch klein gut erkennbar ist
- Der Update-Knopf übernimmt künftig auch .ico-Dateien im Hauptordner

## 1.13.1 (28.11.2026)

- Fehler behoben: Nach einer Maestro-Neuinstallation (neuer MCP-Client) fragte der Assistent alle 10 s nach dem alten Auftrag ('No owned durable job receipt') und blieb hängen. Solche Projekte werden jetzt als 'frühere Maestro-Verbindung' erkannt; die Seite hört auf zu fragen
- Diese Projekte arbeiten weiter mit den Dateien im Ausgabeordner: Clips ansehen, neu zusammenschneiden und exportieren. Die Clip-Liste kommt aus Maestros Infodateien; fehlt ein Original (Maestro ersetzt es beim Nachdreh teils), springt die fertige Nachdreh-Fassung ein
- Neu in der Zeitleiste: fertige Nachdreh-Fassungen je Clip ansehen und '✔ fürs Video nehmen' bzw. '↩ wieder das Original' – auch nachträglich, auch ohne Maestro
- 'Neu drehen' ist bei solchen Projekten gesperrt (Maestro lässt den neuen Client nicht an den alten Auftrag) – mit Erklärung statt Fehlermeldung
- Ein Nachdreh, der beim Wechsel noch lief, wird als nicht abgeschlossen markiert statt endlos abgefragt

## 1.13.0 (28.11.2026)

- Neu: Karte '📤 Export für YouTube & Shorts' auf der Render-Seite – nimmt das zuletzt geschnittene Video (oder Maestros Gesamtvideo des Projekts)
- Hochskalieren mit Maestros FlashVSR 2× oder RelayVSR 2× über Agent Access (Werkzeug 'upscale', Recht generate) – aus 960×544 wird 1080p; der Ton bleibt, das Original auch. Startet nur, wenn Maestro frei ist
- Formate: Original 16:9 oder YouTube Shorts 9:16 (1080×1920) – wahlweise ganzes Bild vor unscharfem Hintergrund oder Mittenausschnitt
- Lautheit: Angleichung auf −14 LUFS (YouTube-Standard, True Peak −1 dB)
- Vorschaubild als JPG aus dem Export (automatisch bei einem Drittel oder ab einer gewählten Sekunde)
- Exporte erscheinen in der Galerie als 'Export · YouTube/Shorts', mit Ansehen- und Download-Knöpfen in der Karte; Einstellungen werden pro Projekt gemerkt und im Protokoll vermerkt

## 1.12.0 (25.11.2026)

- Neu: Ort-Steckbrief – auch Orts-Bilder (Rolle Ort/Szene) bekommen ein Steckbrief-Feld (mit 👁 Aus Bild beschreiben, ✨ Claude/Gemini, 🌐 Übersetzen). In jeden Clip kommt wortgleich 'Scene (identical in every clip): Neonhalle = …' – vorher stand oft nur der Name, und H3 erfand einen leeren grauen Raum
- Ohne Ort-Steckbrief übersetzt der Assistent die Ortsbeschreibung aus dem Konzept einmal automatisch (Ollama) und merkt sie sich
- Neu: Mikrofon-Einstellung pro Figur – KI entscheidet / kein Mikro / eigenes Handmikro (behält es immer) / Mikroständer. Steht im Steckbrief jedes Clips; bei 'kein Mikro' für alle zusätzlich 'no microphones anywhere'. Ollama, Claude und Gemini bekommen die Regel
- Prompt-Check: gelbe Warnung 'mikro', wenn trotz 'kein Mikro' ein Mikrofon vorkommt oder ein eigenes Mikro weitergegeben/abgelegt wird
- Prompt-Check: gelbe Warnung 'ausrichtung', wenn Keyboard, Synthesizer, Piano, DJ-Pult, Mischpult oder Schlagzeug ohne Ausrichtung im Satz steht (Ursache für verkehrt herum stehende Geräte). Neue KI-Regel: Ausrichtung immer nennen
- Neue KI-Regel: Hand-Requisiten höchstens einmal im ganzen Video weitergeben
- Steckbrief- und Mikro-Änderungen gehen sofort ins geöffnete Projekt – der Nachdreh nutzt sie ohne neuen Plan

## 1.11.0 (25.11.2026)

- Neu: Steckbrief aus dem Bild – unter jeder Figur '👁 Aus Bild beschreiben': das Ollama-Bildmodell schaut sich das Referenzbild an und schreibt das feste Aussehen (Haare → Brille → Oberteil → Hose → Schuhe → Accessoires) auf Englisch. Turnaround-Bilder (vorne/seitlich/hinten) zählen als eine Person; Hintergrund, Pose, Mikrofon usw. bleiben weg; Unsicheres wird gemeldet
- Neu: '✨ Claude' / '✨ Gemini' für den Steckbrief – Auftrag wird kopiert, die Seite geöffnet; du hängst das Bild an (📂 zeigt es im Ordner) und fügst die Antwort ein. Einleitungssätze der KI werden automatisch weggelassen
- Neu in den Einstellungen: 'Ollama-Bildmodell' (Standard qwen3-vl:8b-instruct), getrennt vom Textmodell. Fehlt das Modell oder kann es keine Bilder sehen, sagt der Assistent genau, was zu tun ist
- Das Bildmodell wird nach der Beschreibung sofort aus dem Grafikspeicher entladen, damit Maestro wieder Platz hat

## 1.10.2 (25.11.2026)

- Fehler behoben (aus 1.10.1): Die Seite lud nach dem Update keine Einstellungen und reagierte kaum, weil das neue Großansicht-Fenster hinter dem Programmcode stand. Deine config.json war nie betroffen
- Neuer Selbsttest: prüft, dass alle Elemente der Oberfläche vor dem Programmcode stehen und jede benutzte Element-ID existiert

## 1.10.1 (24.11.2026)

- Bildauswahl (Charaktere & Referenzbilder): Bilder werden ganz gezeigt statt abgeschnitten, das Raster passt sich der Fensterbreite an – kein seitliches Scrollen mehr bei langen Dateinamen
- Neu: Regler '🔎 Bildgröße' (wird gemerkt) und in der Höhe ziehbare Bildliste
- Neu: Große Vorschau mit 🔍 oder Doppelklick – blättern mit ‹ › bzw. Pfeiltasten, Esc schließt, direkt zur Besetzung hinzufügen oder löschen
- Neu: 🗑 Bild löschen – unter Windows in den Papierkorb (wiederherstellbar), sonst in den Ordner _papierkorb im Medienordner; nur Bilder im Medienordner, Eintrag im Projekt-Protokoll

## 1.10.0 (24.11.2026)

- Neu: Figuren-Steckbrief – unter jeder Figur in der Besetzung ein Feld '👕 Steckbrief' für das feste Aussehen (Haare, Brille, Oberteil, Hose, Schuhe, Accessoires). Gern auf Deutsch eintippen und mit '🌐 Ins Englische übersetzen & ordnen' umwandeln
- Der Steckbrief wird vor dem Prüfen durch Maestro wortgleich in Shot 1 jedes Clips eingefügt, in dem die Figur vorkommt ('Fixed look …') – egal ob die Prompts von Ollama, Claude, Gemini oder dir stammen. Auch beim Nachdreh
- Ollama, Claude und Gemini bekommen den Steckbrief und die Regel, Kleidung und Haare dieser Figuren NICHT selbst zu beschreiben
- Prompt-Check: gelbe Warnung, wenn ein Prompt einer Figur mit Steckbrief zusätzlich Kleidung/Haare gibt ('wearing a red jacket …')
- Steckbrief wird mit ★ in der Darsteller-Bibliothek gespeichert und beim Einsetzen übernommen; Hinweis bei zu langen (über 450 Zeichen) oder deutschen Steckbriefen

## 1.9.4 (24.11.2026)

- Fehler behoben: Bei 'Bild bearbeiten' kam das Ausgangsbild gar nicht als Vorlage beim Bildmodell an – FLUX hat nur nach Text gemalt (daher eine völlig fremde Person). Der Assistent setzt jetzt ausdrücklich 'erstes Bild = Hauptmotiv, das bearbeitet wird' (image_prompt_type KI)
- Vage Wünsche ('neues passendes 90er Outfit') werden nicht mehr mit erfundenen Kleidungsstücken (Crop-Top, enge Jeans …) ausgeschmückt
- Darsteller-Beschreibung wird für die Anweisung ins Englische übersetzt

## 1.9.3 (24.11.2026)

- Werkstatt 'Bild bearbeiten' überarbeitet (vorher wurde aus MrMcRap eine andere Person): Die KI übersetzt nur noch die gewünschte Änderung und erfindet keine Kleidungsstücke dazu; die Anweisung lautet jetzt 'ändere NUR die Kleidung … gleiche Person, Gesicht, Haare, Brille, Statur, Pose'
- Seitenverhältnis bleibt erhalten: Maestro bekommt die passende Auflösung zum Ausgangsbild (vorher immer quadratisch 1024×1024 – dabei wurde das Bild neu erfunden)
- Breite Bilder mit mehreren Ansichten (Turnaround) behalten ihr Layout; Tipp in der Tabelle, wie man danach ein einzelnes Ganzkörperbild bekommt
- Die englische Anweisung an Maestro ist nach dem Prüfen sichtbar und änderbar ('Mit diesem Text neu prüfen'); nach dem Erzeugen Vorher/Nachher nebeneinander
- Gehört das Bild zu einem Darsteller mit Beschreibung, wird diese als 'gleiche Person' mitgegeben

## 1.9.2 (24.11.2026)

- Neu: Briefing-Vorschlag aus dem Songtext – Knöpfe '🤖 Ollama', '✨ Claude', '✨ Gemini' unter dem Briefing-Feld
- Der Vorschlag deckt Stimmung, Story-Bogen passend zum Songaufbau, EINEN festen Hauptort, Look und Figuren ab; Kleidung/Aussehen wird nicht erfunden, keine Liedzeilen-Zitate, keine Schrift im Bild
- Bezieht Suno-Style, Figuren- und Ortsbilder sowie dein bisheriges Briefing mit ein; beim Kurzfilm wird aus Story-Idee bzw. Szenen ein Story-Vorschlag
- Vorhandenes Briefing wird nur nach Rückfrage ersetzt (sonst angehängt); der Ollama-Vorschlag steht auch im Projekt-Protokoll

## 1.9.1 (24.11.2026)

- Fehler behoben (vom Selbsttest unter Windows gefunden): Anfragen ohne JSON-Kennung wurden nicht vollständig gelesen – Windows brach die Verbindung dann ab (WinError 10053). Der Server liest jetzt jede Anfrage komplett
- Selbsttest: neuer Test für genau diesen Fall, keine 'ResourceWarning'-Meldungen mehr in der Ausgabe
- Erste Version, die über den neuen Update-Knopf eingespielt werden kann

## 1.9.0 (24.11.2026)

- Umbau: app.py ist in übersichtliche Module aufgeteilt (zustand, planung, render, nachbearbeitung, umgebung, routen_*). Für dich ändert sich an der Bedienung nichts
- Neu: Update-Knopf (Einstellungen → Aktualisieren): ZIP auswählen, einspielen – vorher automatische Sicherung von Programm UND Daten (Projekte, Einstellungen, Darsteller) in 'sicherungen/', danach Neustart. Deine Daten werden nie überschrieben
- Neu: Protokoll pro Projekt (Seite Rendern): Meldungen, Prompts, Renderzeiten, Nachdrehs und Fehler mit Uhrzeit, filterbar, als Textdatei herunterladbar
- Neu: Automatische Tests (23 Stück) mit simuliertem Maestro – per Knopf 'Selbsttest' in den Einstellungen oder TESTS.bat. Rendert nichts und ändert keine Projekte
- Robuster: Unerwartete Fehler bei einer Anfrage liefern jetzt immer eine verständliche Meldung (statt 'Failed to fetch') und landen in logs/fehler.log und im Projekt-Protokoll

## 1.8.4 (23.11.2026)

- Fehler behoben: 'Noch einmal nachdrehen' öffnete nach einem Neustart Clip 1 statt des gerade nachgedrehten Clips
- Ein Clip mit fertiger neuer Fassung kann direkt wieder nachgedreht werden ('Neu drehen' bleibt in der Zeitleiste verfügbar, nur während ein Nachdreh läuft ist er gesperrt)
- Erneuter Nachdreh arbeitet mit der neuesten Fassung weiter: Maestro prüft den zuletzt nachgedrehten Clip, im Prompt-Feld steht der zuletzt benutzte Prompt, das letzte Problem wird als Hinweis angezeigt
- Neuer Knopf '✖ Verwerfen': neue Fassung nicht verwenden, im Video bleibt der bisherige Clip
- Anzeige des Nachdreh-Budgets (Maestro erlaubt 3 Nachdrehs pro Clip und 12 pro Projekt) mit verständlicher Meldung, wenn es aufgebraucht ist

## 1.8.3 (23.11.2026)

- Zusammenschneiden mit Übergängen: harter Schnitt, Überblendung oder kurz über Schwarz, Dauer 0,2–0,8 s (unter der Zeitleiste wählbar, wird im Projekt gemerkt)
- Bild und Song bleiben dabei synchron: Jeder Clip läuft um die Blendendauer länger in den nächsten hinein (fehlt Material, wird das letzte Bild kurz gehalten), die Gesamtlänge bleibt exakt gleich
- Hinweis: Maestros 'Seamless' gibt es für die H3-Referenzmodelle (Omni, Fused References, Singularity References) nicht – nur für die First/Last- bzw. Frames-Varianten

## 1.8.2 (23.11.2026)

- Galerie und Ergebnis: Die Knöpfe unter den Clips sind jetzt kleine farbige Symbole (⬇ Herunterladen, 📂 Im Ordner zeigen, ✎ Text einblenden, 🗑 Löschen) – der Text erscheint beim Drüberfahren mit der Maus. Löschen steht rot und abgesetzt ganz rechts

## 1.8.1 (23.11.2026)

- Nachdreh: Prompt kann jetzt auch mit Claude oder Gemini angepasst werden (Knöpfe '✨ mit Claude' / '✨ mit Gemini'). Der Auftrag wird kopiert und die Seite geöffnet; die Antwort einfügen und 'Antwort übernehmen'
- Claude/Gemini bekommen dieselben Regeln wie Ollama (H3-Regeln, Figurenbeschreibungen, kein Erfinden von Kleidung) plus die Requisiten-/Orts-Regeln aus den Projektanweisungen
- Nach jeder KI-Antwort prüft der Assistent automatisch: Figurennamen reparieren, fremde Zeitangaben entfernen, Formatsatz ergänzen

## 1.8.0 (23.11.2026)

- Neu: Video selbst zusammenschneiden (ffmpeg). Maestro 4.1.1 sperrt sein 'Rejoin' für Agenten – der Assistent schneidet das Gesamtvideo jetzt selbst
- 'Übernehmen & Video neu schneiden' nach einem Nachdreh funktioniert damit wieder: Der neue Clip ersetzt den alten, Song drunter, fertig
- Neuer Knopf unter der Zeitleiste: '✂ Video aus den aktuellen Clips neu zusammenschneiden'
- Alle Clips werden auf gleiche Größe und 24 fps gebracht (verhindert Maestros Rejoin-Absturz bei abweichender Auflösung) und auf ihr Zeitfenster gekürzt, damit Bild und Song synchron bleiben
- Bessere Qualität als Maestros Zusammenschnitt (CRF 16 statt 18 'fast'); das alte Gesamtvideo bleibt erhalten, das neue heißt '…_neu_geschnitten.mp4' und erscheint als 'Komplettes Video' in Galerie und Ergebnis
- Kurzfilm: Ton kommt aus den Clips; Musikvideo: Ton ist der Song (bzw. der gewählte Song-Ausschnitt). Titelkarten (Vor-/Abspann) werden dabei noch nicht mitgeschnitten

## 1.7.10 (23.11.2026)

- Zeitleiste beim Nachdrehen: Der Clip leuchtet lila ('wird neu gedreht'), daneben stehen Laufzeit, Fortschritt (Schritt/Prozent, wenn Maestro ihn meldet) und der Hinweis, dass die bisherige Fassung bleibt
- Ist die neue Fassung fertig, wird der Clip gelb ('neue Fassung zum Vergleichen'); bei einem Fehler rot mit Erklärung
- Knopf '⬇ Zum Nachdreh' springt direkt zum Vorher/Nachher-Bereich; 'Neu drehen' bei anderen Clips ist gesperrt, solange ein Nachdreh läuft
- Anzeige, wie oft ein Clip schon neu gedreht wurde (z. B. '🎬 2× neu gedreht')
- Nachdreh-Status wird alle 5 statt 15 Sekunden aktualisiert

## 1.7.9 (23.11.2026)

- Nachdreh – 'KI passt den Prompt an': Die KI bekommt jetzt die Figurenbeschreibungen (Darsteller + Regie-Konzept) und darf Kleidung, Haare und Farben nicht mehr erfinden. Soll eine Figur das Outfit einer anderen tragen, wird dessen Beschreibung wörtlich übernommen – in jedem Shot gleich
- Absperrungen (Kette, Seil, Geländer): Die KI schreibt ausdrücklich, auf welcher Seite die Figur bleibt und dass sie nicht hindurchgeht
- Prompt-Check: neue rote Warnung bei abgeschnittenen oder falsch geschriebenen Figurennamen (z. B. 'MrMc' statt 'MrMcRap'); mit 🔧 automatisch korrigierbar. Die KI-Überarbeitung repariert solche Namen sofort selbst

## 1.7.8 (23.11.2026)

- Fehler behoben: Nachdrehen scheiterte bei mehreren Figuren mit 'Reference identity character matches multiple visible subjects'. Der Nachdreh schickt jetzt den eigenen Prompt mit Figurennamen mit, statt Maestros umgebaute Fassung ('Subject 1 is character …') zu verwenden
- Figuren-Referenzen tragen ab jetzt den Figurennamen als Rolle (statt nur 'character'). Dadurch heißen die Figuren auch in Maestros interner Fassung MrMcRap, Cyntia usw. statt alle 'character' – bessere Zuordnung von Gesicht und Figur bei neuen Renders

## 1.7.7 (23.11.2026)

- Sicherer Render-Start: Die Freigabe gilt nur für genau die Fassung, deren Tabelle du gesehen hast (prepared_id). Hat sich der Plan inzwischen geändert (z. B. in einem zweiten Browser-Tab neu geprüft), wird nicht gerendert, sondern um neue Bestätigung gebeten
- Wird der Plan neu geprüft, wird der OK-Haken automatisch entfernt
- Fehler behoben: Nach erneutem Prüfen konnte beim Rendern noch die Auftrags-ID der alten Fassung verwendet werden. Die Auftrags-ID hängt jetzt fest an der geprüften Fassung
- Bei unsicherer Antwort von Maestro (Zeitüberschreitung, Verbindung weg) fragt der Assistent mit derselben Auftrags-ID nach (get_submission), statt doppelt zu rendern – jetzt auch beim Testlauf
- Anregung aus der GitHub-Diskussion zum Assistenten

## 1.7.6 (22.11.2026)

- Ergebnis und Galerie: jeder Clip trägt seine Nummer groß im Bild ('Clip 3') plus den Titel aus der Zeitleiste
- Ergebnis ist nach Clip-Nummer sortiert (komplettes Video zuerst)
- Zeitleiste: neuer Knopf '▶ Ansehen' springt zum passenden Clip und spielt ihn ab
- Nach 'Neu drehen' ist die alte Fassung grau als 'ältere Fassung' markiert
- Galerie-Suche findet auch 'clip 3' oder den Clip-Titel

## 1.7.5 (21.11.2026)

- Fehler behoben: Render-Abbruch 'visual timecode ... is malformed' – Zeitangaben, die die KI in die Beschreibung schreibt ('At 7.0s', '[Shot 2]'), werden vor dem Prüfen automatisch entfernt
- Prompt-Check zeigt solche Zeitangaben rot (mit 🔧); Claude- und Gemini-Auftrag verbieten sie ausdrücklich

## 1.7.4 (21.11.2026)

- Fehler behoben: 'Asset has not been imported into the backend' – eine bei Maestro liegende, aber nicht übernommene Datei wird jetzt fertig übernommen statt als gültig angesehen
- Bei diesem Fehler einmal automatisch neu versuchen

## 1.7.3 (21.11.2026)

- Fehler behoben: Endlosschleife 'Hochgeladene Dateien unbekannt, lade neu hoch' – neu hochgeladen wird nur noch einmal und nur bei 'Asset not found'
- Lehnt Maestro die Anfrage ab, steht jetzt Maestros genaue Fehlermeldung im Log statt 'maximum recursion depth exceeded'

## 1.7.2 (19.11.2026)

- Claude- und Gemini-Auftrag enthalten die neuen Regeln für Requisiten, Ort und Szenenübergabe (Requisiten-Status über alle Clips, 'Final state:' je Shot, fester Ort, Positionsverlauf in konzept.motive)
- Antwortbeispiel zeigt 'Final state:' und den Requisiten-Verlauf
- Konzept übernimmt Figuren jetzt auch als Text ('Tom: …') – vorher gingen sie bei Claude/Gemini verloren
- Prompt-Check: Widerspruch 'hält/liegt' nur noch beim selben Gegenstand und nicht in 'Final state'-Sätzen

## 1.7.1 (19.11.2026)

- Song-Abschnitte viel genauer: aus den Suno-Abschnitten ([Intro], [Verse 1], [Chorus] …) und den Whisper-Zeiten statt aus Maestros grober Beat-Analyse
- Instrumentale Teile (z. B. Beat Drop) landen in der passenden Lücke; ≈ markiert geschätzte Zeiten
- ▶ zum Reinhören in jeden Abschnitt
- Ohne Liedtext: jeder Maestro-Clip einzeln wählbar statt grober Blöcke

## 1.7.0 (19.11.2026)

- Song-Abschnitte: Maestro erkennt Intro, Strophen, Refrains …; nur gewählte Abschnitte werden verfilmt und zu einem Video zusammengefügt
- Der Assistent schneidet die Auswahl mit ffmpeg aus dem Song (kurze Blende an den Nahtstellen) – Bild und Ton bleiben synchron
- Liedtext-Timing wird aus dem ganzen Song auf die Auswahl umgerechnet (auch mit Gesangsspur)
- Abschnitte und Auswahl werden mit dem Projekt gespeichert; die Analyse wird zwischengespeichert

## 1.6.0 (19.11.2026)

- Planen mit Gemini: zusätzlich zu Claude – Auftrag nach deiner Gemini-Vorlage, öffnet gemini.google.com, Antwort einfügen und übernehmen
- Vorlage automatisch mit Projektdaten, Figuren, Orten, Maestros Referenz-Zuordnung und allen Clips/Zeitfenstern gefüllt; Regel 8 gegen unbenannte Personen ergänzt
- Antwort-Leser verträgt jetzt auch //-Kommentare im JSON

## 1.5.0 (18.11.2026)

- 🔧 Automatisch korrigieren: pro Hinweis oder alle Stellen eines Clips mit einem Klick
- Korrigiert werden Personen nebeneinander, Lachen/Stimmen in der Geräuschkulisse, Lippenbewegung ohne Dialog, Schrift im Bild, gekippte Kamera, Zitate und (mit Ollama) deutsche Beschreibungen
- Dialoge bleiben unangetastet; jede Änderung wird angezeigt und ist rückgängig zu machen
- Danach wie gewohnt 'Änderungen prüfen lassen' – erst dann geht der geänderte Prompt an Maestro

## 1.4.1 (18.11.2026)

- Prompt-Check markiert die betroffenen Stellen direkt im Prompt (rot/gelb hinterlegt)
- Klick auf einen Hinweis springt zur Stelle im Prompt und markiert sie
- Markierungen wandern beim Bearbeiten mit und werden nach der Sofort-Prüfung aktualisiert

## 1.4.0 (18.11.2026)

- Testlauf: einen einzelnen Clip als Probe rendern – kleinste Auflösung im gleichen Format, optional auf 5 s gekürzt
- Clips mit Dialog sind markiert und vorausgewählt; auch hier erst Tabelle, dann OK
- Fortschritt und fertiger Probeclip direkt auf der Freigabe-Seite; der Hauptplan bleibt unverändert
- Testläufe verbessern die Renderzeit-Schätzung

## 1.3.0 (17.11.2026)

- Planen mit Claude (kostenlos): Auswahl 'Planen mit: Claude' – der Assistent baut einen fertigen Auftrag, kopiert ihn und öffnet claude.ai; Claudes Antwort einfügen und übernehmen
- Claude schreibt Regie-Konzept und alle Clips in einer Nachricht; Dialoge, Stimmen, Format-Sätze und Prompt-Check ergänzt der Assistent wie bei Ollama
- Verständliche Fehlermeldungen, wenn die Antwort unvollständig ist oder Clips fehlen
- Planer-Auswahl wird mit dem Projekt gespeichert

## 1.2.0 (17.11.2026)

- Prompt-Check vor der Freigabe: 🔴/🟡 Hinweise unter jedem Prompt (Personen nebeneinander im Hochformat, Lachen/Stimmen in der Geräuschkulisse, deutsche Bildbeschreibung, Schrift im Bild, gekippte Kamera, unbenannte Personen, zu viel Dialog, zu viele Shots, widersprüchliches Endbild)
- Beim Bearbeiten eines Prompts wird sofort neu geprüft; Zusammenfassung über der Shotliste
- Darsteller-Bibliothek: Figuren mit ★ für alle Projekte merken (Bild, Name, Beschreibung, Stimme) und per Klick einsetzen

## 1.1.0 (17.11.2026)

- Projekt speichern / öffnen / neu: alle Eingaben (Art, Song, Story, Drehbuch, Besetzung inkl. Namen, Rollen und Stimmen, Format, Auflösung, Titelkarten) werden gespeichert und wieder ins Formular geladen
- Automatisches Speichern beim 'Plan erstellen lassen'
- Ältere Projekte mit Plan lassen sich ebenfalls öffnen (Eingaben werden aus dem Plan übernommen)
- Warnung, wenn ein gespeichertes Bild nicht mehr im Medienordner liegt

## 1.0.3 (16.11.2026)

- Galerie: Knopf '🗑 Löschen' an jedem Video/Bild – nach Rückfrage in den Windows-Papierkorb (wiederherstellbar), samt Maestro-Infodatei

## 1.0.2 (16.11.2026)

- Modell-Download: Maestro 4.1.1 blockiert ihn über die Agent-Schnittstelle (Maestro-Fehler) – statt der kryptischen Meldung steht jetzt, wo man das Modell in Maestro selbst lädt
- Nachdreh 'Übernehmen' (Rejoin): gleicher Maestro-Fehler wird verständlich erklärt

## 1.0.1 (16.11.2026)

- Fehler behoben: Modell-Download in der Werkstatt scheiterte mit 'request_id must be a non-empty string'

## 1.0.0 (16.11.2026)

- Neue Seite 'Werkstatt' für Maestros Zusatzfunktionen
- Funktionen prüfen: zeigt installierte Modelle für Stimmen, Bildbearbeitung, Bilderzeugung und Titelkarten; fehlende Modelle per Knopf von Maestro herunterladen lassen
- Stimme erzeugen (Qwen3 Voice Design): Stimme auf Deutsch beschreiben, Probesatz eingeben – die Stimmprobe landet im Ordner Stimmen
- Bild bearbeiten (FLUX 2 Klein u. a.): Referenzbild ändern, z. B. Outfit; optional als sauberes Ganzkörper-Referenzbild
- Titelkarten: Vor- und Abspann mit exaktem Text, Stil, Farben und Dauer werden von Maestro gerendert und an den Film gehängt
- Auch in der Werkstatt gilt: erst Einstellungstabelle, dann OK

## 0.9.12 (15.11.2026)

- Hochformat: Shot 1 beginnt mit 'Upright vertical portrait shot'; zwei Personen werden nie 'nebeneinander' gestellt, sondern voreinander in der Tiefe (über die Schulter) – gegen gedrehte Bilder
- Gegen zusätzliche Personen: jeder Clip sagt, dass jede Figur genau einmal vorkommt und niemand dazukommt
- Lachen, Kichern, Glucksen werden aus der Geräuschkulisse entfernt (erzeugten fremde Stimmen/Personen)
- Knopf 'Text einblenden' mit ✎ statt eines Zeichens, das Windows nicht anzeigt

## 0.9.11 (15.11.2026)

- Stimmproben, zweiter Fix: Maestro sucht den Figurennamen in der Rolle der Audio-Referenz – sie heißt jetzt 'the voice of Tom' (wie in Maestros eigenem Director) statt nur 'voice'

## 0.9.10 (15.11.2026)

- Fehler behoben: 'reference binding is ambiguous … voice reference' – Bilder und Stimmproben tragen jetzt den Figurennamen als character_name, darüber verknüpft Maestro Stimme und Gesicht
- Stimmen-Auswahl zeigt nur Dateien aus dem Ordner 'Stimmen' (und Unterordnern)
- Song- und Gesangsspur-Auswahl beim Musikvideo blendet den Ordner 'Stimmen' aus

## 0.9.9 (15.11.2026)

- Stimmproben: in der Besetzung pro Figur eine Audiodatei als Stimme wählen (Kurzfilm); Anzeige der Länge mit Prüfung und ▶ Anhören
- Stimmen gehen als Maestro-Audio-Referenz (voice) mit dem Figurennamen hinein; Dialog-Format: Tom (S1) says in the voice referenced from <Audio 1>, …
- Texteinblendung: '✎ Text einblenden' an jedem Video in Galerie und Ergebnis – Text, Position, Start, Dauer, Farbe, Größe; ffmpeg schreibt ihn sauber ins Video (neue Datei _text.mp4)
- Drehbuch-Zeilen 'Text: …' gehen nicht an H3, sondern werden für die Einblendung vorgemerkt
- Einstellungen: Pfad zu ffmpeg (sonst automatische Suche in Pinokio und Maestro)

## 0.9.8 (15.11.2026)

- Dialogszenen: Figuren schauen sich beim Sprechen an (Blickkontakt, Dreiviertelprofil oder über die Schulter) statt in die Kamera

## 0.9.7 (15.11.2026)

- Dialoge im offiziellen H3-Format mit Sprecher-IDs: Tom (S1) says, <d>[German] …</d>
- Keine Stimmen, Gemurmel oder Gespräche mehr in der Geräuschkulisse (wurden zu unverständlichem Gerede)
- Wörtliche Rede in der Bildbeschreibung wird entfernt; nur die Drehbuch-Dialoge werden gesprochen
- Jeder Kurzfilm-Clip sagt ausdrücklich: nur die geschriebenen Zeilen werden gesprochen bzw. niemand spricht
- Eine Dialogsprache pro Clip (kurze Zeilen wie 'Oh.' wurden sonst als Englisch erkannt)

## 0.9.6 (15.11.2026)

- Prompts werden immer auf Englisch an Maestro gegeben: schreibt die KI auf Deutsch, wird automatisch übersetzt (Dialoge bleiben wörtlich)
- Neue Regeln: Kamera bleibt gerade (kein Kippen/Drehen, gegen schräge Bilder im Hochformat), wiederkehrende Requisiten in jedem Clip gleich beschreiben, max. 1–2 Handlungen pro Shot
- Warnung bei zu vielen Szenen für die Filmlänge und bei gewünschten Texteinblendungen (kann H3 nicht zuverlässig)
- Drehbuch-Umschreiben lässt Texteinblendungen weg und hält die Kamera einfach

## 0.9.5 (15.11.2026)

- Drehbuch-Vorlagen: Gespräch, Action, Werbespot – mit den Namen aus der Besetzung
- Neuer Knopf 'Text ins Drehbuch-Format umschreiben': Ollama macht aus freiem Text nummerierte Szenen und 'Name: Text'-Dialoge, passend zur Filmlänge
- Wörtliche Rede wird übernommen; eigene Dialoge schlägt die KI nur mit Haken 'KI darf Dialoge vorschlagen' vor
- Warnung bei zu viel Dialog und bei Figuren ohne Referenzbild; 'Rückgängig' holt den alten Text zurück

## 0.9.4 (15.11.2026)

- Schutz 1: Vor dem Planen prüft der Assistent, ob Maestro noch rendert (auch in Maestro selbst gestartete Aufträge) und bricht mit klarer Meldung ab
- Warnung, wenn Maestro sein Videomodell nach einem Render noch im Grafikspeicher hält (Tipp: in Maestro im Bereich System auf Unload klicken)
- Schutz 2: Ollama wird vorgeladen; der Assistent meldet sofort, ob es auf der Grafikkarte oder (langsam) auf dem Prozessor läuft
- Lebenszeichen: Bei langen Ollama-Antworten erscheint jede Minute eine Meldung im Log, statt dass es scheinbar hängt

## 0.9.3 (15.11.2026)

- Kurzfilm-Drehbuch: Szenen nummeriert, Dialoge darunter als 'Name: Text' (Name wie in der Besetzung)
- Dialoge werden nicht mehr von der KI geschrieben, sondern wörtlich in den passenden Clip gesetzt (Format Name says, <d>[German] …</d>)
- Verteilung nach Sprechzeit (2,8 Wörter/s, max. 85 % eines Clips); Warnung, wenn ein Clip zu viel Text hat
- Die KI inszeniert die Sprecher gut sichtbar (Gesicht und Mund frei), der Zuhörer reagiert
- Anzeige unter dem Drehbuch: Szenen, Dialogzeilen, Sprechzeit, unbekannte Namen
- Konzept- und Freigabetabelle zeigen die Dialoge je Shot (💬)

## 0.9.2 (15.11.2026)

- Neue Besetzungsliste: ausgewählte Bilder werden als Figur 1, Figur 2 … (bzw. Ort 1, Stil 1) durchnummeriert
- Pro Figur: eigener Name, Art (Figur, Ort/Szene, Stil) und optional 'Wer ist das?' (z. B. Anführer, Sänger)
- Reihenfolge per ▲▼ änderbar, ✕ entfernt; Hinweis bei doppelten Namen
- Die Beschreibung der Figuren fließt ins Regie-Konzept und in alle Shot-Prompts ein

## 0.9.1 (15.11.2026)

- Neue Projekte werden ohne Maestros 'Seamless' angelegt – sonst lehnt Maestro bei H3 Fused das Nachdrehen einzelner Clips ab
- Verständliche Fehlermeldungen beim Nachdrehen

## 0.9.0 (14.11.2026)

- Neu: einzelnen Clip nachdrehen – Knopf '🎬 Neu drehen' in der Zeitleiste, sobald das Video fertig ist
- Maestro prüft den Clip vorher und zeigt einen Kontaktbogen mit 5 Standbildern
- Problem auswählen und beschreiben; die KI passt den Prompt gezielt an (oder selbst bearbeiten)
- Vorher/Nachher-Vergleich; erst nach 'Übernehmen' wird das Video mit dem neuen Clip neu geschnitten
- Sicherheitsgrenze: höchstens 3 Nachdrehs pro Clip und 12 pro Projekt (Maestros Nachdreh-Budget)

## 0.8.5 (14.11.2026)

- Hochformat (9:16, 3:4): Prompts verlangen ausdrücklich ein aufrechtes, nicht gedrehtes Bild; keine breiten Reihen oder seitlichen Kamerafahrten mehr
- Regie-Konzept: Figuren nur Personen, Orte/Motive als Stichworte, Höhepunkt am Schluss, Bildideen passend zum Hochformat
- Render-Status zeigt nach dem Ende 'Clip 5 von 5' statt '– von 5'
- Hinweis zum Arbeitsspeicher erklärt jetzt, dass Maestro den RAM absichtlich reserviert

## 0.8.4 (14.11.2026)

- Render-Status: fertige Clips werden jetzt erkannt (Maestro meldet das nicht immer), Zeitleiste färbt sich grün
- Fertige Clips erscheinen schon während des Renderns im Ergebnis-Kasten zum Ansehen
- Restzeit wird selbst geschätzt, wenn Maestro keine liefert
- Warnung, wenn der Arbeitsspeicher über 95 % liegt
- Liste der gespeicherten Projekte wird beim Öffnen der Render-Seite aktualisiert

## 0.8.3 (14.11.2026)

- Liedtext-Zuordnung verzeiht Hörfehler (unscharfer Wortvergleich)
- Zeilen vor/nach den erkannten Stellen werden im Gesangstempo geschätzt und mit 🎤≈ markiert
- Suno-Musikanweisungen in Klammern (Instrumente, BPM …) zählen nicht mehr als gesungene Zeilen
- Hört Whisper wenig, folgt automatisch ein zweiter Durchgang mit Gesangs-Erkennung (VAD); das bessere Ergebnis zählt
- Fortschritt zeigt, was Whisper verstanden hat

## 0.8.2 (14.11.2026)

- Behoben: Whisper-Modell-Download scheiterte an fehlenden Windows-Rechten (WinError 1314) – Modelle liegen jetzt als normale Dateien in modelle/whisper
- Whisper weicht nur noch bei echten Grafikkarten-Fehlern auf den Prozessor aus
- Suno-Hinweise wie [Deep Roaring Vocals] gelten nicht mehr als eigener Song-Abschnitt
- Nicht erkannte Liedzeilen werden nur noch in plausible Lücken verteilt, statt sie Shots falsch zuzuordnen
- Anzeige der NVIDIA-Dateien in den Einstellungen korrigiert

## 0.8.1 (14.11.2026)

- Behoben: Whisper wurde nicht gefunden – Maestro hat es in der Umgebung env-sol, nicht in env

## 0.8.0 (14.11.2026)

- Prompts folgen jetzt Maestros offiziellem H3-Leitfaden (aus dem Maestro-Quellcode): 1-3 Kameraeinstellungen pro Clip mit [Shot N] und Zeitmarken, klares Endbild, Kontinuität über Schnitte
- Maestros Referenz-Zuordnung (wer ist welches Bild) wird an die KI übergeben, damit Figurennamen stimmen
- Kurzfilm: Dialoge in Maestros Dialog-Format (<d>[German] …</d>) und eigener Geräusch-Teil (Soundscape)
- Whisper nutzt jetzt Maestros eigenes Python – Maestro bringt faster-whisper schon mit, keine Installation mehr nötig
- Neu: Whisper-GPU-einrichten.bat lädt nur die NVIDIA-Dateien in den Programmordner (cuda-libs), ohne irgendein Python zu verändern
- Einstellungen zeigen, woher Whisper kommt und ob die GPU-Dateien da sind

## 0.7.2 (14.11.2026)

- Whisper bekommt eine eigene Python-Umgebung (Ordner whisper-env): kein Konflikt mit deinem System-Python
- Installer sucht automatisch ein passendes Python (3.10 bis 3.13, 64 Bit) und installiert nur fertige Pakete – kein Kompilieren mehr (behebt den Fehler 'Failed to build av')
- Klare Meldung, falls kein passendes Python vorhanden ist

## 0.7.1 (14.11.2026)

- Whisper auf der Grafikkarte: findet die NVIDIA-Dateien (cuBLAS, cuDNN) automatisch – aus den pip-Paketen oder aus Maestros PyTorch
- Whisper-installieren.bat installiert jetzt auch die NVIDIA-Dateien für die GPU
- Neuer Knopf in den Einstellungen: 'Grafikkarte für Whisper testen'

## 0.7.0 (14.11.2026)

- Regie-Konzept als eigener Schritt: Grundidee, Story-Bogen, Look, Orte, Figuren, Motive und Idee je Shot – vor den Prompts prüfbar und änderbar
- Liedtext-Timing mit Whisper (lokal, kostenlos): jede Zeile bekommt ihre genaue Zeit, jeder Shot die Zeile, die gerade gesungen wird
- Optional Gesangsspur aus den Suno-Stems wählbar für genaueres Timing
- Suno-Text wird automatisch zerlegt: Textzeilen, Abschnitte ([Verse], [Chorus] …) und Style-Angabe; eigenes Feld für den Suno-Style
- Refrains werden erkannt (Chorus 1, 2 …) und können ein wiederkehrendes Bildmotiv bekommen
- Freigabe-Tabelle zeigt je Shot die gesungene Zeile 🎤 und die Konzept-Idee 💡
- Neue Einstellungen: Whisper an/aus, Modell, GPU/CPU, Sprache; Konzept-Schritt abschaltbar
- Whisper-installieren.bat zum einmaligen Einrichten

## 0.6.0 (13.11.2026)

- Neue Projektart Kurzfilm (neben Musikvideo): eigene Story ohne Song
- Länge frei wählbar (5 bis 300 Sekunden) mit Vorlagen; Maestro teilt den Film in Shots auf
- Szenenliste: eine Szene pro Zeile, wird gleichmäßig auf die Shots verteilt; Dialoge in Anführungszeichen möglich
- Eigener Regie-Prompt für Kurzfilme: erzählt die Story Shot für Shot weiter, inklusive Ton und Geräuschen
- Freigabe-Tabelle zeigt Projektart und die Szene je Shot

## 0.5.0 (13.11.2026)

- Auslastungsanzeige auf der Render-Seite: CPU, RAM, GPU und VRAM mit Balken, Farbe und Verlauf der letzten 3 Minuten
- Anzeige, welches Modell gerade im Grafikspeicher liegt
- Werte kommen direkt von Maestro und werden alle 3 Sekunden aktualisiert (nur solange die Render-Seite offen ist)

## 0.4.0 (13.11.2026)

- Neuer Reiter Galerie: alle Videos und Bilder aus Maestro mit Vorschau, Abspielen und Herunterladen
- Filter: nur eigene Projekte, nur komplette Videos, nur Videos oder Bilder; Suche im Dateinamen
- Knopf 'Im Ordner zeigen' öffnet den Windows-Explorer direkt bei der Datei
- Render-Seite zeigt fertige Clips und das komplette Video direkt zum Ansehen und Herunterladen
- Liedtext-Feld nimmt den kompletten Suno-Text (mit [Verse]/[Chorus] und Style); die KI ordnet die Textstelle über die Position im Song zu

## 0.3.0 (13.11.2026)

- Render-Status komplett auf Deutsch: was Maestro gerade macht, mit kurzer Erklärung
- Fortschrittsbalken, aktueller Clip, Rechenschritt und Restzeit (Schätzung von Maestro)
- Zeitleiste des Songs: fertige, laufende und offene Clips farbig, dazu Tabelle
- Originalmeldungen von Maestro unter 'Technische Details' einklappbar
- Status wird alle 10 Sekunden aktualisiert

## 0.2.0 (13.11.2026)

- Auflösung als Auswahlliste mit allen H3-Werten aus Maestro, passend zum gewählten Format
- Neue Formate: 4:3, 3:4 und 21:9 (dazu 16:9, 9:16, 1:1)
- VRAM-Ampel neu: basiert auf Maestros eigener Empfehlungstabelle (GPU-Speicher, RAM, Auflösung, Modell)
- Ampel direkt bei der Auflösungswahl; Vorauswahl ist die größte grüne Auflösung
- VRAM und RAM unter Einstellungen eintragbar (Standard 8 GB / 32 GB)

## 0.1.1 (13.11.2026)

- Render-Status für Director-Musikvideos wird jetzt über den Pipeline-Status abgefragt (vorher 404-Meldungen im Maestro-Log)
- Anzeige von Phase und Fortschrittsmeldung; erkennt auch abgestürzte oder unterbrochene Pipelines

## 0.1.0 (13.11.2026)

- Erste Version: Steuerung von Maestro 4.1 über die eingebaute Agent-Access-Schnittstelle (Local MCP)
- Musikvideo-Ablauf: Song + Figuren hochladen, Maestro analysiert Beat und Abschnitte
- Ollama (qwen3:8b) schreibt pro Shot einen englischen Prompt mit deutscher Übersetzung
- Maestro prüft den Plan, Freigabe-Tabelle mit VRAM-Ampel und Renderzeit-Schätzung
- Rendern erst nach Haken und Bestätigung; Ollama wird vorher entladen
- Projekte und Presets (JSON mit Datum) werden gespeichert, Render-Status wird verfolgt
