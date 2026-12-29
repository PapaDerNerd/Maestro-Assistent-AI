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

### Grundlage

Der Assistent steuert [Maestro](https://github.com/Blizaine/Maestro) über Local MCP. Maestro nutzt [WanGP](https://github.com/deepbeepmeep/Wan2GP) für die Medienerzeugung. Beide Projekte sind separat lizenziert. [Lizenz im Maestro-Repository](https://github.com/Blizaine/Maestro/blob/main/app/LICENSE.txt)

## Inhalt
[Was er kann](#was-er-kann) · [So läuft ein Projekt](#so-läuft-ein-projekt) · [Screenshots](#screenshots) ·
[Voraussetzungen](#voraussetzungen) · [Installation](#installation) · [Updates](#updates) ·
[Tipps für gute Clips](#tipps-für-gute-clips) · [Bekannte Grenzen](#bekannte-grenzen) · [Tests](#tests) · [Hinweise](#hinweise)

## Was er kann

**Planen**
- **★ Easy-Modus** in elf Schritten oder **Profi-Ansicht** in vier Schritten – beide frei anwählbar, mit gemeinsamen Eingaben.
- **Musikvideo** aus Song und Suno-Text (Liedzeilen-Timing mit Whisper) oder **Kurzfilm** aus einem Drehbuch mit Dialogen.
- **🎻 Bühnenauftritt:** Musikvideo als Konzert vor Gästen, auf Wunsch mit Instrument. Der Assistent hört heraus, wann gesungen wird,
  und wechselt passend zwischen Singen und Spielen.
- **🎲 Zufalls-Drehbuch** für einen schnellen Test von 10 Sekunden.
- **KI-Regie:** analysiert Projekt, Figuren und Bilder, stellt Rückfragen und schlägt einen bearbeitbaren Regieplan vor –
  lokal mit Ollama oder per Kopier-Brücke mit Claude, Gemini oder ChatGPT im Browser.
- **🎨 Stil-Auswahl:** Genre und Stimmung (z. B. Komödie, Sci-Fi, Horror), zehn Musikstile für Musikvideos (z. B. Musical, Rock, Schlager) plus Bild-Look (Realistisch, Anime, 3D-Animation, Retro).
- **Szenenbaukasten:** Tageszeit, Licht, Wetter, Kamera, Bildausschnitt, Übergang, Geräusche – für das ganze Video oder einzelne Szenen.

**Gleichbleibende Figuren, Orte und Requisiten**
- **Hände-Prüfung:** Niemand spielt Geige und hält dabei ein Glas. Konflikte werden vor dem Rendern gelöst und angezeigt.
- **Nur Lichter, die zum Ort passen:** keine Neonröhren oder Laser am Wikingerstrand. Einstellbar unter „Stil“.
- Feste **Steckbriefe** für Figuren und Orte (auch automatisch aus dem Bild), Nebenfiguren mit festem Aussehen.
- **Fester Ortsplan** und **feste Gegenstände**: Jedes Objekt bleibt an seinem Platz.
- **Requisitenverlauf pro Shot:** Wer hält was, wo steht es – Übergaben nur durch sichtbare Handlung, jeder Clip
  beginnt mit dem Endzustand des vorigen.

**Dialoge**
- **Ein Shot pro Dialogzeile** mit Endzustand, geschätzte Sprechzeit (2,8 Wörter/s).
- **Dialogabgleich:** Wortlaut, Reihenfolge, Sprecher und Wiederholungen werden mit dem Drehbuch verglichen.
- Nur die sprechende Figur bewegt den Mund. Hinweis, wenn eine sprechende Figur kein Referenzbild hat.
- **Clip-Länge passend zum Text:** Dialoge verteilen sich nach Sprechzeit auf die Clips, auf Wunsch möglichst lange Clips.
- Dialogsprache wählbar (Deutsch, Englisch oder automatisch je Zeile) – Regieanweisungen gehen immer auf Englisch an
  Maestro, mit deutscher Übersetzung daneben.

**Prüfen**
- **Promptprüfung** mit Sprachprüfung, Requisiten- und Übergangsprüfung, Kamerahinweisen und automatischer Korrektur.
- Optionaler **Testclip** und **Startbild-Vorschau** vor dem großen Render.
- Auf Wunsch lesen Claude, Gemini oder ChatGPT Song, Drehbuch oder fertigen Plan gegen, per Kopieren. Übernommen wird nur, was du anklickst.

**Rendern und danach**
- Rendern, **Nachdreh** einzelner Clips, Zeitleiste, **eigener Schnitt** mit Übergängen.
- **Mehrere Clips auf einmal neu drehen**, alte und neue Fassung direkt vergleichen.
- **Falsche Clip-Anfänge** findet der Assistent und füllt sie beim neuen Schnitt mit Bewegung.
- **🔗 Nahtlose Kurzfilme:** Jeder Clip beginnt mit dem letzten Bild des vorigen, einzelne Clips lassen sich neu drehen.
- **🎙 Stimmen angleichen:** Jede Figur klingt im ganzen Film gleich.
- **Export** für YouTube und Shorts (FlashVSR 2× auf 1080p, −14 LUFS, Vorschaubild), mit Vorschau und freier Videoauswahl.
- **Werkstatt:** Bild erzeugen, Bild bearbeiten, Stimme erzeugen.
- **📥 Import** von Bildern und Songs per Knopf oder Drag & Drop, **Projekt duplizieren** für Varianten (z. B. Stilvergleich),
  **Projekt löschen** mit Rückfrage und Papierkorb.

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
| 4 · Ortsplan | optional: was am Drehort fest steht, auch automatisch aus Bild oder Drehbuch |
| 5 · Stil & Technik | Stil, Bild-Look, Modell, Auflösung, Szenenbaukasten |
| 6 · KI-Regie | Analyse, Rückfragen, Regievorschlag |
| 7 · Konzept | Story, Orte, Figuren, Requisitenverlauf – übernehmen |
| 8 · Promptprüfung | Prompts pro Clip prüfen und korrigieren |
| 9 · Testclip | optional, ein einzelner Clip zur Probe |
| 10 · Freigabe | alle Einstellungen, Renderzeit, Ampel – erst nach deinem OK |
| 11 · Ergebnis | Clips, Nachdreh, Schnitt, Export |

## Screenshots

| | |
|---|---|
| ![★ Easy-Modus – in elf Schritten zum Film](docs/screenshots/01-easy-projekt.jpg) | ![Drehbuch mit nummerierten Szenen und Dialogen](docs/screenshots/02-easy-drehbuch.jpg) |
| ★ Easy-Modus – in elf Schritten zum Film | Drehbuch mit nummerierten Szenen und Dialogen |
| ![Figuren und Ort mit Bild und Steckbrief](docs/screenshots/03-easy-figuren-ort.jpg) | ![Ortsplan: was am Drehort fest steht](docs/screenshots/04-ortsplan.jpg) |
| Figuren und Ort mit Bild und Steckbrief | Ortsplan: was am Drehort fest steht |
| ![Stil, Bild-Look, Modell und Auflösung](docs/screenshots/05-stil-technik.jpg) | ![Englische Prompts für Maestro mit deutscher Übersetzung](docs/screenshots/06-prompts.jpg) |
| Stil, Bild-Look, Modell und Auflösung | Englische Prompts für Maestro mit deutscher Übersetzung |
| ![Freigabe mit Grafikspeicher-Ampel und Renderzeit](docs/screenshots/07-freigabe.jpg) | ![Fertiger Film, einzelne Clips neu drehen](docs/screenshots/08-ergebnis.jpg) |
| Freigabe mit Grafikspeicher-Ampel und Renderzeit | Fertiger Film, einzelne Clips neu drehen |
| ![Zeitleiste eines Musikvideos mit Song-Abschnitten](docs/screenshots/09-zeitleiste-musikvideo.jpg) | ![Export für YouTube und Shorts mit Vorschau](docs/screenshots/10-export.jpg) |
| Zeitleiste eines Musikvideos mit Song-Abschnitten | Export für YouTube und Shorts |
| ![Galerie mit allen Videos und Bildern](docs/screenshots/11-galerie.jpg) | ![Werkstatt: Stimmen und Bilder erzeugen](docs/screenshots/12-werkstatt.jpg) |
| Galerie mit allen Videos und Bildern | Werkstatt: Stimmen und Bilder erzeugen |
| ![Bühnenauftritt vor Gästen mit Instrument](docs/screenshots/13-buehnenauftritt.jpg) | ![Mehrere Clips auf einmal neu drehen](docs/screenshots/14-clips-neu-drehen.jpg) |
| Bühnenauftritt vor Gästen, auf Wunsch mit Instrument | Mehrere Clips auf einmal neu drehen |

*Die Screenshots stammen aus Version 2.4.0.*

## Voraussetzungen

| Was | Hinweis |
|---|---|
| Windows 10/11 mit NVIDIA-Grafikkarte | entwickelt und getestet mit RTX 4060 (8 GB VRAM), 32 GB RAM. Tester nutzen auch 12 und 16 GB |
| [Pinokio](https://pinokio.co) mit **Maestro 4.6** | Modell im Director-Modus: H3 Fused 4-Step (schnell) oder H3 Omni |
| Python 3.10 oder neuer | nur Standardbibliothek. Fehlt Python, lädt `START.bat` auf Wunsch ein eigenes nur für den Assistenten |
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

Deine Einstellungen liegen in `config.json` im Programmordner oder im festen Datenordner (Einstellungen → Datenordner) – diese Datei enthält deine Client-ID, bitte nicht weitergeben.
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

## Bekannte Grenzen

- **Jeder Clip hat einen zufälligen Seed.** Derselbe Plan ergibt beim zweiten Mal einen anderen Film.
- **Falsche Clip-Anfänge** repariert erst der neue Schnitt im Assistenten. Im Video, das Maestro direkt ausgibt, sind sie noch zu sehen.
- **Zwischen zwei Clips kann die Haltung leicht springen.** Bei Kurzfilmen hilft „Nahtlos“.
- **Figuren ohne Stimmprobe** können von Clip zu Clip anders klingen. „Stimmen angleichen“ hilft danach.
- **Schwierige Bewegungen** wie Rudern gelingen H3 oft nicht. Solche Szenen besser anders zeigen.
- **Lokale KI:** Konzepte von Ollama bitte immer kurz lesen. Der Assistent warnt bei schwachen Ideen, erkennt aber nicht alles.
- **Hohe Auflösung:** Bei 1080p kann der Speicher voll werden, und ein Clip dauert dann Stunden. 540p oder 720p mit Hochskalieren beim Export ist sicherer.
- **Modelle:** Abgestimmt ist der Assistent auf H3 mit Referenzbildern. Andere Modelle aus der Liste sind nicht getestet.

## Tests

`TESTS.bat` (oder `python -m unittest discover -s tests`) – über 580 Tests mit simuliertem Maestro und Ollama.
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

### Based on

The assistant controls [Maestro](https://github.com/Blizaine/Maestro) through Local MCP. Maestro uses [WanGP](https://github.com/deepbeepmeep/Wan2GP) for media generation. Both projects are licensed separately. [License in the Maestro repository](https://github.com/Blizaine/Maestro/blob/main/app/LICENSE.txt)


**Maestro Assistent AI** is a local AI director's assistant for [Maestro](https://github.com/Blizaine/Maestro)
(Pinokio, by Blizaine). From your song or script, images and characters it plans a music video or short film, writes
and checks the prompts and then drives Maestro **exclusively through Maestro's built-in Agent Access interface
(Local MCP)** – no click automation. **Nothing is rendered without your explicit OK**, and any later change
invalidates the approval.

**Features**
- ★ Easy mode (11 steps) and Pro view (4 steps) · music videos from song and Suno lyrics (Whisper timing) or short
  films from a script with dialogue.
- 🎻 Stage performance: a music video as a concert with guests, with an instrument if you like. The assistant hears when there is singing
  and switches between singing and playing · 🎲 random script for a quick 10-second test.
- AI director with questions and an editable plan – local Ollama or copy bridge to Claude, Gemini or ChatGPT.
- 🎨 Style selection (genre & mood plus visual look) and a scene kit (time of day, light, weather, camera, transitions, sound).
- Fixed character and location descriptions, fixed layout plan and objects, **prop history per shot** with visible hand-overs.
- Hand check (nobody plays the violin while holding a glass) · only lights that suit the location · clip length matched to the dialogue.
- **Seamless short films** (each clip starts with the last frame of the previous one), single clip retakes and matched voices.
- **One shot per dialogue line**, dialogue check against the script, only the speaker moves their mouth, selectable
  dialogue language; directions always go to Maestro in English with a German translation alongside.
- Redo several clips at once and compare versions · wrong clip starts are found and filled with motion when re-editing.
- Prompt check with language, prop and transition checks plus auto-fix · optional test clip and start image preview · re-takes, timeline,
  own editing · YouTube/Shorts export (FlashVSR 1080p, −14 LUFS).
- Workshop (generate and edit images, create voices) · 📥 import · duplicate projects · delete projects (with trash) · 🩺 setup check and diagnostic
  report · learning time estimates and benchmark · German or English interface.

**Requirements:** Windows 10/11 with an NVIDIA GPU (developed on an RTX 4060 8 GB, 32 GB RAM), Pinokio with
Maestro 4.6, Python 3.10+ (standard library only; if missing, `START.bat` offers to download its own copy), Ollama recommended (`qwen3:8b`, `qwen3-vl:8b-instruct`).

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

**Known limits:** every clip uses a random seed, so the same plan gives a different film each time · wrong clip starts are only repaired
by the assistant's own edit, not in the video Maestro outputs directly · poses can jump slightly between clips, “Seamless” helps for
short films · characters without a voice sample may sound different from clip to clip · H3 often fails at difficult motion such as
rowing · always skim concepts written by Ollama · at 1080p memory can run full and a clip may then take hours, 540p or 720p with
upscaling on export is safer · the assistant is tuned for H3 with reference images, other models in the list are untested.

**Tests:** over 580 tests with simulated Maestro and Ollama, run automatically on Windows on every push.

**Rights:** All rights reserved (see [`LICENSE`](LICENSE)). The code is published for viewing; use, redistribution or
modification only with the author's permission. Unofficial companion tool, not affiliated with Blizaine.
