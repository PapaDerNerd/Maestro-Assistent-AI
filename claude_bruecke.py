"""Claude-Bruecke (seit 1.3.0): Konzept und alle Prompts in EINER Nachricht von claude.ai schreiben lassen.

Ablauf: auftrag_bauen() -> Nutzer kopiert den Auftrag nach claude.ai -> Claude antwortet mit einem
JSON-Block -> Nutzer fuegt ihn ein -> antwort_lesen() + prompts_aus_antwort() -> gleiche
Nachbearbeitung wie bei Ollama (Dialoge woertlich einsetzen, Format-Saetze, Prompt-Check).
Kostenlos mit dem normalen Claude-Konto, kein API-Schluessel, keine Browser-Fernsteuerung.
"""
from __future__ import annotations

import sprache

import json
import re

import konzept as _konzept
import planer
import requisiten
import steckbrief as _sb

# Regeln aus den Projekt-Anweisungen (19.11.2026): Requisiten, Ort und Szenenuebergabe
REQUISITEN_REGELN = """PROPS, LOCATION & SCENE HANDOVER (each clip is rendered alone – H3 only shows what the prompt names):
- Keep the location fixed unless the briefing asks for a change: if the briefing names one place
  (e.g. living room, couch), every clip stays there – no exterior views, no other rooms. If the
  briefing implies the character stays put (e.g. "on the couch"), they never stand up or leave.
- Keep a running PROP STATE across all clips: for every prop, its exact current position
  (e.g. "on the coffee table, left of the mug", "in Tom's right hand", "under the left cushion").
- Props STAY where they are. A prop on the table in clip 3 is still on the table in clip 4, 5, …
  unless a character visibly picks it up or moves it, or the scene explicitly requires a change.
- A prop that is not used in a clip remains at its last position and is still described there
  whenever that area is in view (e.g. the establishing shot of the clip). Only a visible action
  in a shot may change its position, and the new position then carries forward.
- Each prop exists exactly once and is described exactly ONCE per moment, at its one current
  position. Never describe it held and placed at the same time, never list it twice.
- The first shot of every clip opens with the inherited prop state from the previous clip's
  final state, in the same wording (e.g. "the coffee table holds a single white mug and a
  face-down black smartphone, otherwise bare").
- Every shot ends with an explicit "Final state:" naming where each prop and character is.
- Use the same fixed wording for a prop in every clip and avoid look-alike props in one scene
  (one mug, not a mug plus a glass); write "a single …" for items that exist once.
- Introduce new props only with a visible or obvious origin; remove props only by a visible
  action (e.g. tossed out of frame). After removal, never mention them again.
- Place props where they make sense in real life; add the needed preconditions instead of
  letting objects appear from nowhere.
- In "konzept.motive", list every prop with its fixed description and its position history using arrows (→) between positions,
  e.g. "one black smartphone: coffee table (clips 1–3) → Tom's hand (4) → couch cushion (5–9),
  under the left cushion (13–19)".
"""
BILD_REGEL = "- image_prompt shows the props visible at the start of shot 1 in their inherited positions."

ANTWORT_BEISPIEL = {
    "konzept": {"grundidee": "…", "story_bogen": "…", "look": "…", "orte": ["…"], "figuren": ["Name: kurze Beschreibung"],
                "motive": ["one black smartphone: coffee table (clips 1–3) → Tom's hand (4) → …"]},
    "clips": [{"nr": 1, "label": "kurzer deutscher Titel", "idee": "deutsche Idee in einem Satz",
               "aktionen": [{"nr":1, "aktion":"Literal English action for this screenplay scene, including silent scenes"}],
               "shots": [{"start_sek": 0, "beschreibung": "English: inherited prop state, action …", "danach": "", "endzustand": "positions"},
                         {"start_sek": 4.5, "beschreibung": "English: continues from the previous final state … Final state: …"}],
               "soundscape": "English ambience and physical sound effects (Kurzfilm only)",
               "image_prompt": "English one-line opening still frame",
               "prompt_de": "kurze deutsche Zusammenfassung"}],
}


