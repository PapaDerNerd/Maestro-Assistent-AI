# Übergabe an Codex · Stand 27.12.2026, Test Z3

Die letzte Übergabe war vom 26.12.2026 (Test T, `dd9a671`). Dieses Dokument ersetzt sie. **Auftrag: durchsehen und Meinung sagen, noch nichts umbauen.** Die Fragen stehen in Abschnitt 5.

## 1. Wo wir stehen

| Was | Stand |
|---|---|
| Repository | `PapaDerNerd/Maestro-Assistent-AI` |
| Veröffentlicht | **2.3.1**, Branch `ai-web-v1` |
| Entwicklung | **`feature/2.4.0`**, Test Z3 (`ec80459`), enthält 2.3.1. Noch kein Pull Request |
| Tests | 538 lokal grün, CI grün (Windows, Python 3.10 und 3.12) |
| Maestro beim Nutzer | 4.6.1, RTX 4060 mit 8 GB, 32 GB RAM |
| Tester | einer mit 16 GB, ein weiterer mit RTX 4070 (12 GB, Pika Flex) |
| Veröffentlichung 2.4 | offen, nur nach ausdrücklichem „veröffentlichen“ des Nutzers |

Einstieg:

```
git fetch
git switch feature/2.4.0
git pull
git diff dd9a671..HEAD
```

Protokoll aller Testfassungen: `docs/Test-2.4.md`. Fassung für Nutzer: `CHANGELOG.md`.

## 2. Neu seit Test T

| Test | Inhalt | Dateien |
|---|---|---|
| U | Festes Aussehen für einen Gegenstand in allen Clips. Schwache Konzepte erkennen (gleiche Ideen, zu viele Orte) und einmal neu versuchen. Whisper-Standard `large-v3-turbo` | `gegenstand_look.py`, `konzept.py` |
| V | Keine Disco- und Neonlichter, wenn sie nicht zum Ort passen. Gesungene Zeilen bleiben beim Korrigieren wortgleich. Ein einzelner Aussetzer von Maestro macht einen laufenden Film nicht mehr „verwaist“ | `licht.py`, `render.py`, `pruefung.py` |
| W | Clip- und Filmlänge aus dem Dialog berechnen, Übergabe an Maestro über `director_max_shot_frames` | `cliplaenge.py`, `planung.py` |
| X, Y | `START.bat` überspringt den leeren Python-Platzhalter von Windows. Auf Wunsch lädt sie ein eigenes Python (feste Version, SHA-256 geprüft) | `python-finden.bat`, `python-laden.bat` |
| Z | Ein falsch gehörtes Wort im Intro verschiebt die erste Liedzeile nicht mehr. „Plan erstellen“ bleibt grau, bis alles Nötige da ist | `suno.py`, `static/index.html` |
| Z2 | Dialog verteilt sich auf alle Clips einer Szene, vorher landete er bei kurzen Clips komplett im letzten. Auswahl „Möglichst lange Clips“ | `drehbuch.py`, `cliplaenge.py` |
| Z3 | Beim Öffnen eines Projekts stimmen Auflösung, Auflösungsleiste und Modell wieder | `static/index.html` |

## 3. Was wir über H3 gelernt haben

- H3 Fused rechnet mit `guidance_scale` 1.0. **Ein Negativ-Prompt hat dort keine Wirkung.** Verneinte Dinge im Prompt („the neon tubes are unlit“) kamen sogar ins Bild.
- Fehler im Referenzbild ziehen sich durch alle Clips. Ein Drachenkopf, der im Bild zum Deck schaute, saß überall falsch. Mit neuen Bildern stimmt er.
- Viele Clips beginnen 1 bis 2 s lang mit einer nicht bestellten Totalen.
- Geplante Schnitte kommen oft 1,7 bis 3 s zu spät.
- Feuerstelle und Tisch an derselben Stelle verschmelzen. Räumlich getrennt beschrieben, klappt es besser.
- Ein kurzer Name wie „the drinking horn“ reicht nicht. H3 malte einen Kelch, bis die volle Beschreibung in jedem Clip stand.

## 4. Aktueller Prüffall: „Skal to the Gods Nordlicht“

Musikvideo mit Geschichte, 21 Clips, 960x544, gut 3 Stunden Renderzeit. Geprüft von Claude anhand von Standbildern, der Nutzer hat noch nicht abgenommen. Ton und Lippen sind nicht geprüft.

- Gut: Schiff, Drachenkopf, Rudern, Horn, Licht, Figur.
- Clips **1, 10 und 16** werden gerade neu gedreht: leeres Deck am Anfang, Bierkrüge füllen sich von selbst, das Boot wird am Ende zu einem größeren Schiff.
- „Dam Dam Dudi“ ist abgeschlossen. Der automatische Schnitt nach Gehör für den Geigeneinsatz ist nicht gebaut.

