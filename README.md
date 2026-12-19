# Maestro Assistent AI

[![Tests](https://github.com/PapaDerNerd/Maestro-Assistent-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/PapaDerNerd/Maestro-Assistent-AI/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/PapaDerNerd/Maestro-Assistent-AI?label=Version)](https://github.com/PapaDerNerd/Maestro-Assistent-AI/releases/latest)

**Deutsch** · [English](#english)

Ein lokaler KI-Regieassistent für [Maestro](https://github.com/Blizaine/Maestro) (Pinokio, von Blizaine).
Aus deinem Song oder Drehbuch, deinen Bildern und Figuren plant er ein Musikvideo oder einen Kurzfilm, schreibt die
Prompts, prüft sie und steuert Maestro danach selbst – **ausschließlich über Maestros eingebaute
Agent-Access-Schnittstelle (Local MCP)**, ohne Klick-Automatisierung.

> **Gerendert wird nie ohne dein ausdrückliches OK.** Erst kommt die Übersicht mit allen Einstellungen,
> geschätzter Renderzeit und Grafikspeicher-Ampel, dann dein Häkchen, dann „Rendern starten“.
> Jede spätere Änderung macht die alte Freigabe ungültig.

> **Umgestiegen vom [Maestro Assistent](https://github.com/PapaDerNerd/maestro-assistent)?** Ab Version 1.35.1 holt sich
> der alte Assistent diese Version über „🔎 Auf Update prüfen“ – Projekte, Besetzung, Stimmen und Einstellungen bleiben erhalten.

---

## Inhalt
[Was er kann](#was-er-kann) · [So läuft ein Projekt](#so-läuft-ein-projekt) · [Screenshots](#screenshots) ·
[Voraussetzungen](#voraussetzungen) · [Installation](#installation) · [Updates](#updates) ·
[Tipps für gute Clips](#tipps-für-gute-clips) · [Tests](#tests) · [Hinweise](#hinweise)

## Was er kann

**Planen**
- **★ Easy-Modus** in zehn Schritten oder **Profi-Ansicht** in vier Schritten – beide frei anwählbar, mit gemeinsamen Eingaben.
- **Musikvideo** aus Song und Suno-Text (Liedzeilen-Timing mit Whisper) oder **Kurzfilm** aus einem Drehbuch mit Dialogen.
- **KI-Regie:** analysiert Projekt, Figuren und Bilder, stellt Rückfragen und schlägt einen bearbeitbaren Regieplan vor –
  lokal mit Ollama oder per Kopier-Brücke mit Claude, Gemini oder ChatGPT im Browser.
- **🎨 Stil-Auswahl:** Genre und Stimmung (z. B. Komödie, Sci-Fi, Horror) plus Bild-Look (Realistisch, Anime, 3D-Animation, Retro).
- **Szenenbaukasten:** Tageszeit, Licht, Wetter, Kamera, Bildausschnitt, Übergang, Geräusche – für das ganze Video oder einzelne Szenen.

**Gleichbleibende Figuren, Orte und Requisiten**
- Feste **Steckbriefe** für Figuren und Orte (auch automatisch aus dem Bild), Nebenfiguren mit festem Aussehen.
- **Fester Ortsplan** und **feste Gegenstände**: Jedes Objekt bleibt an seinem Platz.
- **Requisitenverlauf pro Shot:** Wer hält was, wo steht es – Übergaben nur durch sichtbare Handlung, jeder Clip
  beginnt mit dem Endzustand des vorigen.

**Dialoge**
- **Ein Shot pro Dialogzeile** mit Endzustand, geschätzte Sprechzeit (2,8 Wörter/s).
- **Dialogabgleich:** Wortlaut, Reihenfolge, Sprecher und Wiederholungen werden mit dem Drehbuch verglichen.
- Nur die sprechende Figur bewegt den Mund. Hinweis, wenn eine sprechende Figur kein Referenzbild hat.
- Dialogsprache wählbar (Deutsch, Englisch oder automatisch je Zeile) – Regieanweisungen gehen immer auf Englisch an
  Maestro, mit deutscher Übersetzung daneben.

**Prüfen**
- **Promptprüfung** mit Sprachprüfung, Requisiten- und Übergangsprüfung, Kamerahinweisen und automatischer Korrektur.
- Optionaler **Testclip** vor dem großen Render.

**Rendern und danach**
- Rendern, **Nachdreh** einzelner Clips, Zeitleiste, **eigener Schnitt** mit Übergängen.
- **Export** für YouTube und Shorts (FlashVSR 2× auf 1080p, −14 LUFS, Vorschaubild).
- **Werkstatt:** Bild erzeugen, Bild bearbeiten, Stimme erzeugen.
- **📥 Import** von Bildern und Songs per Knopf oder Drag & Drop, **Projekt duplizieren** für Varianten (z. B. Stilvergleich).

**Komfort und Sicherheit**
- **🩺 Einrichtungs-Check** mit Ampel und Lösungsknopf, **Diagnosebericht** ohne Client-ID und private Pfade.
- **Lernende Zeitschätzung** und **⏱ Benchmark**.
- Oberfläche auf **Deutsch oder Englisch**.
- Die lokale Oberfläche nimmt Aktionen nur von ihrer eigenen Seite an (Token pro Start, Host- und Herkunftsprüfung).

## So läuft ein Projekt

| Easy-Schritt | Was passiert |
|---|---|
| 1 · Projekt | Name, Musikvideo oder Kurzfilm, Format 16:9 oder 9:16 |
| 2 · Song oder Drehbuch | Song mit Suno-Text oder Drehbuch mit `Name: Text`-Dialogen |
| 3 · Figuren & Ort | Bilder wählen, Namen und Steckbriefe, Stimmproben |
| 4 · Stil & Technik | Stil, Bild-Look, Modell, Auflösung, Szenenbaukasten |
| 5 · KI-Regie | Analyse, Rückfragen, Regievorschlag |
| 6 · Konzept | Story, Orte, Figuren, Requisitenverlauf – übernehmen |
| 7 · Promptprüfung | Prompts pro Clip prüfen und korrigieren |
| 8 · Testclip | optional, ein einzelner Clip zur Probe |
| 9 · Freigabe | alle Einstellungen, Renderzeit, Ampel – erst nach deinem OK |
| 10 · Ergebnis | Clips, Nachdreh, Schnitt, Export |

## Screenshots

| | |
|---|---|
| ![Easy-Modus](docs/screenshots/01-easy-modus.png) | ![Song und Suno-Text](docs/screenshots/02-easy-song.png) |
| **★ Easy-Modus** – Schritt für Schritt bis zum Rendern | Song wählen, Suno-Text einfügen |
| ![Besetzung](docs/screenshots/03-easy-figuren-ort.png) | ![Freigabe](docs/screenshots/05-freigabe.png) |
| Besetzung mit Figuren- und Ort-Steckbrief | Freigabe mit Grafikspeicher-Ampel und Renderzeit |
| ![Shotliste](docs/screenshots/06-shotliste.png) | ![Zeitleiste](docs/screenshots/07-zeitleiste.png) |
| Englische Prompts für Maestro mit deutscher Übersetzung | Zeitleiste mit Song-Abschnitten und Nachdreh |
| ![Ergebnis](docs/screenshots/04-ergebnis.png) | ![Export](docs/screenshots/08-export.png) |
| Ergebnis mit allen Clips | Export mit FlashVSR 1080p und Lautheit |
| ![Ortsplan](docs/screenshots/09-ortsplan-gegenstaende.png) | ![Einrichtungs-Check](docs/screenshots/10-einrichtung.png) |
| Fester Ortsplan und feste Gegenstände | 🩺 Einrichtungs-Check |

*Die Screenshots stammen aus Version 1.32 – Easy-Modus und Promptprüfung sehen inzwischen anders aus.*

## Voraussetzungen

| Was | Hinweis |
|---|---|
| Windows 10/11 mit NVIDIA-Grafikkarte | entwickelt und getestet mit RTX 4060 (8 GB VRAM), 32 GB RAM |
| [Pinokio](https://pinokio.co) mit **Maestro 4.6** | Modell im Director-Modus: H3 Fused 4-Step (schnell) oder H3 Omni |
| Python 3.10 oder neuer | nur Standardbibliothek, keine zusätzlichen Pakete |
| [Ollama](https://ollama.com) (empfohlen) | Text: `qwen3:8b` · Bild: `qwen3-vl:8b-instruct` |
| ffmpeg | wird bei Pinokio automatisch gefunden |

Der Assistent erkennt deine Hardware (Einstellungen → „🖥 Hardware & Empfehlung“) und schlägt Ollama-Modell,
Auflösung und Clip-Länge vor. Getestet ist die Einstiegsstufe (RTX 4060, 540p); größere Stufen sind Startwerte.

## Installation

1. Neuestes Release öffnen: **[Releases](https://github.com/PapaDerNerd/Maestro-Assistent-AI/releases/latest)** →
   „Source code (zip)“ herunterladen und in einen eigenen Ordner entpacken, z. B. `F:\Maestro Assistent AI`.
2. `Desktop-Verknuepfung.bat` doppelklicken – legt „Maestro Assistent AI“ auf den Desktop. Starten öffnet
   `http://127.0.0.1:8766`.
3. In Maestro (im Browser): **Settings → Agent Access → „Approve on this PC“ → Local MCP einschalten →
   lokalen Client anlegen** mit den Rechten **observe, generate, manage** (kein admin). Die Zeichenfolge nach
   `--client` kopieren.
4. Im Assistenten: **Einstellungen** → Client-ID einfügen, Maestro-Ordner und Medienordner prüfen → Speichern →
   „Verbindung testen“. Der **🩺 Einrichtungs-Check** zeigt, was noch fehlt, mit einem Knopf zur Lösung.
5. Optional: **⏱ Benchmark** laufen lassen, damit die Zeitschätzungen zu deinem Rechner passen.

Deine Einstellungen liegen in `config.json` im Programmordner – diese Datei enthält deine Client-ID, bitte nicht weitergeben.
Kurzanleitung: [`ANLEITUNG.txt`](ANLEITUNG.txt) · Änderungen: [`CHANGELOG.md`](CHANGELOG.md)

## Updates

**Einstellungen → Aktualisieren & Selbsttest → 🔎 Auf Update prüfen.** Der Assistent zeigt Version und Änderungen
des neuesten Releases. Erst nach deinem Klick lädt er `update-X.Y.Z.zip`, vergleicht die **SHA-256-Prüfsumme** mit
GitHub, legt eine **Sicherung** an und startet neu. Projekte, Besetzung und Einstellungen werden nie überschrieben.
Während eines Renders ist das Update gesperrt.

Alternativ: die ZIP von der Release-Seite laden und unter **Einstellungen → Update einspielen** von Hand einspielen.
Prüfsumme unter Windows: `certutil -hashfile update-X.Y.Z.zip SHA256`

## Tipps für gute Clips

Aus vielen Testrenders mit H3:
- **Jede sprechende Figur braucht ein Referenzbild**, am besten zusätzlich eine Stimmprobe – sonst ordnet H3 die Stimme falsch zu.
- **Ein Shot pro Dialogzeile**, jeder mit „Final state“. So bleiben Sprecher, Timing und Requisiten stabil.
- **Jedes Requisit genau einmal** und immer mit demselben englischen Namen („a single red cup“, nicht mal cup, mal glass).
- **Referenzbilder bestimmen den Look stärker als der Stil-Knopf:** Eine Comicfigur bleibt auch bei „Realistisch“ comichaft.
- **Kein Text im Bild** – H3 macht daraus Buchstabensalat. Titel lieber als Titelkarte oder Einblendung.
- Kurze, widerspruchsfreie Geräuschkulisse ohne ungefragte Musik.

## Tests

`TESTS.bat` (oder `python -m unittest discover -s tests`) – über 200 Tests mit simuliertem Maestro und Ollama.
Sie laufen bei jedem Push automatisch unter Windows (Python 3.10 und 3.12). Im Programm: Einstellungen → „🧪 Selbsttest“.

## Hinweise

- Inoffizielles Begleitprogramm, nicht von Blizaine. Maestro und die Modelle haben eigene Lizenzen.
- **Rechte:** Alle Rechte vorbehalten (siehe [`LICENSE`](LICENSE)). Der Code ist zum Ansehen veröffentlicht; Nutzung,
  Weitergabe oder Änderung nur mit Erlaubnis des Autors.
- Nicht ins Repository gehören: `config.json`, `darsteller.json`, `projekte/`, `daten/`, `logs/`, `sicherungen/`,
  `whisper-env/`, `cuda-libs/`, `modelle/` (siehe `.gitignore`).
- **Für neue Versionen:** Ein Release `vX.Y.Z` braucht den Anhang `update-X.Y.Z.zip`, sonst findet das Online-Update nichts.

---

<a name="english"></a>
## English

**Maestro Assistent AI** is a local AI director's assistant for [Maestro](https://github.com/Blizaine/Maestro)
(Pinokio, by Blizaine). From your song or script, images and characters it plans a music video or short film, writes
and checks the prompts and then drives Maestro **exclusively through Maestro's built-in Agent Access interface
(Local MCP)** – no click automation. **Nothing is rendered without your explicit OK**, and any later change
invalidates the approval.

**Features**
- ★ Easy mode (10 steps) and Pro view (4 steps) · music videos from song and Suno lyrics (Whisper timing) or short
  films from a script with dialogue.
- AI director with questions and an editable plan – local Ollama or copy bridge to Claude, Gemini or ChatGPT.
- 🎨 Style selection (genre & mood plus visual look) and a scene kit (time of day, light, weather, camera, transitions, sound).
- Fixed character and location descriptions, fixed layout plan and objects, **prop history per shot** with visible hand-overs.
- **One shot per dialogue line**, dialogue check against the script, only the speaker moves their mouth, selectable
  dialogue language; directions always go to Maestro in English with a German translation alongside.
- Prompt check with language, prop and transition checks plus auto-fix · optional test clip · re-takes, timeline,
  own editing · YouTube/Shorts export (FlashVSR 1080p, −14 LUFS).
- Workshop (generate and edit images, create voices) · 📥 import · duplicate projects · 🩺 setup check and diagnostic
  report · learning time estimates and benchmark · German or English interface.

**Requirements:** Windows 10/11 with an NVIDIA GPU (developed on an RTX 4060 8 GB, 32 GB RAM), Pinokio with
Maestro 4.6, Python 3.10+ (standard library only), Ollama recommended (`qwen3:8b`, `qwen3-vl:8b-instruct`).

**Setup:** download the latest [release](https://github.com/PapaDerNerd/Maestro-Assistent-AI/releases/latest) and
unpack it into its own folder → run `Desktop-Verknuepfung.bat` → in Maestro: Settings → Agent Access → approve on this
PC → enable Local MCP → create a local client with the scopes observe, generate, manage (no admin) and copy the value
after `--client` → start Maestro Assistent AI (`http://127.0.0.1:8766`) → Settings → paste the client ID → save →
test connection. The **🩺 setup check** shows what is still missing.

**Updates:** Settings → Update & self-test → 🔎 Check for updates. The update ZIP is only downloaded after your click,
its SHA-256 is compared with GitHub, a backup is made, then the assistant restarts. Your projects and settings are never overwritten.

**Coming from [Maestro Assistent](https://github.com/PapaDerNerd/maestro-assistent)?** From version 1.35.1 on, the old
assistant gets this version via “🔎 Check for updates” – projects, cast, voices and settings are kept.

**Tips from many H3 test renders:** every speaking character needs a reference image (ideally a voice sample) ·
one shot per dialogue line with a “Final state” · every prop exactly once with the same English name · reference
images decide the look more than the style button · no text in the picture.

**Tests:** over 200 tests with simulated Maestro and Ollama, run automatically on Windows on every push.

**Rights:** All rights reserved (see [`LICENSE`](LICENSE)). The code is published for viewing; use, redistribution or
modification only with the author's permission. Unofficial companion tool, not affiliated with Blizaine.

## 1.42.1

- Easy Schritt 6 und Profi bieten bei externen Konzeptaufträgen Claude, Gemini und ChatGPT direkt zur Auswahl. Beim Wechsel bleiben eingefügte Antworten je Anbieter bis zum Verlassen des Auftrags erhalten. Der Austausch läuft weiterhin über Kopieren und Einfügen.
- Der Kurzfilmplaner baut Shot-Marken, Dialoge, Mundregeln und Endzustände aus dem Drehbuch. Erkannte Positionen und Übergaben werden fortgeschrieben. Bei roten Kontinuitätsfehlern wird ein neu erzeugter Entwurf ohne die freien KI-Beschreibungen erneut geprüft. Verbleibende rote Fehler sperren die Freigabe.
- Neue Gegenstände im Konzept mit einem festen englischen Namen angeben, zum Beispiel „Zuckerstange = a single red-and-white striped candy cane: Tisch → Tom → Mallemaus“. Sichtbare Handlungen im Drehbuch bestimmen den Besitzer. Die Erkennung nutzt Textmuster. Bitte mehrdeutige Aktionen und alle Übergaben im Testclip kontrollieren.
- Der Szenenbaukasten meldet klare Widersprüche zu Tageszeit, Wetter, Licht und Bildstil vor der Planung. Feste Steckbriefe bleiben erhalten. Die deutsche Anzeige vereinheitlicht erkannte Requisitennamen.

## 1.43.0

- Werkstatt → Maestro-Funktionen → Funktionen prüfen zeigt die Empfehlung und, wenn verfügbar, eine Alternative für Bilderzeugung und Bildbearbeitung. Die Auswahl berücksichtigt die erkannte Grafikkarte, VRAM, RAM und Maestros aktuelles Angebot. Installierte Modelle der jeweiligen Stufe werden bevorzugt.
- NVFP4 und Nunchaku FP4 sind RTX-50-Karten vorbehalten. Unter 32 GB RAM kommen bei großen Modellen nur INT4 oder GGUF Q4 infrage. Gesperrte, experimentelle und nicht freigegebene Varianten bleiben ohne Stern.
- Nur FLUX.2 Klein 9B auf der gemeldeten RTX 4060 mit 8 GB VRAM und 32 GB RAM gilt als getestet. Alle weiteren Empfehlungen sind Startwerte. Es gibt keinen automatischen Download oder Modellwechsel.

## 1.43.1

- Easy und Profi zeigen bei der Bildanalyse, KI-Regie, Konzeptplanung, Prompterstellung und Prüfung vor dem Rendern den Arbeitsschritt und die verstrichene Zeit. Bei Hintergrundaufgaben erscheint die letzte Meldung.
- Während der Vorbereitung sind Eingaben im Assistenten gesperrt. Die Anzeige schließt nach Abschluss oder Fehler automatisch. Externe Chat-Antworten, Freigabe und laufende Render bleiben bedienbar.

## 1.44.0

- Dialoge und Übergaben im Drehbuch aktivieren automatisch eine kompakte Regie. Jede Dialogzeile erhält einen Shot mit Zeitmarke ab 00:00.000, Sprecherregel und Endzustand. Stumme Übergaben bleiben im Ablauf. Reine Musikvideos behalten die freie Kamera.
- Bernd und Dino sowie Tom und Mallemaus dienen als Prüffälle für Startposition, einheitliche englische Requisitennamen und sichtbare Übergaben. Die Prüfung akzeptiert ältere Prompts ohne erste Zeitmarke.
- Vor Testclip und Freigabe zeigen Easy und Profi mögliche Abweichungen zwischen Bild-Look und Referenzen. Hinweise stammen aus der optionalen lokalen Bildanalyse, dem Steckbrief, der Beschreibung oder dem Dateinamen. Unklare Bilder werden gekennzeichnet.

## 1.45.0

- Die Arbeitsanzeige lernt aus erfolgreichen Durchläufen auf diesem PC. Bildanalyse, KI-Regie, Konzept, Prompts, Übersetzung und Prüfung zeigen eine geschätzte Restzeit. Bei der lokalen Bildanalyse erscheint die aktuelle Bildnummer.
- Testclip, Video und Bildgenerierung verwenden eigene Vergleichswerte nach Modell, Hardware und Auflösung. Gemeldete Restzeiten von Maestro haben Vorrang. Beim lokalen Ollama unterscheiden wir geladene Modelle und Kaltstarts sowie CPU, GPU und Mischbetrieb, soweit erkennbar.
- Unter Einstellungen → Gelernte Zeiten kannst du die Statistik ansehen und nach Bestätigung zurücksetzen. Die Lernphase dauert bis zur ersten passenden Messung. Ab vier Werten gibt es einen Erfahrungswert und ab zehn eine typische Zeitspanne. Messwerte bleiben bei Updates lokal erhalten.