@sprache.ki_text
def auftrag_bauen(projekt: dict, kontext: dict, fenster: list[dict]) -> str:
    film = projekt.get("art") == "kurzfilm"
    infos = {i["nr"]: i for i in projekt.get("shot_infos") or []}
    figuren = planer.figuren_text(projekt) or "keine Referenzbilder"
    zeilen = []
    for f in fenster:
        i = infos.get(f["index"], {})
        dauer = float(f.get("end_seconds") or 0) - float(f.get("start_seconds") or 0)
        z = [f"CLIP {f['index']}: {float(f.get('start_seconds') or 0):.1f}–{float(f.get('end_seconds') or 0):.1f} s "
             f"(Dauer {dauer:.1f} s – alle start_sek kleiner als {dauer:.1f})"]
        if film:
            if i.get("szene"):
                z.append(f"  Szene {i.get('szene_nr')}: {i['szene']}")
            z.append("  Dialog (wird AUTOMATISCH wörtlich eingesetzt, nicht selbst schreiben – nur gut sichtbar inszenieren): "
                     + (" / ".join(i.get("dialoge") or []) or "keiner – niemand spricht"))
        else:
            teile = [x for x in (f.get("section_label"), f.get("energy"), i.get("suno_abschnitt")) if x]
            if teile:
                z.append("  Musik: " + ", ".join(map(str, teile)))
            z.append("  Gesungen: " + (" / ".join(i.get("zeilen") or []) or "instrumental / unbekannt"))
        zeilen.append("\n".join(z))
    regeln_film = planer.SYSTEM_KURZFILM.split("Short film specifics:", 1)[1].split("Answer fields", 1)[0] if film else \
        planer.SYSTEM_PROMPT.split("Music video specifics:", 1)[1].split("Answer fields", 1)[0]
    format_ = projekt.get("format", "16:9")
    beispiel = json.loads(json.dumps(ANTWORT_BEISPIEL))
    if not film:
        beispiel["clips"][0].pop("aktionen",None)
        beispiel["clips"][0].pop("soundscape")
    mit_bild = planer.bild_noetig(kontext)
    if not mit_bild:
        beispiel["clips"][0].pop("image_prompt", None)
    regeln = (requisiten.REGEL if film else "") + REQUISITEN_REGELN + (BILD_REGEL if mit_bild else "")
    if film:
        import kontinuitaet
        for f in fenster:
            regeln += f"\nClip {f['index']}\n" + kontinuitaet.vorgabe(projekt, f["index"])
    return f"""Hallo Claude! Ich nutze das Tool „Maestro Assistent AI“, das aus deiner Antwort automatisch Prompts für das
Videomodell MiniMax H3 (in der App Maestro) baut. Bitte schreib Regie-Konzept und Shot-Beschreibungen für mein
{'Kurzfilm' if film else 'Musikvideo'}-Projekt. Antworte NUR mit einem einzigen JSON-Codeblock im unten gezeigten Format.

=== PROJEKT ===
Name: {projekt.get('name', '')}
Art: {'Kurzfilm' if film else 'Musikvideo'} · Format: {format_}{' (HOCHFORMAT!)' if format_ in planer.HOCHFORMAT else ''}
{'Story' if film else 'Briefing'}:
{projekt.get('briefing') or '-'}
{('Drehbuch (Szenen):' + chr(10) + (projekt.get('szenen') or '-')) if film else ('Musikstil: ' + str((projekt.get('suno') or {}).get('style') or '-'))}

Figuren / Referenzbilder (Namen GENAU so verwenden): {figuren}
Maestros Referenz-Zuordnung:
{planer._referenz_inventar(kontext) or '-'}

=== CLIPS (Zeitfenster von Maestro, bitte genau {len(fenster)} Clips liefern) ===
{chr(10).join(zeilen)}

=== REGELN FÜR H3 (bitte strikt einhalten) ===
{planer.H3_REGELN}
{regeln_film.strip()}
- Ohne Dialog pro Clip 1–3 Shots. Bei Dialog genau ein Shot je Zeile, in Reihenfolge. "beschreibung" nur vor der Rede, "danach" für folgende Aktion, "endzustand" für alle Positionen (Englisch); der erste Shot hat start_sek 0.
- Figuren mit FESTEM AUSSEHEN (Steckbrief): Kleidung, Haare und Accessoires NICHT beschreiben – das Tool setzt
  den Steckbrief wortgleich in jeden Clip ein. Nur Handlung und Position schreiben.
- Jeder Clip wird einzeln gerendert: Figuren, Kostüme und Requisiten in jedem Clip gleich beschreiben;
  jeder Clip setzt am Endbild des vorherigen an.
- HALTUNG: Jeder Clip beginnt in genau der Haltung, in der der letzte „Final state“ des vorigen Clips endet (sitzt bleibt sitzend). Sollen sie stehen oder gehen, zuerst das Aufstehen zeigen ("rise from the table, then …"). Haltungssprünge nur bei Ortswechsel.
- FEHLERVORBEUGUNG (aus gerenderten Videos): Jede Figur am Ort in Shot 1 nennen (auch im Hintergrund) · kleine Spuren klein halten („only on his soles, the floor stays clean“) · keine Spiegelbilder von Personen · Sitzplätze genau angeben (gleiche Bank/gleiche Seite oder gegenüber) · Wege um Möbel herum („around the table end, never through it“) · Möbel, an denen gespielt wird, bleiben „visible at the side of the frame“ · Ablegen: „holds it until it touches the floor, then lets go“ · bei Umarmungen sagen, wer den Gegenstand „the whole time“ hält · Nahaufnahmen von Gegenständen nennen die Fläche („on the floor, no table“) · Einzelstücke: „exactly one candelabra in the whole scene“ · Sitzen am Tisch: „knees under the tabletop, bodies fully behind the table edge, never passing through the table“ · FESTE MÖBEL: Bank oder Stühle am Tisch stehen in JEDEM Clip mit diesem Tisch (auch leer), nicht nur dort, wo jemand sitzt · GESANG: In jedem Clip mit gesungenen Zeilen singt der Sänger sichtbar („Michael sings …“), auch beim Gehen – sonst kein Lippensync · LEBENSGROSSE FIGUREN/STATUEN immer mit Material und Sockel („carved wooden statue on a round wooden base, visible wood grain“), sonst werden sie zu echten Menschen und verdoppeln sich · keine verneinten Personen („not a person“, „no people“) – positiv beschreiben · Lage von GEGENSTÄNDEN immer nach Bildseite („on the right side of the frame“), nie „on his right“ · Gruppen POSITIV beschreiben („spread out in small clusters of two or three at different depths, chatting with each other, turned partly away from the camera“), nie „not in a line“/„not looking at the camera“ – H3 setzt sonst genau das ins Bild · Einzelne Möbel mit fester FORM in jedem Clip („one round high wooden standing table on a single central post“), im Ortstext Einzahl · Statuen/Figuren mit festem Aussehen (Gesicht, Bart, Farben, Hände) und fester Bildseite, wortgleich in jedem Clip · Tageszeit und Licht in jedem Clip gleich („it is night in every shot and the sky stays dark“) · FESTE GEGENSTÄNDE (Statuen, Figuren) pro Shot nur EINMAL vorstellen – kurzer Name („the Santa statue“) oder volle Beschreibung, nie beides; Lage genau und in jedem Clip gleich („at the stall's right front corner“), nie „at its corner“/„nearby“; Haltung ändert sich nie · ORTSPLAN: große feste Elemente (Buden, Karussell, Bäume, Bühne) stehen in jedem Clip auf der Seite wie im Ortsbild, nie die Gegenseite schreiben · NEBENFIGUREN tun, was die Szene nahelegt (an Bar/Markt halten und trinken sie), mit Requisiten, die deutlich anders aussehen als die der Hauptfigur · BERÜHRUNG (Arm um die Schulter, Arm in Arm, Umarmung, Tanzen) nur mit einer Person mit NAMEN und festem Aussehen („Jonas, the man in the navy parka“), nie mit „one friend“/„a guest“ – jeder Clip wird allein gerendert, im nächsten Clip wäre es eine andere Person; den Namen in allen folgenden Clips weiterverwenden · FLUSS: Die Clips sind eine durchgehende Aufnahme, solange kein Schnitt gewollt ist – Shot 1 beginnt im gleichen Bildausschnitt und in der gleichen Kamerarichtung, in denen der vorige Clip endete; eine unfertige Bewegung („Final state: … walking left“) läuft im nächsten Clip weiter („still walking left, …“); neue Totalen nur beim Wechsel des Liedabschnitts, dann Shot 1 mit „Cut:“ beginnen · BILDSEITEN: jeder „Final state“ nennt, wer links/rechts im Bild steht („Viktor on the left side of the frame, Raven on the right“); der nächste Clip behält die Seiten, Seitenwechsel nur durch sichtbares Hinübergehen.
- HÄNDE: Hält eine Figur einen Gegenstand UND die Hand einer anderen Figur, liegt der Gegenstand in der Außenhand; nenne beide Hände und wer links im Bild steht (z. B. "Raven stands on the left of the frame, the rose in her right hand (outer hand); her left hand holds Tom's right hand"). Nie eine Hand für beides.
- "beschreibung", "soundscape"{' und "image_prompt"' if mit_bild else ''} auf ENGLISCH; "label", "idee" und "prompt_de" auf Deutsch.
- Keine Format-Sätze, keine Dialoge und keine <d>-Tags schreiben – das ergänzt das Tool selbst.
- KEINE Zeitangaben in "beschreibung" (nicht „At 7.0s“, „at 12 seconds“, „[Shot 2]“) – die Zeit steht nur in "start_sek".

{regeln}

=== ANTWORTFORMAT (nur dieser JSON-Block, keine Erklärungen) ===
```json
{json.dumps(beispiel, ensure_ascii=False, indent=2)}
```
"""


