# Maestro Assistent AI

**1.42.0 · Web-Version** auf Grundlage von [Maestro Assistent 1.35.0](https://github.com/PapaDerNerd/maestro-assistent/tree/bccc4cceda98ef0748b98f0999370fd452daa009).
ZIP in einen eigenen Ordner entpacken und START.bat doppelklicken. Die Adresse ist http://127.0.0.1:8766.
Unter Einstellungen den Maestro-App-Ordner prüfen und die lokale Client-ID eintragen. Speichern und Verbindung testen.
Das Programm speichert die Einstellungen in config.json im eigenen Ordner. Diese Datei privat halten.
Keine PowerShell-Variable erforderlich. Vorhandene Installationen separat behalten.
Die JSON-Briefings des Desktop-Prototyps 0.2.x sind ein anderes Format. Es gibt keinen automatischen Import.
Die Abbildungen zeigen den bisherigen Web-Assistenten.

[![Tests](https://github.com/PapaDerNerd/Maestro-Assistent-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/PapaDerNerd/Maestro-Assistent-AI/actions/workflows/tests.yml)

**Deutsch** · [English](#english)

Ein lokaler KI-Regieassistent für [Maestro](https://github.com/Blizaine/Maestro) (Pinokio, von Blizaine).
Aus deinem Song, deinen Bildern und Figuren plant er ein komplettes Musikvideo oder einen Kurzfilm, schreibt die
Prompts, zeigt alle Einstellungen zur Freigabe und steuert Maestro danach selbst – **ausschließlich über Maestros
eingebaute Agent-Access-Schnittstelle (Local MCP)**, ohne Klick-Automatisierung.

> Gerendert wird nie ohne ausdrückliches OK: Erst kommt die Tabelle mit allen Einstellungen, geschätzter Renderzeit
> und VRAM-Ampel, dann das Häkchen, dann „Rendern starten“.

## Was er kann

- **★ Easy-Modus:** Projekt → Song oder Drehbuch → Figuren & Ort → Stil & Technik → KI-Regie → Konzept → Promptprüfung → optionaler Testclip → Freigabe → Ergebnis.
  Die **Profi-Ansicht** zeigt alle Einstellungen auf einmal.
- **Planung mit KI:** Regie-Konzept und Shot-Prompts lokal mit Ollama (z. B. `qwen3:8b`) oder kostenlos per
  Kopier-Brücke mit Claude bzw. Gemini im Browser. Songtext (Suno) und Whisper-Timing für Bilder passend zu den Zeilen.
- **Gleichbleibende Figuren und Orte:** Figuren-Steckbriefe (auch automatisch aus dem Bild mit `qwen3-vl`),
  Ort-Steckbrief, **fester Ortsplan** (was steht wo im Bild), **feste Gegenstände** mit Lage und Haltung, Nebenfiguren
  mit festem Aussehen und Requisiten, Szenenübergabe-Regeln für jeden einzeln gerenderten Clip.
- **🎨 Stil-Auswahl:** Genre & Stimmung (Romantisch, Sci-Fi, Western, Action, Komödie, Horror, Fantasy, Krimi) und Bild-Look
  (Realistisch, Anime, 3D-Animation, Retro) antippen – fließt wortgleich in jeden Clip, ins Konzept und ins Briefing.
- **Prompt-Check** mit Auto-Korrektur (Namen, Outfits, Mikrofone, Geräte-Ausrichtung, Gruppen, Hochformat …).
- **Testlauf** einzelner Clips (A/B-Vergleich Auflösung, Self Refiner), **Nachdreh** einzelner oder mehrerer Clips,
  Zeitleiste mit Fassungswahl.
- **Eigener Schnitt** mit Übergängen, **Export** für YouTube und Shorts (FlashVSR 2× auf 1080p, −14 LUFS, Vorschaubild).
- **Lernende Zeitschätzung** für Rendern, Nachdreh und Hochskalieren, **⏱ Benchmark** mit kopierbarem Bericht.
- **📥 Import** von Bildern und Songs per Knopf oder Drag & Drop in den Medienordner (Unterordner „Import“).
- Galerie, Werkstatt (Bild bearbeiten, Stimme erzeugen), Protokoll pro Projekt, Selbsttest, Update-Knopf mit Sicherung –
  auch **direkt von GitHub** mit SHA-256-Prüfung (beim Start höchstens einmal am Tag ein Hinweis, eingespielt wird nur nach Klick).
- **🩺 Einrichtungs-Check** mit Ampel und Lösungsknopf je Punkt, **Diagnosebericht** zum Kopieren (ohne Client-ID und private Pfade).
- **Geschützt:** Die lokale Oberfläche nimmt Aktionen nur von ihrer eigenen Seite an (Token pro Start, Host- und Herkunftsprüfung).

Oberfläche: Deutsch oder Englisch (Einstellungen → Sprache des Assistenten; „automatisch“ richtet sich nach der Windows-Sprache).
Im Englisch-Modus schreibt auch die KI Konzept, Ideen und Titel auf Englisch. Kurzanleitung: `ANLEITUNG.txt` bzw. `ANLEITUNG_EN.txt`.

## Screenshots

| | |
|---|---|
| ![Easy-Modus, Schritt Figuren & Ort](docs/screenshots/01-easy-modus.png) | ![Easy-Modus, Song und Suno-Text](docs/screenshots/02-easy-song.png) |
| **★ Easy-Modus** – Schritt für Schritt bis zum Rendern | Song wählen, Suno-Text einfügen |
| ![Besetzung mit Steckbrief und Ortsbild](docs/screenshots/03-easy-figuren-ort.png) | ![Einstellungen zur Freigabe](docs/screenshots/05-freigabe.png) |
| Besetzung mit Figuren- und Ort-Steckbrief, Bildbibliothek | Verständliche Zusammenfassung mit VRAM-Ampel und Renderzeit – gerendert wird erst nach OK |
| ![Shotliste mit Prompt-Check](docs/screenshots/06-shotliste.png) | ![Zeitleiste mit Wellenform](docs/screenshots/07-zeitleiste.png) |
| Shotliste: englische Prompts für Maestro, deutsche Übersetzung, Prompt-Check | Zeitleiste mit Song-Abschnitten, Clipbildern und Nachdreh |
| ![Ergebnis](docs/screenshots/04-ergebnis.png) | ![Export für YouTube und Shorts](docs/screenshots/08-export.png) |
| Ergebnis mit allen Clips | Export mit FlashVSR 1080p, Lautheit und Zeitschätzung |
| ![Fester Ortsplan und feste Gegenstände](docs/screenshots/09-ortsplan-gegenstaende.png) | ![Einrichtungs-Check](docs/screenshots/10-einrichtung.png) |
| Fester Ortsplan und feste Gegenstände – jedes Objekt bleibt an seinem Platz | 🩺 Einrichtungs-Check mit Ampel und Diagnosebericht |

Beispielprojekte: „Einer geht noch“ und „Christmas Time Again“ (Ergebnis, Zeitleiste, Export), gerendert mit
H3 Fused 4-Step auf einer RTX 4060. Screenshots aus Version 1.32.

## Voraussetzungen

| Was | Hinweis |
|---|---|
| Windows 10/11 mit NVIDIA-Grafikkarte | entwickelt und getestet mit RTX 4060 (8 GB VRAM), 32 GB RAM |
| [Pinokio](https://pinokio.co) mit **Maestro 4.5 oder 4.6** | getestet mit 4.5.1 und 4.6.0 · Modell im Director-Modus: H3 Fused 4-Step bzw. H3 Omni |
| Python 3.10 oder neuer | nur Standardbibliothek, keine Pakete nötig |
| [Ollama](https://ollama.com) (empfohlen) | Textmodell z. B. `qwen3:8b`, Bildmodell `qwen3-vl:8b-instruct` |
| ffmpeg | wird bei Pinokio automatisch gefunden |

### Welche Modelle für welchen PC? (seit 1.25.0)

Der Assistent erkennt die Hardware selbst (Einstellungen → „🖥 Hardware & Empfehlung“) und kann das Ollama-Modell
auf Knopfdruck laden. Ollama und Maestro laufen nie gleichzeitig, das Planungsmodell darf den Grafikspeicher allein nutzen.

| Stufe | Grafikkarte / RAM | Planung (Ollama) | Whisper | Auflösung, Clip-Länge | Self Refiner |
|---|---|---|---|---|---|
| Einstieg ✅ getestet | 6–8 GB / 16–32 GB | `qwen3:8b` (5,2 GB) | medium | 540p (960×544), 10,1 s · mit 16 GB RAM 480p, 5,2 s | aus |
| Mittel | 10–12 GB / 32 GB | `qwen3:14b` (9,3 GB) | large-v3 | 720p (1280×704), 10,1–14,4 s | wählbar |
| Stark | 16 GB / 32–64 GB | `qwen3:14b` | large-v3 | 720p, 14,4 s | an |
| Sehr stark | 24 GB+ / 64 GB+ | `qwen3:30b` (19 GB) | large-v3 | 720p, 14,4 s · 1080p bis 10,1 s | an |

Videomodell in Maestro immer **H3 Fused 4-Step References**. Nur „Einstieg“ ist getestet (RTX 4060); die übrigen Werte
folgen Maestros eigener Empfehlungstabelle (dort meist „Estimated“) und sind Startwerte. Der Benchmark misst danach die
echten Zeiten.

## Installation

1. Repository als ZIP herunterladen (grüner Knopf „Code“ → „Download ZIP“) und an einen beliebigen Ort entpacken,
   z. B. `C:\MaestroAssistent`.
2. `Desktop-Verknuepfung.bat` doppelklicken – legt „Maestro Assistent AI“ auf den Desktop.
3. Maestro in Pinokio starten und im Browser öffnen:
   **Settings → Agent Access → „Approve on this PC“ → Local MCP einschalten → lokalen Client anlegen**
   mit den Rechten **observe, generate, manage** (kein admin). Unter „Advanced / manual setup“ die Zeichenfolge nach
   `--client` kopieren.
4. Maestro Assistent AI starten (öffnet `http://127.0.0.1:8766`) → **Einstellungen** → Client-ID einfügen, Maestro-Ordner
   und Medienordner prüfen → Speichern → „Verbindung testen“. Grüner Punkt = bereit. Der **🩺 Einrichtungs-Check**
   ganz oben zeigt, was noch fehlt (Ollama-Modelle, ffmpeg, Whisper, Grafikspeicher …), mit einem Knopf zur Lösung.
5. Optional: unter Einstellungen den **⏱ Benchmark** laufen lassen, damit die Zeitschätzungen zu deinem Rechner passen.

**Updates für die Web-App** kommen von [PapaDerNerd/Maestro-Assistent-AI](https://github.com/PapaDerNerd/Maestro-Assistent-AI/releases/latest).
Unter **Einstellungen → Aktualisieren & Selbsttest → Auf Update prüfen** die Version prüfen.
Ein Commit auf dem Branch allein wird nicht angeboten. Zum Veröffentlichen das geprüfte
Web-Commit als stabiles Release vX.Y.Z mit dem Anhang `update-X.Y.Z.zip` und SHA-256 bereitstellen.
Die Installation erfolgt erst nach Bestätigung. Während eines Renders nicht aktualisieren.

Alternativ die neue Version als ZIP unter **Einstellungen → Aktualisieren** einspielen (vorher wird automatisch gesichert,
deine Projekte und Einstellungen bleiben erhalten).

Ausführliche Kurzanleitung: [`ANLEITUNG.txt`](ANLEITUNG.txt) · Änderungen: [`CHANGELOG.md`](CHANGELOG.md)

## Tests

`TESTS.bat` (oder `python -m unittest discover -s tests`) – über 120 Tests mit simuliertem Maestro und Ollama.
Sie laufen bei jedem Push automatisch unter Windows (GitHub Actions, Python 3.10 und 3.12).
Im Programm: Einstellungen → „🧪 Selbsttest“.

## Was nicht ins Repository gehört

`config.json` (Client-ID, eigene Pfade), `darsteller.json`, `projekte/`, `daten/`, `logs/`, `sicherungen/`,
`whisper-env/`, `cuda-libs/`, `modelle/` – siehe `.gitignore`.

## Hinweise

- Inoffizielles Begleitprogramm, nicht von Blizaine. Maestro und die verwendeten Modelle haben eigene Lizenzen.
- **Rechte:** Alle Rechte vorbehalten (siehe [`LICENSE`](LICENSE)). Der Code ist zum Ansehen veröffentlicht; Nutzung,
  Weitergabe oder Änderung nur mit Erlaubnis des Autors.
- **Downloads prüfen:** Jedes Release nennt die SHA-256-Prüfsumme des Update-ZIPs. Prüfen unter Windows:
  `certutil -hashfile update-X.Y.Z.zip SHA256`

---

<a name="english"></a>
## English

**Maestro Assistent AI** is a local AI director's assistant for [Maestro](https://github.com/Blizaine/Maestro)
(Pinokio, by Blizaine). From your song, images and characters it plans a complete music video or short film, writes
the prompts, shows every setting for approval and then drives Maestro **exclusively through Maestro's built-in Agent
Access interface (Local MCP)** – no click automation. Nothing is rendered without an explicit OK.

**Features:** guided ★ Easy mode (8 steps) and a full Pro view · planning with local Ollama or a copy bridge to
Claude/Gemini · Suno lyrics and Whisper timing · fixed character, location and extras descriptions for consistent
clips · 📥 import of images and songs · 🔎 updates straight from GitHub with SHA-256 check · 🎨 style selection (genre & mood plus visual look, fixed in every clip) · prompt check with auto-fix · test clips, single and batch re-takes, timeline · own editing with transitions ·
YouTube/Shorts export with FlashVSR 1080p and −14 LUFS · learning time estimates and a benchmark with a copyable report ·
fixed layout plan and fixed objects · 🩺 setup check with a fix button per item and a copyable diagnostic report (without
client ID and private paths) · the local UI only accepts actions from its own page (token per start, host and origin checks).

Screenshots: see the [German section above](#screenshots) (version 1.32).

**Requirements:** Windows 10/11 with an NVIDIA GPU (developed on an RTX 4060 8 GB, 32 GB RAM), Pinokio with Maestro
4.5 or 4.6 (tested with 4.5.1 and 4.6.0), Python 3.10+ (standard library only), Ollama recommended (`qwen3:8b`, `qwen3-vl:8b-instruct`).

**Setup:** download the ZIP and unpack it anywhere → run `Desktop-Verknuepfung.bat` → in Maestro: Settings → Agent
Access → approve on this PC → enable Local MCP → create a local client with the scopes observe, generate, manage
(no admin) and copy the value after `--client` → start Maestro Assistent AI (`http://127.0.0.1:8766`) → Settings →
paste the client ID → save → test connection. The **🩺 setup check** at the top of Settings shows what is still missing.

**Which models for which PC (since 1.25.0):** Settings → “🖥 Hardware & recommendation” detects the GPU and suggests a
tier – Entry 6–8 GB: `qwen3:8b`, Whisper medium, 540p · Medium 10–12 GB: `qwen3:14b`, large-v3, 720p · Strong 16 GB:
`qwen3:14b`, large-v3, 720p, Self Refiner on · Very strong 24 GB+: `qwen3:30b`, large-v3, 720p (1080p possible).
Only Entry is tested; the rest are starting values from Maestro's own table. The Ollama model can be downloaded with one click.

**Language:** German or English interface (Settings → Assistant language; “automatic” follows the Windows language).
In English mode the AI also writes concept, ideas and titles in English. Try it without switching: `http://127.0.0.1:8766/?lang=en`.
Quick guide: `ANLEITUNG_EN.txt`. Folder names (Stimmen, Charaktere, projekte …) stay German.

**Tests:** over 120 tests with simulated Maestro and Ollama, run automatically on Windows on every push.
Each release lists the SHA-256 checksum of its update ZIP (`certutil -hashfile update-X.Y.Z.zip SHA256`).

**Rights:** All rights reserved (see [`LICENSE`](LICENSE)). The code is published for viewing; use, redistribution or modification only with the
author's permission. Unofficial companion tool, not affiliated with Blizaine.

KI-Regie (1.36.0)
Unter „Figuren & Ort“ nach der Besetzung „Projekt analysieren“ wählen. Für Zeitangaben vorher „Abschnitte erkennen“ nutzen. Die Bildanalyse ist optional. Rückfragen beantworten und erneut analysieren. Den Entwurf bearbeiten, als Briefing übernehmen und das Projekt speichern. Nicht übernommene Entwürfe sind nur vorübergehend verfügbar.

## Prüfliste 1.37.0

1. Online-Update mit bis zu drei Abrufversuchen bei Verbindungsabbrüchen und unvollständigen Downloads.
2. Unbekannte Sprecher im Drehbuch erkennen und per Auswahl gezielt ersetzen.
3. Dialogprüfung pro Clip für Wortlaut, Reihenfolge, Wiederholungen und Sprecher im H3-Prompt.
4. Hinweis „Konzept noch nicht übernommen“ vor der Freigabe.
5. Eigener Hinweis für sprechende Figuren ohne Referenzbild.
6. Werkstatt → Bild erzeugen. Beschreibung und Name eingeben, Prompt und Übersetzung prüfen, dann mit OK starten. Nach Änderungen erneut prüfen.

## Sprachen 1.38.0

1. Sprachprüfung für Video- und Bildprompts vor der Freigabe. Ollama übersetzt erkannte deutsche Regieanweisungen ins Englische. Bleiben sie deutsch, muss der Prompt erneut geprüft werden.
2. Neben dem englischen Prompt steht die deutsche Übersetzung des gesamten Textes. Bei fehlender Übersetzung erscheint ein Hinweis. Änderungen erfordern eine neue Prüfung.
3. Kurzfilm → Dialogsprache. Automatisch je Zeile, Deutsch oder Englisch, unabhängig von der Oberfläche. Unklare oder widersprüchliche Sprachmarken werden gemeldet. Die gesprochenen Worte bleiben unverändert.

## 1.38.1

Änderungen an Projekt, Prompts und Testauswahl machen alte Freigaben ungültig. Kurzfilme akzeptieren 5 bis 300 ganze Sekunden.

## 1.39.0

Easy führt durch zehn Schritte. Songabschnitte, Stil und Technik sind direkt erreichbar. Der Testclip ist optional.

## 1.40.0

Profi hat vier frei anwählbare Schritte. Prompts und Testclip haben eine eigene Seite vor der Freigabe. Aufklappbare Clipkarten zeigen den englischen Prompt, die Übersetzung, Dialoge und Hinweise zum Übergang. Der Textvergleich erkennt keine Bildfehler.

## 1.40.1

- Ein Bildprompt wird nur angefordert, angezeigt und geprüft, wenn der Maestro-Workflow ihn verlangt. Figurenbilder bleiben zugeordnet.
- Die Sprachprüfung schützt Dialoge, übersetzt Glühwein in Regieanweisungen und wiederholt fehlgeschlagene Übersetzungen gezielt. Problemstellen werden rot markiert.
- Klare Hinweise bei gesperrter Freigabe. „Cheerful“ gilt nicht mehr als Stimme. Clipkarten erkennen häufige Requisiten und melden einen fehlenden Endzustand im letzten Shot.

## 1.40.2

- Im Kurzfilm erhält jede Dialogzeile einen eigenen Shot mit Endzustand. Die Regie trennt die Handlung vor und nach der Rede. Kurze Geräuschkulisse ohne ungefragte Musik oder Gläserklirren.
- Das Konzept zeigt die Positionen der Requisiten im Verlauf. Verneinte Mikrofone und die Hochformatregel lösen keine falschen Hinweise auf Gegenstände oder Gruppen mehr aus.
- Unter Projekt duplizieren einen neuen Namen eingeben. Die Kopie behält Eingaben, Besetzung, Konzept und Prompts und verweist auf dieselben Medien. Bei geänderten Eingaben zuerst neu planen. Für einen reinen Look-Wechsel unter Stil & Technik „Nur Bild-Look ändern“ wählen. Danach Änderungen prüfen lassen und neu freigeben.
- Bei realistischem Look weist der Assistent auf Comic- oder 3D-Merkmale in Dateinamen und Beschreibungen hin. Die Renderbestätigung ist größer. Der Director von Maestro 4.6.0 nutzt den Zufallsseed −1.
- Einzelne deutsche Wörter wie Becher und stolz werden in englischen Regieanweisungen ersetzt. Wortgenaue Markierungen und ein zweiter Versuch bei fehlender deutscher Anzeigeübersetzung helfen bei der Prüfung.
- KI-Regie mit Claude, Gemini oder ChatGPT per Kopieren. Anbieter wählen, Auftrag kopieren, Bilder selbst im Chat anhängen und JSON-Antwort einfügen. ChatGPT steht auch in den weiteren Kopierfunktionen bereit. Die lokale Bildanalyse versucht ungültiges JSON erneut und zeigt bei erneutem Fehler die ganze Modellantwort.

## 1.41.0

- KI-Regie in Easy und Profi mit Ollama oder über die Kopierfunktion für Claude, Gemini und ChatGPT. Die Prüfung umfasst Handlungslogik, Körpermerkmale, Größenverhältnisse, Requisiten, Dialog, Ton, Zeit und Referenzen. Bilder im externen Chat selbst anhängen.
- Die Kameraübersicht zeigt Einstellung, Bewegung, Begründung und Endzustand pro Shot. Im Drehbuch erhält jede Dialogzeile einen Shot. Die Sprechzeit wird mit 2,8 Wörtern pro Sekunde geschätzt. Unter 0,8 Sekunden Restzeit je Shot erscheint ein Hinweis.
- Rückfragen einzeln beantworten oder eigene Antwort eingeben. „Antworten in den Entwurf einarbeiten“ wählen und prüfen. Für eine neue Analyse mit den Antworten erneut analysieren oder einen neuen Auftrag kopieren. Erst „Briefing durch diesen Vorschlag ersetzen“ übernimmt Entwurf und Filmlänge. Anschließend speichern und neu planen. Kein automatischer Renderstart.
- Bereits übernommene Drehbuchkopien am Anfang des Briefings und alte automatische Kameravorschläge werden beim nächsten Auftrag herausgefiltert. Antworten aus 1.40.2 bleiben lesbar.

## 1.41.1

- Die Promptprüfung zeigt Figuren, Requisiten und die Endzustände pro Shot in Easy und Profi. Bei eindeutiger Dialogzuordnung erscheint der erwartete Besitzer aus dem Drehbuch. Die deutsche Ansicht nutzt die vorhandene Übersetzung und zeigt das englische Original auf Wunsch.
- Ein klarer Widerspruch bei der Becherart, dem Besitzer oder leeren Händen blockiert die Freigabe. Unklare Übergaben, fehlende Endzustände, zusätzliche Möbel und mögliche weitere Gegenstände erscheinen als Hinweise. Das sind Textvergleiche für häufige Formulierungen. Bitte den Verlauf vor dem Rendern prüfen.
- „Kein Mikro“ lässt die Hände frei für Requisiten. Bei neu geplanten Kurzfilmen mit einem einzigen Becher wird die Bezeichnung vereinheitlicht. Zusätzliche reine Kamerafahrten werden reduziert. Beim Kürzen erhält Ollama nur freie Textabschnitte. Dialog, Zeitmarken und Endzustände bleiben geschützt.
- Bestehende Projekte zuerst duplizieren. Für die neuen Regieanweisungen die Prompts neu erstellen. Änderungen am Text erneut prüfen lassen und ausdrücklich freigeben.

## 1.42.0

- Der optionale Szenenbaukasten steht in Easy bei Schritt 4 „Stil & Technik“ und in Profi im Projekt. Wähle Tageszeit, Licht, Wetter, Kamerabewegung, Bildausschnitt, Perspektive, Übergang, Stimmung, Bewegung der Figuren, Geräusche und Positionen. Eigene Angaben und „KI entscheidet“ sind in jedem Bereich möglich.
- Die Vorschau zeigt Vorgaben für das gesamte Video. Bei Kurzfilmen kannst du einzelne Szenen auswählen und mit „Wie Video“ wieder die allgemeinen Vorgaben verwenden. Nach Änderungen am Szenentext bitte die Zuordnung erneut prüfen. Übergänge sind Regievorgaben. Der Schnitt bleibt beim Export einstellbar.
- Vorschläge aus Drehbuch, Briefing, Stil, Steckbriefen und vorhandenen lokalen Bildanalysen zeigen ihre Quelle. Nur ausgewählte Angaben werden gespeichert. Die KI-Regie, die Kopieraufträge und der Planer erhalten diese Vorgaben. Die KI-Regie soll nur offene Punkte und Konflikte nachfragen. Änderungen erfordern eine neue Prüfung vor dem Rendern.
