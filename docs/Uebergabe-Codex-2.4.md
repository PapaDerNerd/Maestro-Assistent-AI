# Übergabe an Codex · Stand 26.12.2026

Codex hat zuletzt am 22.12.2026 mit `61b85be` (2.3.0 Test B5b, PR #16) gearbeitet. Danach hat Claude weiterentwickelt, bisher 75 Commits. Dieses Dokument nennt alles, was seitdem dazugekommen ist.

## 1. Wo wir stehen

| Was | Stand |
|---|---|
| Repository | `PapaDerNerd/Maestro-Assistent-AI` |
| Veröffentlicht | **2.3.1**, in `ai-web-v1` |
| Entwicklung | **`feature/2.4.0`**, aktuell Test T. Enthält 2.3.1 vollständig. Es gibt noch keinen Pull Request |
| Maestro beim Nutzer | 4.6.1, RTX 4060 mit 8 GB, 32 GB RAM |
| Tests | 512, lokal grün mit Python 3.10 und 3.13 |
| Veröffentlichung 2.4 | offen, nur nach ausdrücklichem „veröffentlichen“ des Nutzers |

Einstieg: `git fetch && git switch feature/2.4.0`, danach `git diff 61b85be..HEAD`. Nicht auf `feature/2.3.0` weiterarbeiten.

Ausführliche Protokolle: `docs/Test-B6.md` (2.3.0 ab B6) und `docs/Test-2.4.md` (2.4.0, Test A bis T). `CHANGELOG.md` enthält die Fassung für Nutzer.

## 2. Neu seit B5b

### 2.3.0 (23.12.2026, veröffentlicht)
- **Bewegungen ohne Handarbeit** (`kurzregie.py`): Das Drehbuch wird in Teilsätze zerlegt. Reihenfolge und Dialoge kommen direkt daraus, Easy fragt nur bei unklaren Stellen nach. Baut auf der Handlungsliste aus B2 bis B5 auf.
- **Nahtlose Kurzfilme** (`kette.py`, `nahtlos.py`): Clip 1 mit Referenzbildern, jeder weitere Clip ab dem letzten Bild des vorigen (Maestro `video.frames`). Jeder Clip ist ein eigener Auftrag. Einzelne Clips lassen sich neu drehen.
- **Stimmen angleichen** (`stimmen.py`): gleiche Stimme je Figur im fertigen Film.
- **Ortswechsel nach draußen** (`aussen.py`), feste Bildseiten und Plätze, genau ein Auftritt je Figur.
- **Deutsche Eingaben** bei Ort, Ausrüstung und Positionen (`eingaben_en.py`).
- **Bildgruppen** in Galerie und Bildauswahl (`bildgruppen.py`), Sperrfenster beim Rendern, **fester Datenordner** für alle Versionen (`datenordner.py`).

### 2.3.1 (23.12.2026, veröffentlicht)
- „Bild bearbeiten“ benutzt die Vorlage wirklich.
- Endlosantworten von Ollama werden begrenzt.

### 2.4.0 (in Arbeit)
| Test | Inhalt |
|---|---|
| A bis E | Startbild vor dem Rendern ansehen (`startbild.py`), Zufalls-Drehbuch (`zufall.py`), Speichern auf allen Profi-Seiten, Ortsplan ohne Endloslisten |
| F, G | Vier Kopieraufträge für KI-Chats: Song, Drehbuch, Ortsbild, Plan gegenlesen (`helfer.py`). Fehler aus dem Weihnachtsfilm behoben |
| H | Hände-Prüfung gegen die dritte Hand, deutsche Einzelwörter im Prompt (`haende.py`) |
| I | Neue Videoart **„Bühnenauftritt“** (`buehne.py`): feste Bausteine für Kamera, Licht, Gäste und Instrument |
| J bis N | Bildformat bei Bildern mit C2PA-Daten, Suno-Texte mit unsichtbaren Zeichen, gesungene Refrains, Hinweis auf altes Fenster, letzter Refrain hinter dem Solo |
| O | Profi-Leiste zeigt immer den nächsten Schritt. Bühnenclips ohne „previous clip ended on …“ |
| P, Q | **Gesang heraushören** (`gesang.py`, `gesang_trennen.py`) mit Maestros audio-separator. Knopf „Singen und Spielen mit dem Song abgleichen“ für fertige Videos |
| R | Prüft den Grafikspeicher vor dem Nachdreh. Der vorbereitete Prompt bleibt nach einem Abbruch erhalten |
| S | Sperrbildschirm für Nachdreh-Reihen, neue und bisherige Fassung direkt in der Clipliste |
| T | Geige beginnt mit hartem Schnitt statt Griff zum Ständer, Bühne in jedem Shot genannt, weitere Nachdrehs nach Freigabe (`nachdreh.budget_freigeben`) |

## 3. Belegte Erkenntnisse zu H3 und Maestro

- „the previous clip ended on a …“ und „Cut:“ zeigen am Clipanfang rund 0,7 s das alte Bild.
- Zurückfahren und Seitenfahrten in der Totalen erfinden Räume und Schilder.
- Nennt ein späterer Shot den Ort nicht, kann ein heller Studiohintergrund erscheinen. Vermutete Quelle ist das Figurenbild.
- Der Satz „The small stand beside Rick is empty.“ half bisher gegen die zweite Geige.
- **Zeitmarken für harte Schnitte trifft H3 nicht genau.** In den letzten Clips kam der Schnitt 1,7 bis 3,2 s zu spät. Ein erster Shot von 2,6 s fiel ganz weg.
- Maestro zählt gescheiterte Nachdrehs zum Budget. Ein Budget umfasst bei uns 12 Nachdrehs, höchstens 3 pro Clip.
- „insufficient VRAM“ trat auf, als nebenbei ein Spiel lief.
- LTX-2.5 lief auf der RTX 4060 schneller als H3, dem Nutzer waren Ausdruck und Zuordnung aber zu schwach. **H3 bleibt Standard.**

## 4. Aktueller Prüffall „Dam Dam Dudi“

Bühnenvideo mit 24 Clips, Figur Rick, 960x544. Zehn Clips wurden neu gedreht, fünf davon mit Test T ein weiteres Mal oder erstmals.

- Gut: 17 und 21.
- Noch falsch: **4 und 10** (Geige 2,5 bzw. 3,2 s zu spät, in 10 zusätzlich zwei Geigen) und **23** (geigt schon während der 2,6 s Gesang am Anfang).
- Die Bewertung der letzten fünf Clips stammt aus Standbildern von Claude. Der Nutzer hat sie noch nicht abgenommen.

## 5. Offen

1. **Geigeneinsatz genau treffen.** Vorschlag, noch nicht freigegeben und nicht gebaut: Der Assistent schneidet selbst nach `stimme_zeiten`, statt den Schnitt H3 zu überlassen. Spielszenen brauchen keinen Lippensync, vorhandenes Geigenmaterial kann also die fehlenden Sekunden füllen. Für 4 und 10 reicht das ohne neuen Render. Clip 23 braucht am Anfang zusätzlich eine Gesangsszene.
2. Danach neue Bühnenprompts so planen, dass ein Clip möglichst nur Singen oder nur Spielen enthält.
3. Restliche Abnahme von 2.4, dann Pull Request und Veröffentlichung nach Freigabe.
4. Später, nach 2.4: Warnung bei zu voller Clipzeit, Weiterarbeit nach Neustart, Storyboard, Sprechtext beim Neudrehen ändern. Details in `docs/Test-2.4.md`, Abschnitt „Später“.

Noch nicht an echter Hardware geprüft: Schutz bei vollem Speicher (Test R) und Abbruch eines Startbild-Clips.

## 6. Feste Regeln

- **Kein Render ohne ausdrückliche Freigabe des Nutzers.** Jede spätere Änderung wieder auflisten und bestätigen lassen.
- **Keine Veröffentlichung und kein Merge nach `ai-web-v1`** ohne sein „veröffentlichen“.
- Maestro nur über Agent Access steuern, Rechte `observe`, `generate`, `manage`. Kein admin, keine Klick-Automatisierung.
- Python 3.10 oder neuer, nur Standardbibliothek. CI läuft unter Windows mit 3.10 und 3.12.
- Neue Texte zweisprachig: `werkzeuge/uebersetzung_seite.tsv` und `uebersetzung_server.tsv`, danach in `werkzeuge` `python3 en_bauen.py`.
- Jede Testfassung bekommt Einträge in `static/versionen.js` (deutsch und englisch), `CHANGELOG.md` und `docs/Test-2.4.md`.
- Keine Client-ID, Schlüssel oder privaten Pfade ins Repository.
- Der Nutzer ist kein Programmierer: fertige ZIP liefern, sagen wohin sie gehört, Fehler offen nennen.

## 7. Zusammenarbeit

Claude und Codex arbeiten nicht gleichzeitig an `feature/2.4.0`. Vor jeder Arbeit `git fetch`, eigene Änderungen auf einem eigenen Branch ab `feature/2.4.0`, zum Beispiel `codex/2.4-…`. Der Nutzer entscheidet, wer welchen Punkt übernimmt.