ZIELE = {"chatgpt": {"name": "ChatGPT", "url": "https://chatgpt.com/"},
         "claude": {"name": "Claude", "url": "https://claude.ai/new"},
         "gemini": {"name": "Gemini", "url": "https://gemini.google.com/app"}}


@sprache.ki_text
def auftrag_gemini(projekt: dict, kontext: dict, fenster: list[dict]) -> str:
    """Gemini-Vorlage des Nutzers (19.11.2026), mit den Projektdaten gefuellt. Gleiches JSON wie bei Claude."""
    film = projekt.get("art") == "kurzfilm"
    infos = {i["nr"]: i for i in projekt.get("shot_infos") or []}
    format_ = projekt.get("format", "16:9")
    hoch = format_ in planer.HOCHFORMAT
    figuren = [f"{b['label']} (character{', ' + b['beschreibung'] if b.get('beschreibung') else ''}"
               + (f"; FESTES AUSSEHEN, wird automatisch eingefügt – Kleidung/Haare NICHT selbst beschreiben: {_sb.voll(b)}"
                  if _sb.voll(b) else '') + ")"
               for b in projekt.get("bilder") or [] if b.get("rolle", "character") == "character"]
    import baukasten
    orte = [f"{b['label']} ({'location' if b.get('rolle') == 'scene' else b.get('rolle')}"
            + (f"; FESTER ORT, wird automatisch eingefügt – in jedem Clip dort bleiben: {planer.eine_zeile(b['steckbrief'])}"
               if b.get("rolle") == "scene" and planer.eine_zeile(b.get("steckbrief")) else "") + ")"
            for b in projekt.get("bilder") or [] if b.get("rolle") in ("scene", "style")]
    if _sb.ohne_mikro(projekt):
        orte.append("KEINE MIKROFONE – weder in der Hand noch auf Ständern, auch nicht als Requisite oder im Endzustand")
    clips = []
    for f in fenster:
        i = infos.get(f["index"], {})
        dauer = float(f.get("end_seconds") or 0) - float(f.get("start_seconds") or 0)
        z = [f"- **CLIP {f['index']}:** `{float(f.get('start_seconds') or 0):.1f}–{float(f.get('end_seconds') or 0):.1f} s` "
             f"(Dauer `{dauer:.1f}` s – alle `start_sek` kleiner als `{dauer:.1f}`)"]
        if film:
            z.append(f"  - **Handlung / Szenen:** {i.get('szene') or 'Geschichte logisch weitererzählen'}")
            dlg = " / ".join(f"{d.split(':', 1)[0]}: „{d.split(':', 1)[1].strip()}“" if ":" in d else d for d in i.get("dialoge") or [])
            z.append("  - **Dialog (wird von Maestro automatisch eingesetzt – NICHT in den Text schreiben, nur Lippenbewegung & "
                     f"Reaktion inszenieren):** {dlg or 'Kein Dialog – niemand spricht'}")
        else:
            teile = [str(x) for x in (f.get("section_label"), f.get("energy"), i.get("suno_abschnitt")) if x]
            z.append(f"  - **Musik:** {', '.join(teile) or '-'}")
            z.append("  - **Gesungen (nur als Stimmung, nicht als Text ins Bild):** " + (" / ".join(i.get("zeilen") or []) or "instrumental"))
        clips.append("\n".join(z))
    beispiel = json.loads(json.dumps(ANTWORT_BEISPIEL))
    beispiel["konzept"]["look"] = "English visual style, lighting, and framing description…"
    beispiel["clips"][0]["shots"][0]["beschreibung"] = "English shot description in present tense…"
    beispiel["clips"][0]["shots"][1]["beschreibung"] = "English continuation preserving blocking and props…"
    beispiel["clips"][0]["image_prompt"] = "English one-line opening still frame matching shot 1, no text."
    if film:
        beispiel["clips"][0]["soundscape"] = "English room tone and physical SFX only, no voices or music."
    else:
        beispiel["clips"][0].pop("aktionen",None)
        beispiel["clips"][0].pop("soundscape", None)
    mit_bild = planer.bild_noetig(kontext)
    if not mit_bild:
        beispiel["clips"][0].pop("image_prompt", None)
    regeln = (requisiten.REGEL if film else "") + REQUISITEN_REGELN + (BILD_REGEL if mit_bild else "")
    if film:
        import kontinuitaet
        for f in fenster:
            regeln += f"\nClip {f['index']}\n" + kontinuitaet.vorgabe(projekt, f["index"])
    return f"""Du bist der Regie- und Prompt-Architekt für das lokale KI-Videostudio **Blizaine/Maestro (Director Mode)** und erzeugst strukturierte JSON-Produktionspläne für **MiniMax H3**.

### AUFGABE
Erstelle auf Basis der untenstehenden Projektdaten das Regie-Konzept und die Clip-/Shot-Beschreibungen.
**WICHTIG:** Antworte AUSSCHLIESSLICH mit einem einzigen validen `json`-Codeblock. Keine Begrüßung, keine Erklärungen, kein Text davor oder danach. Liefere genau {len(fenster)} Clips.

---

### PROJEKTDATEN
- **Projektname:** {projekt.get('name') or '-'}
- **Art & Format:** {'Kurzfilm' if film else 'Musikvideo'} · **{format_} {'Hochformat' if hoch else 'Querformat' if format_ in ('16:9', '21:9') else ''}**
- **Story / Idee:** {' '.join((projekt.get('briefing') or '-').split())}
- **Figuren (Namen EXAKT so verwenden, nie „the couple“, „the pair“, „both of them“ – sonst erfindet H3 ein zusätzliches Paar):** {', '.join(figuren) or 'keine Referenzbilder'}
{baukasten.anweisung(projekt)}
- **Orte / Requisiten (EXAKT so verwenden):** {', '.join(orte) or '-'}
- **Referenz-Logik:** Figuren übernehmen nur Identität/Aussehen (nicht Pose/Hintergrund). Location-Referenzen definieren Architektur, Licht und Materialien (ohne zufällige Hintergrundpersonen).
- **Maestros Referenz-Zuordnung:** {' '.join((planer._referenz_inventar(kontext) or '-').split())}
{('- **Drehbuch:** ' + ' | '.join(l.strip() for l in (projekt.get('szenen') or '').splitlines() if l.strip())) if film and projekt.get('szenen') else ''}

### CLIPS & ZEITFENSTER (exakt einhalten)
{chr(10).join(clips)}

---

### STRIKTE REGELN FÜR MINIMAX H3 & MAESTRO
1. **Sprache:** `beschreibung`, `soundscape`{', `image_prompt`' if mit_bild else ''} und `look` zwingend auf **ENGLISCH**; `grundidee`, `story_bogen`, `orte`, `figuren`, `motive`, `label`, `idee` und `prompt_de` auf **DEUTSCH**.
2. **Aufbau & Zeit:** Präsens, chronologisch, inklusive klarem Endzustand (`FINAL STATE`). Ohne Dialog 1–3 Shots pro Clip. Sonst genau ein Shot je Dialogzeile, Aktion davor in beschreibung, danach in danach, Positionen in endzustand, alles Englisch; erster Shot hat immer `start_sek: 0.0`. Genug Zeit pro Aktion lassen.
3. **Kontinuität (Blocking):** Neue Shots setzen physisch exakt am Endzustand des vorherigen Shots an (kein erneutes Betreten/Hinsetzen). Wiederkehrende Requisiten und Outfits in jedem Clip identisch benennen (z. B. immer `"a red-and-white striped candy cane"`). Keine Duplikate derselben Figur im Bild.
4. **Bildkomposition{' (HOCHFORMAT 9:16!)' if hoch else ''}:** Zwei Personen NIEMALS nebeneinander („side by side“ / „next to each other“) platzieren, sondern in der Tiefe gestaffelt (Over-the-Shoulder, eine Figur näher an der Kamera, Dreiviertelprofil) oder im engen Medium Close-Up.
5. **Kamera:** Kamera bleibt immer waagerecht (`LEVEL`) – kein Dutch Angle, kein Rollen, Kippen oder Drehen. Nur ruhige, motivierte Bewegungen (slow push-in, pull-back, pan, steady follow).
6. **Dialog & Blickrichtung:** Keine gesprochenen Wörter, Zitate oder `<d>`-Tags schreiben! Nur der gerade sprechende Charakter bewegt die Lippen; Figuren schauen sich an (nie in die Kamera). Kein Text/Untertitel/Logos im Bild.
7. **Soundscape:** {'Nur Umgebungsgeräusche und physische Soundeffekte auf Englisch. **KEINE** Stimmen, Gemurmel, Gelächter-Audio oder Musik (außer explizit verlangt).' if film else 'Beim Musikvideo kein Feld soundscape – der Song ist die Tonspur.'}
8. **Keine Zeitangaben** in `beschreibung` (nicht „At 7.0s“, „[Shot 2]“) – die Zeit steht nur in `start_sek`.
9. **Requisiten, Ort & Szenenübergabe:** siehe Block unten – gilt über ALLE Clips hinweg.
10. **Keine unbenannten Personen** („a woman“, „the bartender“), außer sie sind ausdrücklich gewollt – sonst erfindet H3 zusätzliche Figuren.
11. **Geräte ausrichten:** Bei Keyboard, Synthesizer, Klavier, DJ-Pult, Mischpult oder Schlagzeug immer sagen, wohin die Vorderseite zeigt (z. B. `"the keys face MrMcRap2, who stands behind it; the camera sees its back panel"`). Nie kopfüber.
12. **Hand-Requisiten** (Mikro, Glas, Handy) möglichst nicht weitergeben – höchstens einmal im ganzen Video wechseln sie den Besitzer; die Mikrofon-Regel jeder Figur gilt immer.

{regeln}

---

### EXAKTES ZIELFORMAT
```json
{json.dumps(beispiel, ensure_ascii=False, indent=2)}
```
"""