## 5. Fragen an Codex

Bitte jeweils mit Datei und Zeile, einem konkreten Beispiel und der Einschätzung „vor 2.4 nötig“ oder „kann warten“.

1. **Clip-Länge (`cliplaenge.py`, `planung.kontext_holen`):** Gibt es Fälle, in denen Berechnung, `drehbuch.verteilen` und `handlung.verteilen` verschiedene Clips erwarten? Ist es richtig, für die Länge über Maestros Grenze zu gehen und nur zu warnen? Ein echter Render mit diesem Parameter steht noch aus.
2. **Dialogverteilung (`drehbuch.verteilen`):** Reicht die Korrektur aus Z2 auch bei sehr langen Zeilen und mehreren Szenen pro Clip?
3. **Lichtregel (`licht.py`):** Streicht sie etwas, das ein Nutzer wirklich wollte, zum Beispiel bei Clubszenen, Schildern oder Science-Fiction?
4. **Eigenes Python (`python-laden.bat`, `python-finden.bat`):** Sicherheit, Pfade mit Leer- und Sonderzeichen, Abbruch mitten im Download, Verhalten beim Update des Assistenten.
5. **Update von 2.3.1 auf 2.4.0:** Was könnte bei bestehenden Projekten oder Einstellungen brechen? Dieser Weg ist noch nicht am Stück getestet.
6. **Testlücken:** `tests/test_test_z3.py` prüft nur den Quelltext der Seite, nicht ihr Verhalten. Was sollte vor der Veröffentlichung noch wirklich durchgespielt werden?
7. **Gesamturteil:** Ist 2.4 aus deiner Sicht reif für einen Pull Request? Was sind die drei größten Risiken?

## 6. Bekannt und offen

- `nebenfigur_uebersetzen` erfindet Gegenstände dazu („all hold axes or spears“), die im deutschen Text nicht stehen.
- Der zweite Konzeptversuch aus Test U und die Lichtregel sind nicht mit echtem Ollama geprüft.
- „Laden“ in der Planliste füllt die Projektseite nicht, nur „Öffnen“ tut das.
- Die Modellliste füllt sich erst nach „Verbindung testen“.
- Für 2.4 fehlen noch README, Release-Text und ein Abschnitt mit bekannten Grenzen.

## 7. Geplant nach 2.4 (Meinung willkommen, nichts davon ist beauftragt, außer Punkt 1)

1. **2.5: LM Studio und Strata** neben Ollama, vom Nutzer für 2.5 bestätigt. Ein gemeinsamer Anschluss für OpenAI-kompatible Server. Beide lassen sich vor dem Render per Befehl entladen (Strata: `POST /unload`, LM Studio: `POST /api/v1/models/unload`). Strata prüft ein JSON-Schema nur nachträglich, erzwingt es aber nicht.
2. **Vlog-Modus mit LTX-2.5:** Eine Person spricht in die Kamera. Stimme per TTS als Tonspur, ein oder mehrere Startbilder, Clips bis etwa 20 s (Angabe eines Testers, 1080p, 16 GB). Die Steuerung über Agent Access ist ungeprüft.
3. **Storyboard** mit einem Startbild je Clip, auch als Grundlage für LTX in Kurzfilmen.

## 8. Feste Regeln

- **Kein Render ohne ausdrückliche Freigabe des Nutzers.** Jede spätere Änderung wieder auflisten und bestätigen lassen.
- **Kein Merge nach `ai-web-v1` und keine Veröffentlichung** ohne sein „veröffentlichen“.
- Maestro nur über Agent Access steuern, Rechte `observe`, `generate`, `manage`. Kein admin, keine Klick-Automatisierung.
- Python 3.10 oder neuer, nur Standardbibliothek.
- Neue Texte zweisprachig: `werkzeuge/uebersetzung_seite.tsv` und `uebersetzung_server.tsv`, danach in `werkzeuge` `python3 en_bauen.py`.
- Jede Testfassung bekommt Einträge in `static/versionen.js` (deutsch und englisch), `CHANGELOG.md` und `docs/Test-2.4.md`.
- Keine Client-ID, Schlüssel oder privaten Pfade ins Repository.
- Der Nutzer ist kein Programmierer: verständlich antworten, Fehler offen nennen.

## 9. Zusammenarbeit

Claude und Codex arbeiten nicht gleichzeitig an `feature/2.4.0`. Sollst du später etwas ändern, dann auf einem eigenen Branch ab `feature/2.4.0`, zum Beispiel `codex/2.4-…`. Der Nutzer entscheidet, wer welchen Punkt übernimmt.