def _ohne_kommentar(zeile: str) -> str:
    """// Kommentar am Zeilenende entfernen, aber nicht innerhalb von Strings (z. B. https://)."""
    in_str, esc = False, False
    for i, ch in enumerate(zeile):
        if esc:
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str and zeile.startswith("//", i):
            return zeile[:i].rstrip()
    return zeile


def antwort_lesen(text: str) -> dict:
    """JSON aus der eingefuegten Claude-Antwort holen (Codeblock oder erstes {...})."""
    daten = json_lesen(text)
    if not isinstance(daten.get("clips"), list):
        raise ValueError("Im JSON fehlt die Liste „clips“.")
    return daten


def json_lesen(text: str) -> dict:
    """Ein JSON-Objekt aus einer eingefuegten KI-Antwort holen (Codeblock, Kommentare, Komma am Ende werden toleriert)."""
    text = (text or "").strip()
    if not text:
        raise ValueError("Bitte zuerst die Antwort von Claude einfügen.")
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    roh = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    if not roh:
        raise ValueError("In der Antwort wurde kein JSON-Block gefunden. Bitte die komplette Antwort von Claude kopieren.")
    ohne_komm = "\n".join(_ohne_kommentar(z) for z in roh.splitlines())
    for versuch in (roh, re.sub(r",\s*([}\]])", r"\1", roh), re.sub(r",\s*([}\]])", r"\1", ohne_komm),
                    roh.replace("„", '"').replace("“", '"')):
        try:
            daten = json.loads(versuch)
            break
        except json.JSONDecodeError as e:
            fehler = e
    else:
        raise ValueError(f"Die Antwort ist kein gültiges JSON (Zeile {fehler.lineno}, Spalte {fehler.colno}). "
                         "Bitte die Antwort vollständig kopieren – notfalls die KI bitten: „Bitte nur den JSON-Block erneut senden.“")
    if not isinstance(daten, dict):
        raise ValueError("Die Antwort enthält kein JSON-Objekt.")
    return daten


def uebernehmen(projekt: dict, fenster: list[dict], daten: dict) -> tuple[list[dict], list[str]]:
    """Konzept setzen und Prompts bauen. Rueckgabe (prompts, hinweise)."""
    hinweise = []
    nach_nr = {}
    for c in daten.get("clips") or []:
        try:
            nach_nr[int(c.get("nr"))] = c
        except (TypeError, ValueError):
            continue
    fehlen = [f["index"] for f in fenster if f["index"] not in nach_nr]
    if fehlen:
        raise ValueError(f"In der Antwort fehlen die Clips {', '.join(map(str, fehlen))} (erwartet: {len(fenster)} Clips). "
                         "Bitte die KI bitten: „Bitte alle Clips vollständig liefern.“")
    k = dict(daten.get("konzept") or {})
    k["shots"] = [{"nr": n, "idee": planer.eine_zeile(nach_nr[n].get("idee"))} for n in sorted(nach_nr)]
    projekt["konzept"] = _konzept.requisiten(_konzept.bereinigen(k, len(fenster)), projekt)
    projekt["_shot_infos"] = {i["nr"]: i for i in projekt.get("shot_infos") or []}
    import requisiten
    film = projekt.get("art") == "kurzfilm" or requisiten.kompakt(projekt)
    prompts = []
    for f in fenster:
        c = nach_nr[f["index"]]
        ergebnis = {"aktionen":c.get("aktionen"),"label": c.get("label"), "image_prompt": c.get("image_prompt"), "prompt_de": c.get("prompt_de"),
                    "soundscape": c.get("soundscape") if film else "", "_figuren": planer.namen(projekt),
                    "shots": [s for s in (c.get("shots") or []) if isinstance(s, dict)]}
        if planer._ist_deutsch(" ".join(str(s.get("beschreibung") or "") for s in ergebnis["shots"])):
            hinweise.append(f"Clip {f['index']}: Beschreibung ist teilweise deutsch – im Prompt-Check rot markiert.")
        if film:
            aus = planer.kurzfilm_nachbearbeiten(ergebnis, projekt, f)
        else:
            aus = planer._antwort_aufbereiten(ergebnis, f, mit_ton=False, format_=projekt.get("format", ""))
        prompts.append(aus)
    return prompts, hinweise
