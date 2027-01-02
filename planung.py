"""Planen: Kontext von Maestro holen, Prompts schreiben, Plan pruefen lassen (prepare).

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import dialogplan
import lernzeit

import steckbrief
import kontinuitaet

import protokoll

import aufloesung
import ausschnitt
import claude_bruecke
import drehbuch
import prompt_sprache
import hashlib
import json
import konzept
import os
import planer
import pruefung as promptcheck
import re
import schutz
import sprache
import stil
import subprocess
import suno
import zeiten
from mcp_client import MaestroFehler
from ollama_client import OllamaFehler
from pathlib import Path
from umgebung import whisper_python, whisper_vorhanden
from zustand import AKTUELL, BASIS, CONFIG, DATEN, mcp, melden, ollama
# ------------------------------------------------------------ Arbeitsschritte
def kontext_holen(projekt: dict, _neuversuch: bool = False) -> dict:
    m = mcp()
    refs = []
    kurzfilm = projekt.get("art") == "kurzfilm"
    if not kurzfilm:
        song_ref = planer.hochladen(m, Path(projekt["song"]), melden)
        refs.append({"id": "song", "type": "audio", "role": "drive", "label": Path(projekt["song"]).stem, "asset": song_ref})
    for i, bild in enumerate(projekt["bilder"], start=1):
        ref = planer.hochladen(m, Path(bild["pfad"]), melden)
        eintrag = {"id": f"ref-{i}-{planer.sicherer_name(bild['label']).lower()}", "type": "image",
                   "role": bild.get("rolle", "character"), "label": bild["label"], "asset": ref}
        if bild.get("rolle", "character") == "character":
            # Maestro verknuepft Stimme und Gesicht ueber character_name (nicht ueber label).
            # Die Rolle traegt den Namen (wie bei Stimmen "the voice of X"): Mit der Rolle
            # "character" hiessen bei mehreren Figuren alle Subjects "character" -> Fehler
            # "Reference identity 'character' matches multiple visible subjects" (v1.7.8).
            eintrag.update(role=bild["label"], image_intent="identity", character_name=bild["label"])
        elif bild.get("rolle") == "object":   # v1.29.0: Gegenstand/Requisit (Maestro: object reference)
            eintrag.update(role=bild["label"], image_intent="object")
        refs.append(eintrag)
    pfade = {str(b.get("pfad")) for b in projekt["bilder"]}
    for i, g in enumerate(steckbrief.gegenstaende(projekt), start=1):   # v1.29.0: Bild eines festen Gegenstands
        if not g.get("bild") or g["bild"] in pfade:
            continue
        if not Path(g["bild"]).is_file():
            melden(f"Bild für „{g['name']}“ nicht gefunden: {g['bild']}")
            continue
        ref = planer.hochladen(m, Path(g["bild"]), melden)
        refs.append({"id": f"obj-{i}-{planer.sicherer_name(g['name']).lower()}", "type": "image", "role": g["name"],
                     "image_intent": "object", "label": g["name"], "asset": ref})
        pfade.add(g["bild"])
    bilder_refs = [r for r in refs if r["type"] == "image"]
    if len(bilder_refs) > 9:   # Maestro/H3: hoechstens 9 Bildreferenzen – ueberzaehlige Gegenstandsbilder weglassen
        weg = [r for r in bilder_refs if r.get("image_intent") == "object"][:len(bilder_refs) - 9]
        refs = [r for r in refs if r not in weg]
        melden("Zu viele Bilder für H3 (höchstens 9) – ohne Bild: " + ", ".join(r["label"] for r in weg))
    projekt["stimmen_audio"] = {}
    if kurzfilm:
        # Stimmproben: Audio-Referenz mit Rolle "voice"; das Label = Figurenname, darueber verknuepft Maestro Stimme und Gesicht
        for bild in projekt["bilder"]:
            if bild.get("rolle", "character") != "character" or not bild.get("stimme"):
                continue
            pfad = Path(bild["stimme"])
            if not pfad.is_file():
                melden(f"Stimmprobe nicht gefunden: {pfad}")
                continue
            ref = planer.hochladen(m, pfad, melden)
            nr = len(projekt["stimmen_audio"]) + 1
            refs.append({"id": f"voice-{nr}-{planer.sicherer_name(bild['label']).lower()}", "type": "audio",
                         # Maestro sucht den Figurennamen in "role" (wie im eigenen Director: "the voice of Tom")
                         "role": f"the voice of {bild['label']}", "audio_intent": "voice",
                         "label": bild["label"], "character_name": bild["label"], "asset": ref})
            projekt["stimmen_audio"][bild["label"].strip().lower()] = nr
        if projekt["stimmen_audio"]:
            melden("Stimmproben: " + ", ".join(projekt["stimmen_audio"]) + ".")
    if kurzfilm:
        brief = projekt["briefing"]
        szenen = drehbuch.zerlegen(projekt.get("szenen", ""), planer.namen(projekt))
        if szenen:
            zeilen = []
            for i, sz in enumerate(szenen, start=1):
                zeilen.append(f"{i}. {sz['text'] or 'Dialogszene'}")
                zeilen += [f"   {d['name']}: \"{d['text']}\"" for d in sz["dialoge"]]
            brief += "\n\nSzenen (Drehbuch):\n" + "\n".join(zeilen)
        body = {"workflow": "director.story", "brief": brief, "references": refs,
                "duration_seconds": float(projekt.get("dauer") or 30)}
    else:
        body = {"workflow": "director.music_video", "brief": projekt["briefing"], "references": refs}
    # Getrennte Clips statt "Seamless": unser Plan schneidet ohnehin zwischen den Shots. Ausserdem
    # lehnt Maestro das Nachdrehen einzelner Clips ab, wenn Seamless im Projekt gespeichert ist und
    # das Modell (z. B. H3 Fused 4-Step) es nicht kann.
    import baukasten
    if vorgabe := baukasten.anweisung(projekt):
        body["brief"] += "\n\n" + vorgabe
    body["params"] = {"seamless": False}
    if kurzfilm and projekt.get("max_shot_frames"):   # Test W: Clip-Länge passend zum Dialog (cliplaenge.py)
        body["params"]["director_max_shot_frames"] = int(projekt["max_shot_frames"])
    if projekt.get("self_refiner"):
        # Maestro 4.3: optionaler Self Refiner fuer H3 Fused Frames/References (Director-Parameter)
        body["params"]["video_self_refiner"] = 1
    if projekt.get("modell"):
        body["model_type"] = projekt["modell"]
    if projekt.get("aufloesung"):
        body["resolution"] = projekt["aufloesung"]
    melden("Maestro plant die Shots fuer den Kurzfilm ..." if kurzfilm
           else "Maestro analysiert den Song (Beat, Abschnitte, Energie) ...")
    try:
        kontext = m.aufruf("get_creation_context", {"body": body})
    except MaestroFehler as e:
        text = str(e)
        if "video_self_refiner" in text and projekt.get("self_refiner"):
            raise MaestroFehler("Maestro lehnt den Self Refiner ab (" + text[:300] + "). Bitte das Häkchen "
                                "„Self Refiner“ entfernen – die Funktion braucht Maestro 4.3 und ein H3-Fused-Modell.") from e
        if "maximum shot frames" in text:   # Test Z: ohne Referenzbild nimmt Maestro das Frames-Modell, und das kennt hier keine Clip-Länge
            raise MaestroFehler("Maestro kann mit diesem Modell keine Clips einteilen. " + (
                "Es ist kein Bild einer Figur ausgewählt. Bitte unter „Charaktere & Referenzbilder“ mindestens ein Bild anklicken."
                if not bilder_refs else "Bitte unter „Technik“ ein H3-Modell mit Referenzen wählen.")) from e
        if any(x in text.lower() for x in ("asset not found", "unknown asset", "not been imported")) and not _neuversuch:
            melden("Maestro kennt die hochgeladenen Dateien nicht mehr, lade einmal neu hoch ...")
            planer.upload_cache_leeren()
            return kontext_holen(projekt, _neuversuch=True)
        raise MaestroFehler("Maestro lehnt die Anfrage ab: " + text[:600]) from e
    if not isinstance(kontext, dict) or "context_id" not in kontext:
        raise MaestroFehler("Unerwartete Antwort von get_creation_context: " + str(kontext)[:500])
    return kontext


def clip_details(projekt: dict, text: str, vorher: str) -> dict:
    """Textvergleich für die Anzeige. Eine Abweichung ist kein Renderverbot."""
    def genannt(name):
        return bool(name and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text, re.I))

    namen = planer.namen(projekt) + list(steckbrief.nebenfiguren(projekt))
    erster = re.split(r"\[Shot\s+2\]", text, maxsplit=1, flags=re.I)[0]
    start = re.split(r"Final state:", erster, maxsplit=1, flags=re.I)[0]
    ende = steckbrief.letzter_endzustand(vorher)
    # Nur sichtbare Erwähnungen zählen. Aus einem Griff folgt noch keine Übergabe.
    szene = re.split(r"\bSoundscape\s*:", re.sub(r"<d>.*?</d>", "", text, flags=re.I | re.S), flags=re.I)[0]
    def verneint(pos):
        return re.search(r"\b(?:no|without|never|not|doesn't|don't|kein\w*|ohne)\b"
                         r"(?:\s+(?!(?:and|but|und|aber)\b)[\w'-]+){0,6}\s*$",
                         szene[max(0, pos-70):pos], re.I)

    def sichtbar(wort):
        return wort and any(not verneint(m.start()) for m in re.finditer(r"(?<!\w)" + re.escape(wort) + r"(?!\w)", szene, re.I))

    objekte = [g for g in steckbrief.gegenstaende(projekt) if sichtbar(g["name"]) or sichtbar(g["aussehen"])]
    requisiten = [g["name"] for g in objekte]
    bekannt = " ".join(g["name"] + " " + g["aussehen"] for g in objekte)
    becher = re.compile(r"\b(?:cup|mug|becher|glühweinbecher|tasse)\b", re.I)
    for m in re.finditer(r"\b(?:cup|mug|goblet|wineglass|glass|gift|bottle|phone|smartphone|microphone|guitar|book|bag|"
                         r"umbrella|lantern|suitcase|bouquet|camera bag|candle|key|teapot|plate|sword|ball|"
                         r"becher|glühweinbecher|tasse|flasche|handy|mikrofon|gitarre)\b", szene, re.I):
        if verneint(m.start()) or (m.group().lower()=="glass" and not kontinuitaet.GLAS.match(szene,m.start())):
            continue
        wort = m.group().lower()
        if becher.fullmatch(wort) and becher.search(bekannt):
            continue
        if not re.search(r"\b" + re.escape(wort) + r"\b", bekannt, re.I) and wort not in requisiten:
            requisiten.append(wort)
    import requisiten as register
    for key,o in register.inventar(projekt).items():
        if o.en and sichtbar(o.en) and o.en not in requisiten:
            requisiten[:]=[w for w in requisiten if w!=key and not o.en.endswith(" "+w)]
            requisiten.append(o.en)
    if projekt.get("beats") and ende:   # Zustände stehen im Startbild als einzelne Sätze
        flach = " ".join(start.casefold().split())
        if all(teil.strip().casefold() in flach for teil in ende.strip(" .").split(", ")):
            start += ende
    vergleich = not vorher or not ende or steckbrief.uebergabe_satz(vorher, text, projekt)
    return {
        "figuren": [n for n in dict.fromkeys(namen) if genannt(n)],
        "requisiten": requisiten,
        "ende": steckbrief.letzter_endzustand(text),
        "anschluss": bool(vorher and vergleich and (not ende or ende not in start)),
    }


def _clips_anzeige(fenster: list, prompts: list) -> list:
    import bausteine
    import singen
    clips = [{
        **clip_details(AKTUELL, p["video_prompt"], prompts[i-1]["video_prompt"] if i else ""),
        "nr": f["index"], "id": f["id"],
        "zeit": f"{f.get('start_seconds', 0):.1f}-{f.get('end_seconds', 0):.1f} s",
        "abschnitt": p.get("szene") or (AKTUELL.get("_shot_infos", {}).get(f["index"]) or {}).get("suno_abschnitt")
                     or f.get("section_label") or "", "energie": f.get("energy") or "",
        "label": p.get("label", ""), "video_prompt": p["video_prompt"],
        "image_prompt": p.get("image_prompt", ""), "prompt_de": p.get("prompt_de", ""),
        "image_de": p.get("image_de", ""), "sprachfehler": p.get("sprachfehler", []),
        "sprachstellen": p.get("sprachstellen", {}), "licht_weg": p.get("licht_weg") or [],
        "zeilen": (AKTUELL.get("_shot_infos", {}).get(f["index"]) or {}).get("zeilen") or [],
        "idee": konzept.shot_idee(AKTUELL.get("konzept") or {}, f["index"]),
        "dialoge": [drehbuch.zeilentext(d) for d in (AKTUELL.get("dialog_plan") or {}).get(str(f["index"]), [])],
        "dauer": float(f.get("end_seconds", 0)) - float(f.get("start_seconds", 0)),
        "warnungen": bausteine.ohne_fehlalarm(drehbuch.dialog_check(AKTUELL, f["index"], p["video_prompt"]) + singen.hinweise(AKTUELL, f, p["video_prompt"]) + bausteine.hinweise(AKTUELL, f["index"], p["video_prompt"]) + promptcheck.pruefen(p["video_prompt"], float(f.get("end_seconds", 0)) - float(f.get("start_seconds", 0)),
                                      AKTUELL.get("format", ""), planer.namen(AKTUELL), steckbrief.steckbriefe(AKTUELL), **steckbrief.pruef_extras(AKTUELL)), p["video_prompt"]),
    } for i, (f, p) in enumerate(zip(fenster, prompts))]
    aktualisiere_zustaende(AKTUELL, clips)
    return clips


def aktualisiere_zustaende(projekt, clips):
    vorher = ""
    for c in clips:
        text = c.get("video_prompt","")
        report = kontinuitaet.bericht(projekt,c.get("nr"),text,vorher,c.get("prompt_de"))
        c["zustaende"] = report["zustaende"]
        c["warnungen"] = [w for w in c.get("warnungen") or [] if w["regel"]!="kontinuitaet"] + report["hinweise"]
        import requisiten
        de = {o.en:o.de for o in requisiten.inventar(projekt).values()}
        c["requisiten_de"] = [de.get(w,kontinuitaet.DINGE.get(kontinuitaet.ALIAS.get(w), (w,))[0]) for w in c.get("requisiten") or []]
        vorher = text



def titelkarten(projekt: dict) -> list:
    """Vor- und Abspann als Maestro-Titelkarten (exakter Text, CPU-Render, wird ans Video gehaengt)."""
    karten = []
    t = projekt.get("titelkarten") or {}
    for rolle, feld in (("opening", "vorspann"), ("end", "abspann")):
        text = (t.get(feld) or "").strip()
        if not text:
            continue
        try:
            dauer = min(15.0, max(0.5, float(t.get("dauer") or 3)))
        except ValueError:
            dauer = 3.0
        karte = {"text": text[:500], "role": rolle, "style": t.get("stil") if t.get("stil") in ("minimal", "classic", "bold") else "classic",
                 "duration_seconds": dauer}
        unter = (t.get(feld + "_unter") or "").strip()
        if unter:
            karte["subtitle"] = unter[:1000]
        for schluessel, farbe in (("background_color", t.get("hintergrund")), ("text_color", t.get("textfarbe"))):
            if isinstance(farbe, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", farbe):
                karte[schluessel] = farbe.upper()
        karten.append(karte)
    return karten


def vorbereiten(projekt: dict, kontext: dict, fenster: list, prompts: list) -> None:
    projekt["prepared_id"] = None
    for p in prompts:
        planer.bildfelder_anpassen(p, kontext)
    if projekt.get("_wortgetreu"):
        return _fertig_pruefen(projekt, kontext, fenster, prompts)
    offen = steckbrief.orte_ohne_steckbrief(projekt)
    if offen:    # Ort aus dem Konzept (oft deutsch) einmal uebersetzen und merken
        auto = dict(projekt.get("orte_auto") or {})
        for name, text in offen:
            try:
                auto[name] = steckbrief.ort_uebersetzen(ollama(), name, text)
            except Exception as e:   # ohne Ollama: dann eben ohne Ort-Satz, aber sagen
                melden(f"Ort „{name}“ konnte nicht übersetzt werden ({e}) – bitte einen Ort-Steckbrief eintragen.")
        projekt["orte_auto"] = {n: t for n, t in auto.items() if t}
    if steckbrief.nebenfiguren_ohne_steckbrief(projekt):   # Gaeste, Tante … einmal festes Aussehen geben (v1.17.0)
        neu = steckbrief.nebenfiguren_ergaenzen(projekt, ollama(), melden)
        if neu:
            melden("Nebenfiguren bekommen ein festes Aussehen: " + ", ".join(neu)
                   + " (änderbar auf Seite 2 unter „Nebenfiguren“).")
    import buehne
    if not projekt.get("kulisse_fest") and not projekt.get("gegenstaende_abgelehnt") and not buehne.aktiv(projekt):   # das Instrument ist beweglich   # v1.29.0: Statuen fest; v1.30.0: auch Baeume/Brunnen, neue dazu
        bekannt = {g.get("name") for g in projekt.get("gegenstaende") or []} | set(projekt.get("gegenstaende_entfernt") or [])
        def schon_da(g):   # v1.30.2: "the fir tree" ist schon als "the small fir tree" angelegt
            kurz = g["name"].lower().removeprefix("the ")
            return g["name"] in bekannt or any(kurz in str(n or "").lower() for n in bekannt)
        vorschlag = [g for g in steckbrief.gegenstaende_vorschlagen(prompts) if not schon_da(g)]
        # Test Z8: Was das Drehbuch bewegt, ist nicht fest. Was liegen bleibt, bekommt seinen Platz.
        import requisiten
        vorschlag = [g for g in vorschlag if requisiten.platz_uebernehmen(projekt, g)]
        if vorschlag:
            projekt["gegenstaende"] = list(projekt.get("gegenstaende") or []) + vorschlag
            melden("Feste Gegenstände erkannt: " + ", ".join(g["name"] for g in vorschlag)
                   + " – Aussehen, Lage und Haltung stehen jetzt wortgleich in jedem Clip (änderbar auf Seite 2 unter „Feste Gegenstände“).")
    dinge = steckbrief.gegenstaende(projekt)
    plan = steckbrief.ortsplan(projekt)   # v1.30.0: fester Ortsplan
    ortsbild = next((str(b.get("pfad")) for b in projekt.get("bilder") or [] if b.get("rolle") == "scene"), "")
    if plan:
        geaendert = [i + 1 for i, p in enumerate(prompts) if steckbrief.seiten_konflikte(p.get("video_prompt", ""), plan)]
        if geaendert:
            melden("Ortsplan: Seitenangaben angeglichen in Clip " + ", ".join(map(str, geaendert))
                   + " (z. B. " + "; ".join(f"{d} → {'links' if s == 'left' else 'rechts'}" for _, d, s in
                                           steckbrief.seiten_konflikte(prompts[geaendert[0] - 1].get("video_prompt", ""), plan)[:2]) + ").")
        if projekt.get("ortsplan_bild") and ortsbild and projekt["ortsplan_bild"] != ortsbild:
            melden("⚠ Das Ortsbild wurde gewechselt, der Ortsplan stammt vom alten Bild – bitte auf Seite 2 prüfen "
                   "(„Ortsplan aus dem Bild vorschlagen“).")
    elif ortsbild:
        schluessel = sorted({steckbrief.plan_schluessel(w) for w in re.findall(
            r"\b(?:carousel|stall|booth|stage|bar counter|fountain|christmas tree|ferris wheel|bandstand|tent)\b",
            " ".join(steckbrief.orte(projekt).values()), re.I)} | {steckbrief.ding_hauptwort(g) for g in dinge} - {""})
        for schl, seiten in steckbrief.seiten_uneinheitlich(prompts, schluessel).items():
            melden(f"⚠ „{schl}“ steht mal links (Clip {', '.join(map(str, seiten.get('left', [])))}), mal rechts "
                   f"(Clip {', '.join(map(str, seiten.get('right', [])))}) – auf Seite 2 einen Ortsplan anlegen.")
    briefe, orte = steckbrief.steckbriefe(projekt), steckbrief.orte(projekt)
    neben = steckbrief.nebenfiguren(projekt)
    neben_auto = steckbrief.nebenfiguren(projekt)   # v1.35.0: sichere Korrekturen gleich beim Pruefen (ohne KI)
    geaendert_auto = []
    for i, p in enumerate(prompts):
        if p.get("buehne"):
            continue
        vor = prompts[i - 1].get("video_prompt", "") if i else ""
        erg = promptcheck.korrigieren(p.get("video_prompt", ""), ["person", "nebenfigur", "paar", "saetze"], None,
                                      planer.namen(projekt), nebenfiguren=neben_auto, vorher=vor, dauer=999)
        if erg["aenderungen"] and erg["prompt"] != p.get("video_prompt", ""):
            p["video_prompt"] = erg["prompt"]
            geaendert_auto.append(f"{i + 1} ({len(erg['aenderungen'])})")
    if geaendert_auto:
        melden("Automatisch korrigiert (Personen ohne Namen, doppelte Sätze): Clip " + ", ".join(geaendert_auto) + ".")
    import haende   # v2.4.0: spielen und zugleich ein Glas halten braucht drei Hände
    geaendert_hand = []
    for i, p in enumerate(prompts):
        p["video_prompt"], aen = haende.reparieren(p.get("video_prompt", ""), planer.namen(projekt))
        if aen:
            geaendert_hand.append(str(i + 1))
    if geaendert_hand:
        melden("Hände geprüft: widersprüchliche Angaben (z. B. Geige spielen und zugleich ein Glas halten) korrigiert in Clip "
               + ", ".join(geaendert_hand) + ". Bitte im Prompt ansehen.")
    import licht
    if nicht := licht.verboten(projekt):   # Test V: Show-Lichter, die weder Ort noch Briefing nennen
        ohne_licht = []
        for i, p in enumerate(prompts):
            alt = p.get("video_prompt", "")
            p["video_prompt"], weg = licht.streichen(alt, planer.namen(projekt), nicht, projekt.get("licht_behalten") or [])
            if weg:
                ohne_licht.append(str(i + 1))
                p["licht_weg"] = licht.merken(alt, weg, p.get("licht_weg"))
        if ohne_licht:
            melden("Disco- und Neonlichter entfernt in Clip " + ", ".join(ohne_licht) + ". Was fehlt, steht unter dem Prompt und lässt sich zurückholen.")
    if stil.look(projekt):   # v1.33.0: Look-Woerter, die dem gewaehlten Bild-Look widersprechen, raus
        bereinigt = []
        for i, p in enumerate(prompts):
            p["video_prompt"], funde = stil.bereinigen(p.get("video_prompt", ""), stil.look(projekt))
            if funde:
                bereinigt.append(f"{i + 1} ({', '.join(dict.fromkeys(funde))})")
        if bereinigt:
            melden("Stil: widersprechende Look-Angaben entfernt in Clip " + "; ".join(bereinigt) + ".")
    if plan or projekt.get("kulisse_fest") or briefe or orte or neben or dinge or steckbrief.ohne_mikro(projekt) or stil.aktiv(projekt):
        for p in prompts:   # Aussehen, Ort, Stil und Mikro-Regel wortgleich in jeden Clip
            p["video_prompt"] = steckbrief.alles_einfuegen(p.get("video_prompt", ""), projekt)
        teile = (["Figuren: " + ", ".join(briefe)] if briefe else []) + (["Ort: " + ", ".join(orte)] if orte else []) \
            + (["Nebenfiguren: " + ", ".join(neben)] if neben else []) \
            + (["Gegenstände: " + ", ".join(g["name"] for g in dinge)] if dinge else []) \
            + (["kein Mikro"] if steckbrief.ohne_mikro(projekt) else []) \
            + (["Stil: " + stil.namen(projekt, sprache.englisch())] if stil.aktiv(projekt) else [])
        melden("Steckbriefe eingefügt – " + "; ".join(teile))
    n = steckbrief.uebergaben_alle(prompts, projekt)   # v1.23.0: Haltung des vorigen Clips am Anfang
    import aussen
    if orte and any(not aussen.im_prompt(p.get("video_prompt")) and (steckbrief.MARKE_ORT not in p.get("video_prompt", "") or not any(
            f"{n} = " in p.get("video_prompt", "") for n in orte)) for p in prompts):   # v1.27.6
        ohne = [str(i + 1) for i, p in enumerate(prompts) if not aussen.im_prompt(p.get("video_prompt")) and not any(f"{n} = " in p.get("video_prompt", "") for n in orte)]
        melden(f"⚠ Ortsbeschreibung fehlt in Clip {', '.join(ohne)} – bitte Ort-Steckbrief bzw. Ortsnamen prüfen.")
    gesang = steckbrief.gesang_alle(prompts, fenster, projekt)   # v1.27.3: Lippensync, wo gesungen wird
    if gesang:
        melden(f"Lippensync: Clips {', '.join(map(str, gesang))} lassen den Sänger jetzt ausdrücklich singen.")
    import bausteine
    bausteine.anwenden(prompts, fenster, projekt)   # 2.4.1 Test M: Schluss-Satz passend zum Ensemble
    if steckbrief.moebel_alle(prompts, projekt):   # v1.26.3: Bank/Stuehle in jedem Clip mit dem Tisch
        melden("Feste Möbel: Sitzbank/Stühle am Tisch stehen jetzt in jedem Clip mit diesem Tisch.")
    if n:
        melden(f"Haltungs-Übergabe: {n} Clips beginnen mit dem Endzustand des vorigen Clips (gleicher Ort).")
    doppelt = 0
    for p in prompts:  # verdoppelte Namensteile aus fruehen Korrekturen aufraeumen (Fehler bis v1.16.2)
        p["video_prompt"], k = promptcheck.namen_entdoppeln(p.get("video_prompt", ""), planer.namen(projekt))
        doppelt += k
    if doppelt:
        melden(f"Verdoppelte Figurennamen in den Prompts zusammengefasst ({doppelt} Stellen).")
        protokoll.eintragen(projekt, "info", f"Verdoppelte Figurennamen zusammengefasst ({doppelt} Stellen)")
    for p in prompts:  # fremde Zeitangaben entfernen, sonst bricht Maestro den Render ab
        sauber = planer.prompt_zeiten_saeubern(p.get("video_prompt", ""))
        if sauber != p.get("video_prompt"):
            p["video_prompt"] = sauber
            melden(f"Clip {p.get('nr', '?')}: falsche Zeitangabe aus dem Prompt entfernt.")
    _fertig_pruefen(projekt, kontext, fenster, prompts)


def _fertig_pruefen(projekt, kontext, fenster, prompts):
    namen = planer.namen(projekt) + list(steckbrief.nebenfiguren(projekt))
    for i, p in enumerate(prompts, 1):
        melden(f"Sprachprüfung und Übersetzung für Clip {i}/{len(prompts)}")
        prompt_sprache.pruefen(ollama(), p, namen)
        if p.get("prompt_de"):
            p["prompt_de"] = kontinuitaet.anzeige(projekt, p["prompt_de"])
        if not p.get("sprachfehler") and not p.get("prompt_de"):
            melden(prompt_sprache.KEIN_DE)
    clips = _clips_anzeige(fenster, prompts)
    if projekt is not AKTUELL:
        aktualisiere_zustaende(projekt, clips)
    if projekt.get("dynamik") and projekt.get("planer") not in claude_bruecke.ZIELE:
        import dynamik
        dynamik.abgleich(projekt,clips,ollama(),melden)
    konflikt = any(w["stufe"] == "rot" for c in clips for w in c["warnungen"])
    if konflikt or any(p.get("sprachfehler") for p in prompts):
        projekt.update(status="abgelehnt", prepared_id=None, vorbereitet=None, plan=None, tabelle=None,
                       clips_anzeige=clips)
        planer.projekt_speichern(projekt)
        melden("Bitte die roten Hinweise in der Shotliste prüfen." if konflikt else prompt_sprache.FEHLER)
        return
    protokoll.eintragen(projekt, "prompt", f"{len(prompts)} Prompt(s) gehen zur Prüfung an Maestro",
                        prompts=[{"nr": p.get("nr"), "video_prompt": p.get("video_prompt")} for p in prompts])
    plan = planer.plan_bauen(kontext, fenster, prompts)
    karten = titelkarten(projekt)
    if karten:
        plan["title_cards"] = karten
    projekt["clips_anzeige"] = clips
    melden("Maestro prueft den Plan (es wird noch nichts gerendert) ...")
    try:
        vorbereitet = mcp().aufruf("prepare_authored_generation", {
            "context_id": kontext["context_id"], "plan": plan,
            "request_id": planer.neue_request_id("prepare"),
        })
    except MaestroFehler as e:
        projekt.update(plan=plan, prepared_id=None, status="abgelehnt")
        planer.projekt_speichern(projekt)
        raise MaestroFehler("Maestro hat den Plan abgelehnt:\n" + planer.entwurfsfehler(mcp(), str(e)))
    tabelle = [z for z in planer.einstellungen_tabelle(vorbereitet) if z[0] != "seed"] + [
        ["Self Refiner", f"an ({zeiten.refiner_text()})" if projekt.get("self_refiner") else "aus"],
        ["seed", planer.director_seed(vorbereitet)]]
    if ueber := projekt.get("clip_ueber_grenze"):
        tabelle.append(["⚠ Clip-Länge", f"{ueber['clip']:.1f} s, Maestro empfiehlt höchstens {ueber['grenze']:.1f} s"])
    neben = steckbrief.nebenfiguren(projekt)
    mit_gruppe = [i + 1 for i, p in enumerate(projekt.get("prompts") or [])
                  if steckbrief.gruppe_im_prompt((p or {}).get("video_prompt", ""), neben)]
    if mit_gruppe and not projekt.get("self_refiner"):   # v1.17.1: kleine Gesichter profitieren am meisten vom Refiner
        tabelle.append(["⚠ Hinweis", f"Menschengruppen in {len(mit_gruppe)} Clips – Self Refiner empfohlen "
                                     f"(Gesichter deutlich besser, {zeiten.refiner_text()})"])
    for k in karten:
        tabelle.append([{"opening": "Vorspann (Titelkarte)", "end": "Abspann (Titelkarte)"}[k["role"]],
                        f"„{k['text']}“" + (f" / {k['subtitle']}" if k.get("subtitle") else "") + f" · {k['duration_seconds']:.1f} s · {k['style']}"])
    einstellungen = dict(tabelle)
    aufl = (einstellungen.get("resolution") or projekt.get("aufloesung")
            or (kontext.get("params") or {}).get("resolution") or "")
    modell = einstellungen.get("model_type") or kontext.get("model_type") or ""
    if aufl and "resolution" not in einstellungen:
        tabelle.append(["resolution", aufl])
    farbe, text = aufloesung.ampel(aufl, modell, float(CONFIG["vram_gb"]), float(CONFIG["ram_gb"]))
    projekt.pop("_wortgetreu", None)
    projekt.update(
        plan=plan, vorbereitet=vorbereitet, prepared_id=vorbereitet.get("prepared_id"),
        tabelle=tabelle, einstellungen=einstellungen, ampel=[farbe, text],
        renderzeit=planer.renderzeit_schaetzen(fenster, zeiten.refiner_faktor()[0] if projekt.get("self_refiner") else 1.0,
                                                einstellungen.get("resolution") or projekt.get("aufloesung") or "", projekt.get("modell") or ""), status="wartet_auf_ok",
        frames=sum(int(f.get("native_duration_frames") or f.get("duration_frames") or 0) for f in fenster),
    )
    projekt["zeitprognose"] = lernzeit.prognose(lernzeit.projektzeit(projekt))
    if projekt["zeitprognose"]["n"]:
        import deutsch
        projekt["renderzeit"] = "≈ " + deutsch.dauer(projekt["zeitprognose"]["sek"])
    if not projekt["prepared_id"]:
        raise MaestroFehler("Maestro hat keine prepared_id geliefert: " + json.dumps(vorbereitet)[:500])
    planer.projekt_speichern(projekt)
    melden("Fertig. Bitte Tabelle pruefen und freigeben.")


def ausrichten(projekt: dict) -> None:
    zeilen = (projekt.get("suno") or {}).get("zeilen") or []
    if not zeilen:
        return
    if not CONFIG.get("whisper_aktiv", True):
        melden("Liedtext-Timing ist in den Einstellungen ausgeschaltet.")
        return
    if not whisper_vorhanden():
        melden("Hinweis: faster-whisper ist nicht installiert (Whisper-installieren.bat). "
               "Die Textstellen werden nur geschaetzt.")
        return
    bereiche = projekt.get("bereiche")
    if bereiche:  # Whisper auf dem ganzen Song (bessere Erkennung, Cache wiederverwendbar), danach umrechnen
        audio = Path(projekt.get("gesang_original") or projekt.get("song_original") or projekt["song"])
    else:
        audio = Path(projekt.get("gesang") or projekt["song"])
    text = "\n".join(z["text"] for z in zeilen)
    schluessel = hashlib.sha256(audio.read_bytes() + text.encode("utf-8")
                                + CONFIG["whisper_modell"].encode()).hexdigest()[:32]
    cache = DATEN / "daten" / "ausrichtung" / f"{schluessel}.json"
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp_text = cache.with_suffix(".txt")
        tmp_text.write_text(text, encoding="utf-8")
        melden("Gebe Grafikspeicher fuer Whisper frei ...")
        ollama().entladen()
        melden(f"Whisper hoert den Gesang ab ({audio.name}) ...")
        flags = 0x08000000 if os.name == "nt" else 0
        proc = subprocess.Popen(
            [whisper_python(), str(BASIS / "whisper_ausrichten.py"), str(audio), str(tmp_text), str(cache),
             CONFIG["whisper_modell"], CONFIG["whisper_geraet"], CONFIG["whisper_sprache"],
             CONFIG["maestro_app_ordner"]],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=flags, cwd=str(BASIS))
        letzter, fehler = -10, ""
        for roh in iter(proc.stdout.readline, b""):
            try:
                d = json.loads(roh.decode("utf-8", "replace"))
            except json.JSONDecodeError:
                continue
            if "info" in d:
                melden(d["info"])
            elif "fortschritt" in d and d["fortschritt"] >= letzter + 10:
                letzter = d["fortschritt"]
                melden(f"Whisper: {letzter} %")
            elif "fehler" in d:
                fehler = d["fehler"]
        proc.wait()
        tmp_text.unlink(missing_ok=True)
        if proc.returncode != 0 or not cache.exists():
            melden(f"Whisper fehlgeschlagen ({fehler[:200]}). Textstellen werden nur geschaetzt.")
            return
    daten = json.loads(cache.read_text(encoding="utf-8"))
    dauer = None if bereiche else (max((float(f.get("end_seconds") or 0) for f in projekt.get("fenster") or []), default=0) or None)
    ergebnis = max((suno.zuordnen(zeilen, w, dauer) for w in [daten["woerter"], *daten.get("alternativen", [])]),
                   key=lambda r: r["gefunden"])
    if bereiche:
        umgerechnet = ausschnitt.zeiten_umrechnen(ergebnis["zeilen"], bereiche)
        ergebnis = {"zeilen": umgerechnet, "gefunden": sum(1 for z in umgerechnet if z.get("sicher")),
                    "geschaetzt": sum(1 for z in umgerechnet if z.get("geschaetzt")), "gesamt": len(umgerechnet)}
        melden(f"Liedtext auf die Auswahl umgerechnet: {len(umgerechnet)} Zeilen liegen in den gewählten Abschnitten.")
    projekt["ausrichtung"] = ergebnis
    gehoert = " ".join(w["wort"] for w in daten["woerter"])[:200]
    if gehoert:
        melden(f"Whisper hat verstanden: \"{gehoert}{' ...' if len(gehoert) >= 200 else ''}\"")
    anteil = ergebnis["gefunden"] / max(1, ergebnis["gesamt"])
    melden(f"Liedtext zugeordnet: {ergebnis['gefunden']} von {ergebnis['gesamt']} Zeilen sicher erkannt, "
           f"{ergebnis.get('geschaetzt', 0)} aus dem Tempo geschaetzt (≈)"
           + (f" (Rechenzeit {daten.get('sekunden')} s auf {str(daten.get('geraet', '')).upper()})" if daten.get("sekunden") else ""))
    if anteil < 0.4:
        melden("Wenige Zeilen erkannt. Haeufigste Gruende: 1) Der Liedtext ist laenger als der Song-Ausschnitt "
               "(dann nur den passenden Teil einfuegen), 2) Effekte/Schreigesang (dann unter 'Gesangsspur' die "
               "Vocals-Datei aus den Suno-Stems waehlen). Nicht erkannte Zeilen werden keinem Shot zugeordnet.")


# ------------------------------------------------------------ Planen
def kopierauftraege(projekt,ziel):
    kontext,fenster=projekt["_kontext"],projekt["fenster"]
    if projekt.get("hybrid"):
        text=dialogplan.auftrag(projekt,regie=True)
        auftraege={z:"Hallo "+info["name"]+"!\n"+text for z,info in claude_bruecke.ZIELE.items()}
        projekt.update(konzept_auftraege=auftraege,claude_auftrag=auftraege[ziel],ki_ziel=ziel)
        return
    standard = claude_bruecke.auftrag_bauen(projekt, kontext, fenster)
    projekt["konzept_auftraege"] = dict(claude=standard,
        chatgpt=standard.replace("Hallo Claude!", "Hallo ChatGPT!", 1),
        gemini=claude_bruecke.auftrag_gemini(projekt, kontext, fenster))
    projekt["claude_auftrag"] = projekt["konzept_auftraege"][ziel]
    projekt["ki_ziel"] = ziel


def plan_erstellen(eingabe: dict) -> None:
    if eingabe.get("name") and eingabe.get("name")==AKTUELL.get("name"):
        eingabe["requisit_namen"]={**(AKTUELL.get("requisit_namen") or {}), **(eingabe.get("requisit_namen") or {})}
    if eingabe.get("art") == "kurzfilm" and (doppelt := steckbrief.doppelte_namen(eingabe)):
        import handlung
        wer = ", ".join(f"{a} = {b}" for a, b in doppelt)
        raise MaestroFehler(handlung.msg(f"Dieselbe Person hat zwei Namen: {wer}. Maestro würde sie doppelt zeigen. Bitte in der Besetzung auf „Namen angleichen“ klicken.",
                                         f"The same person has two names: {wer}. Maestro would show them twice. Please click “Match names” in the cast."))
    AKTUELL.clear()
    AKTUELL.update(eingabe)
    projekt = AKTUELL
    if projekt.get("art") == "kurzfilm":
        import prompt_sprache
        prompt_sprache.projekt_begriffe(projekt)
    projekt["status"] = "neu"
    projekt["suno"] = suno.zerlegen(projekt.get("liedtext", ""), projekt.get("style", ""))
    melden("Prüfe, ob Maestro frei ist ...")
    schutz.maestro_pruefen(mcp(), melden)
    for k in ("song_original", "gesang_original", "bereiche"):
        projekt.pop(k, None)
    if projekt.get("art") != "kurzfilm" and projekt.get("ausschnitt"):
        bereiche = ausschnitt.zusammenfassen(projekt["ausschnitt"])
        projekt["bereiche"] = bereiche
        projekt["song_original"] = projekt["song"]
        melden(f"Schneide {len(bereiche)} Song-Bereich(e) aus ({sum(e - a for a, e in bereiche):.1f} s) ...")
        try:
            projekt["song"] = str(ausschnitt.schneiden(CONFIG, Path(projekt["song_original"]), bereiche, DATEN / "daten" / "ausschnitte"))
            if projekt.get("gesang"):
                projekt["gesang_original"] = projekt["gesang"]
                projekt["gesang"] = str(ausschnitt.schneiden(CONFIG, Path(projekt["gesang_original"]), bereiche,
                                                             DATEN / "daten" / "ausschnitte"))
        except RuntimeError as e:
            raise MaestroFehler(str(e)) from e
        melden("Maestro bekommt nur die gewählten Abschnitte als Song.")
    for k in ("max_shot_frames", "clip_ueber_grenze", "szenen_plan"):
        projekt.pop(k, None)
    kontext = kontext_holen(projekt)
    fenster = planer.fenster_aus_kontext(kontext)
    if projekt.get("art") == "kurzfilm":
        import cliplaenge
        if projekt.get("beats"):
            import handlung
            handlung.pruefen(projekt)
        aufbau = drehbuch.zerlegen(projekt.get("szenen", ""), planer.namen(projekt))
        if cliplaenge.anpassen(projekt, kontext, fenster, aufbau,
                               float(CONFIG.get("vram_gb") or 8), float(CONFIG.get("ram_gb") or 32), melden):
            kontext = kontext_holen(projekt)
            fenster = planer.fenster_aus_kontext(kontext)
            cliplaenge.nachpruefen(projekt, aufbau, fenster, melden)
    projekt.update(context_id=kontext["context_id"], fenster=fenster, modell=kontext.get("model_type", projekt.get("modell")),
                   _kontext=kontext)
    melden(f"Maestro schlaegt {len(fenster)} Shots vor. Modell: {kontext.get('model_type')}")
    if projekt.get("art") != "kurzfilm":
        ausrichten(projekt)
    import requisiten
    if projekt.get("art") == "kurzfilm" or requisiten.kompakt(projekt):
        projekt["einblendungen"] = drehbuch.texte(projekt.get("szenen", ""))
        struktur = drehbuch.zerlegen(projekt.get("szenen", ""), planer.namen(projekt))
        if projekt.get("beats"):
            import handlung
            handlung.pruefen(projekt)
            verteilung, warnungen = handlung.verteilen(projekt,struktur,fenster), []
        else:
            verteilung, warnungen = drehbuch.verteilen(struktur, fenster)
            projekt["szenen_plan"] = {str(k): v for k, v in drehbuch.zuordnen(struktur, fenster)[1].items()}
        projekt["dialog_plan"] = {str(k): v for k, v in verteilung.items()}
        anzahl = sum(len(v) for v in verteilung.values())
        if anzahl:
            melden(f"Drehbuch: {len(struktur)} Szenen, {anzahl} Dialogzeilen auf die Clips verteilt.")
        for w in warnungen:
            melden("Achtung: " + w)
    projekt.pop("dynamik",None)
    import handlung
    projekt["hybrid"]=dialogplan.aktiv(projekt) or bool(projekt.get("beats"))
    if projekt.get("beats"):
        handlung.pruefen(projekt)
        handlung.budget(projekt)
        for w in projekt["zeitbudget"]:
            melden(w["text"])
    projekt["shot_infos"] = konzept.shot_infos(projekt, fenster)
    import buehne
    import singen
    rollen = singen.rollen(projekt)
    if rollen:   # Test I: Lippen zu, wo niemand singt. Dafür zählt die Stimme im Song, nicht nur der Liedtext.
        import gesang
        gesang.messen(projekt, melden)
        namen = {"haupt": "Hauptstimme", "refrain": "singt im Refrain mit", "instrument": "spielt Instrument", "nein": "singt nicht"}
        melden("Wer singt: " + ", ".join(f"{n} ({namen[r]})" for n, r in rollen.items()))
    if buehne.aktiv(projekt):
        import gesang
        gesang.messen(projekt, melden)
        for h in buehne.einrichten(projekt):
            melden(h)
        buehne.details_englisch(ollama(), projekt)
    if projekt.get("planer") in claude_bruecke.ZIELE:
        ziel = projekt["planer"]
        kopierauftraege(projekt,ziel)
        projekt["status"] = "claude_wartet"
        planer.projekt_speichern(projekt)
        name = claude_bruecke.ZIELE[ziel]["name"]
        melden(f"Auftrag für {name} ist fertig: kopieren, bei {name} einfügen und die Antwort hier wieder einfügen.")
        return
    konzept_entwerfen(projekt)
    if not projekt["hybrid"] and not CONFIG.get("konzept_pruefen", True):
        prompts_schreiben(None)


def konzept_entwerfen(projekt: dict) -> None:
    if projekt.get("hybrid"):
        if not ollama().erreichbar():
            raise OllamaFehler("Ollama laeuft nicht. Bitte Ollama starten und erneut versuchen.")
        schutz.ollama_pruefen(ollama(), melden)
        text=dialogplan.auftrag(projekt)
        antwort=dialogplan.entwurf_fragen(ollama(),projekt,text,melden)
        dialogplan.entwurf(projekt,antwort)
        import dynamik, sprache, eingaben_en
        try:
            projekt["konzept"]["motive"]=eingaben_en.motive(ollama(),projekt["konzept"]["motive"])
            projekt["requisit_namen"]={de:en for de,_,en in (z.partition(" = a single ") for z in projekt["konzept"]["motive"]) if en.strip()}
        except (ValueError, OllamaFehler):
            pass   # die Prüfung nennt den fehlenden Namen
        eingaben_en.deutsche_namen(ollama(),projekt)
        if projekt.get("beats"):
            import kurzregie
            try:
                kurzregie.kulissen_uebersetzen(projekt,ollama())
            except (ValueError, OllamaFehler):
                pass   # ohne Übersetzung bleibt der Hintergrundsatz weg
        if projekt.get("beats") and all(a.get("quelle") for a in projekt["beats"]):
            # Automatische Liste: Bewegungen stehen fest. Kamera kommt aus dem Szenenbaukasten.
            projekt["dynamik"]={}
            planer.projekt_speichern(projekt)
            return
        try:
            projekt["dynamik"]=dynamik.planen(projekt,ollama(),CONFIG,melden)
        except (ValueError, KeyError, OllamaFehler) as e:
            melden(("Check actions manually: " if sprache.englisch() else "Handlungen manuell prüfen: ")+str(e))
            projekt["dynamik"]=dynamik.lesen(projekt,{})
        dialogplan.anhaftend(projekt)
        planer.projekt_speichern(projekt)
        return
    import buehne
    if buehne.aktiv(projekt):   # v2.4.0: fester Ablauf nach Songabschnitt, ohne KI
        projekt["konzept"] = buehne.konzept(projekt, projekt["fenster"])
        projekt["status"] = "konzept_wartet"
        planer.projekt_speichern(projekt)
        melden("Bühnenauftritt geplant. Bitte Konzept prüfen, bei Bedarf einzelne Ideen ändern und übernehmen.")
        return
    if not ollama().erreichbar():
        raise OllamaFehler("Ollama laeuft nicht. Bitte Ollama starten und erneut versuchen.")
    schutz.ollama_pruefen(ollama(), melden)
    melden("Entwickle das Regie-Konzept (Idee, Look, Orte, Motive, Idee je Shot) ...")
    with schutz.Lebenszeichen(melden, "Regie-Konzept"):
        projekt["konzept"] = konzept.erstellen(ollama(), projekt, projekt["shot_infos"])
        maengel = konzept.schwaechen(projekt["konzept"], projekt)
        if maengel:
            melden(f"Das Konzept ist noch schwach, ich versuche es einmal neu: {' '.join(maengel)}")
            try:
                zweites = konzept.erstellen(ollama(), projekt, projekt["shot_infos"], maengel)
                if len(konzept.schwaechen(zweites, projekt)) < len(maengel):
                    projekt["konzept"] = zweites
            except OllamaFehler as e:
                melden(f"Zweiter Versuch fehlgeschlagen ({e}). Es bleibt beim ersten Konzept.")
        projekt["konzept_schwach"] = konzept.schwaechen(projekt["konzept"], projekt)
        ohne = konzept.ohne_aussehen(projekt["konzept"])
        if ohne:
            melden(f"Ohne genaues Aussehen: {', '.join(ohne)}. Bitte Form und Material bei den Motiven ergänzen.")
    projekt["status"] = "konzept_wartet"
    planer.projekt_speichern(projekt)
    melden("Konzept fertig. Bitte pruefen, anpassen und uebernehmen.")


SONG_ANALYSE: dict = {}


def song_analysieren(song: str, liedtext: str = "", style: str = "", gesang: str = "") -> None:
    pfad = Path(song)
    if not pfad.is_file():
        raise MaestroFehler("Song nicht gefunden.")
    teile = suno.zerlegen(liedtext or "", style or "")
    # Der gelesene Aufbau gehört zum Schlüssel. Liest eine neue Version den Text anders, gilt das alte Ergebnis nicht mehr (Test M, 25.12.2026).
    aufbau = json.dumps([[a["name"], a["tag"], a["zeilen"]] for a in teile["abschnitte"]], ensure_ascii=False)
    schluessel = hashlib.sha256(pfad.read_bytes()[:2_000_000] + str(pfad.stat().st_size).encode() + aufbau.encode("utf-8")
                                + (gesang or "").encode() + str(CONFIG.get("whisper_modell")).encode()
                                + str(CONFIG.get("whisper_aktiv", True)).encode()).hexdigest()[:16]
    cache = DATEN / "daten" / "abschnitte" / f"{schluessel}.json"
    if cache.is_file():
        SONG_ANALYSE[song] = json.loads(cache.read_text(encoding="utf-8"))
        melden(f"Abschnitte aus dem Zwischenspeicher: {len(SONG_ANALYSE[song]['abschnitte'])}.")
        return
    melden(f"Maestro analysiert den Song ({pfad.name}) – Beat und Länge ...")
    kontext = kontext_holen({"art": "musikvideo", "song": song, "briefing": "Song-Abschnitte erkennen", "bilder": [],
                             "format": "16:9", "aufloesung": "", "modell": ""})
    fenster = planer.fenster_aus_kontext(kontext)
    dauer = max((float(f.get("end_seconds") or 0) for f in fenster), default=0.0)
    abschnitte, quelle = [], ""
    if teile["zeilen"]:
        tmp = {"song": song, "gesang": gesang, "suno": teile, "fenster": fenster}
        ausrichten(tmp)
        zeilen = (tmp.get("ausrichtung") or {}).get("zeilen") or []
        if sum(1 for z in zeilen if z.get("sicher")) >= max(2, len(zeilen) // 4):
            abschnitte = ausschnitt.abschnitte_aus_text(teile["abschnitte"], zeilen, dauer)
            quelle = "Liedtext + Whisper"
        else:
            melden("Zu wenige Liedzeilen im Gesang erkannt – nehme Maestros Clips als Abschnitte.")
    if not abschnitte:
        abschnitte = ausschnitt.einzelclips(fenster)
        quelle = "Maestro-Clips"
    ergebnis = {"abschnitte": abschnitte, "quelle": quelle, "dauer": dauer}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(ergebnis, ensure_ascii=False), encoding="utf-8")
    SONG_ANALYSE[song] = ergebnis
    melden(f"{len(abschnitte)} Abschnitte erkannt ({quelle}).")


def claude_uebernehmen(text: str, ziel=None) -> None:
    projekt = AKTUELL
    if ziel in claude_bruecke.ZIELE and ziel in projekt.get("konzept_auftraege", {}):
        projekt.update(ki_ziel=ziel, planer=ziel, claude_auftrag=projekt["konzept_auftraege"][ziel])
    if projekt.get("hybrid"):
        dialogplan.entwurf(projekt,claude_bruecke.json_lesen(text))
        import eingaben_en
        eingaben_en.deutsche_namen(ollama(),projekt)
        planer.projekt_speichern(projekt)
        return
    daten = claude_bruecke.antwort_lesen(text)
    prompts, hinweise = claude_bruecke.uebernehmen(projekt, projekt["fenster"], daten)
    for h in hinweise:
        melden("Achtung: " + h)
    melden(f"Antwort von {claude_bruecke.ZIELE.get(projekt.get('ki_ziel'), {}).get('name', 'der KI')} übernommen: {len(prompts)} Clips. Maestro prüft jetzt den Plan ...")
    projekt["prompts"] = prompts
    _vorbereiten_sicher(projekt, prompts)


def konzept_neu() -> None:
    konzept_entwerfen(AKTUELL)


def prompts_schreiben(konzept_neu_daten) -> None:
    projekt = AKTUELL
    fenster = projekt["fenster"]
    if not projekt.get("_kontext"):
        kontext = kontext_holen(projekt)
        neu = planer.fenster_aus_kontext(kontext)
        if len(neu) != len(fenster):
            raise MaestroFehler("Maestro liefert jetzt eine andere Shot-Anzahl. Bitte Plan neu erstellen.")
        fenster = neu
        projekt.update(_kontext=kontext, fenster=fenster, context_id=kontext["context_id"])
    if projekt.get("hybrid"):
        import handlung
        handlung.pruefen(projekt)
        if projekt.get("beats"):
            handlung.budget(projekt)
            for w in projekt["zeitbudget"]:
                if w.get("hart",w["rot"]):
                    raise ValueError(w["text"])
        projekt.update(dialogplan.pruefen(projekt,konzept_neu_daten or {}))
        prompts=[planer.kurzfilm_nachbearbeiten({},projekt,f) for f in fenster]
        for f,clip in zip(fenster,prompts):
            clip["label"]="#"+str(f["index"])
            if planer.bild_noetig(projekt["_kontext"]):
                position=projekt["standorte"][str(f["index"])]["1"]
                position,barrieren=dialogplan.verankern(projekt,position)
                clip["image_prompt"]=". ".join([n+" "+pos for n,pos in position.items()]+barrieren)
        projekt["prompts"]=prompts
        _vorbereiten_sicher(projekt,prompts)
        return
    if konzept_neu_daten:
        projekt["konzept"] = konzept.requisiten(konzept.bereinigen(konzept_neu_daten, len(fenster)), projekt)
    projekt["_shot_infos"] = {i["nr"]: i for i in projekt.get("shot_infos") or []}
    import buehne
    if buehne.aktiv(projekt):
        def ki(f, vorher, regeln):
            melden(f"Clip {f['index']}: Idee geändert, die KI schreibt ihn neu ...")
            if not ollama().erreichbar():
                raise OllamaFehler("Ollama laeuft nicht. Bitte Ollama starten und erneut versuchen.")
            with schutz.Lebenszeichen(melden, f"Prompt {f['index']}/{len(fenster)}"):
                return planer.prompt_schreiben(ollama(), projekt.get("_kontext") or {}, dict(projekt, _buehne_regeln=regeln), f, vorher, len(fenster))
        projekt["prompts"] = buehne.clip_prompts(projekt, fenster, ki)
        _vorbereiten_sicher(projekt, projekt["prompts"])
        return
    if not ollama().erreichbar():
        raise OllamaFehler("Ollama laeuft nicht. Bitte Ollama starten und erneut versuchen.")
    schutz.ollama_pruefen(ollama(), melden)
    prompts, vorher = [], None
    for f in fenster:
        melden(f"Schreibe Prompt {f['index']}/{len(fenster)} ...")
        kontext = projekt.get("_kontext") or {}
        with schutz.Lebenszeichen(melden, f"Prompt {f['index']}/{len(fenster)}"):
            p = planer.prompt_schreiben(ollama(), kontext, projekt, f, vorher, len(fenster))
        prompts.append(p)
        vorher = p["video_prompt"]
    projekt["prompts"] = prompts
    _vorbereiten_sicher(projekt, prompts)


def _vorbereiten_sicher(projekt: dict, prompts: list) -> None:
    """Plan pruefen lassen; ist der Kontext abgelaufen (30 Min), wird er neu geholt."""
    kontext = projekt.get("_kontext")
    try:
        if not kontext or "context_id" not in kontext:
            raise MaestroFehler("context fehlt (Projekt wurde geladen)")
        vorbereiten(projekt, kontext, projekt["fenster"], prompts)
    except MaestroFehler as e:
        if "context" not in str(e).lower():
            raise
        melden("Kontext abgelaufen, hole ihn neu ...")
        kontext = kontext_holen(projekt)
        fenster = planer.fenster_aus_kontext(kontext)
        if len(fenster) != len(prompts):
            raise MaestroFehler("Maestro liefert jetzt eine andere Shot-Anzahl. Bitte Plan neu erstellen.")
        projekt.update(_kontext=kontext, fenster=fenster, context_id=kontext["context_id"])
        vorbereiten(projekt, kontext, fenster, prompts)


def umbenennen(projekt, wahl):
    """Erst eine vollständige Kopie prüfen, dann den bisherigen Plan entwerten."""
    import requisiten
    import render
    de,alt,neu = (str(wahl.get(k,"")).strip() for k in ("de","alt","neu"))
    neu = re.sub(r"^(?:(?:the|a) single|a|an|the|one|single) +","",neu,flags=re.I)
    objekte = requisiten.promptnamen(projekt)
    if (wahl.get("projekt")!=projekt.get("name") or objekte.get(de)!=alt or not alt
            or not re.fullmatch(r"[a-zA-Z0-9-]+(?: [a-zA-Z0-9-]+){0,10}",neu) or len(neu)>100
            or (projekt.get("hybrid") and not dialogplan.englisch(neu))
            or neu.casefold() in {v.casefold() for v in objekte.values()}):
        raise ValueError("Bitte einen neuen, eindeutigen englischen Requisitennamen eingeben.")
    rx = re.compile(r"(?<![\w-])"+re.escape(alt)+r"(?![\w-])",re.I)
    funde = 0
    for clip in projekt["prompts"]:
        for feld in ("video_prompt","image_prompt"):
            if not clip.get(feld):
                continue
            teile = re.split(r"(<d\b[^>]*>.*?(?:</d>|\Z)|(?:Fixed look|Scene|Style) \(identical in every clip\):[^.]*\.)",
                             clip[feld],flags=re.I|re.S)
            for i in range(0,len(teile),2):
                teile[i],n = rx.subn(neu,teile[i])
                funde += n
            clip[feld] = "".join(teile)
    if not funde:
        raise ValueError("Requisitenname nicht im Prompt gefunden.")
    for a in projekt.get("beats",[]):
        for feld in ("en","ziel","blick","ende"):
            if a.get(feld):
                a[feld]=rx.sub(neu,a[feld])
    for row in (projekt.get("dynamik") or {}).get("regie",[]):
        for feld in ("vor","nach"):
            row[feld]=rx.sub(neu,row[feld])
    projekt["requisit_namen"] = {**(projekt.get("requisit_namen") or {}),de:neu}
    k = dict(projekt.get("konzept") or {})
    zeilen = []
    for zeile in k.get("motive",[]):
        links,sep,pfad = zeile.partition(":")
        if links.partition("=")[0].strip().casefold()==de.casefold() or rx.search(links):
            links=de+" = a single "+neu
        zeilen.append(links+sep+pfad)
    if not any(z.partition("=")[0].strip()==de for z in zeilen):
        zeilen.append(de+" = a single "+neu)
    k["motive"]=zeilen
    projekt.update(konzept=k,_wortgetreu=True,status="ungeprueft",prepared_id=None,vorbereitet=None,plan=None)
    render.TEST.clear()


def erneut_pruefen(geaendert: list, umbenennung=None) -> None:
    projekt = AKTUELL
    if umbenennung:
        if not isinstance(umbenennung,dict):
            raise ValueError("Requisitenname nicht im Prompt gefunden.")
        from copy import deepcopy
        projekt = dict(AKTUELL,prompts=deepcopy(AKTUELL["prompts"]))
    prompts = projekt["prompts"]
    for neu in geaendert:
        i = int(neu["nr"]) - 1
        for k in ("video_prompt", "image_prompt", "label", "prompt_de"):
            if k in neu:
                prompts[i][k] = str(neu[k]) if umbenennung else planer.eine_zeile(neu[k])
    if umbenennung:
        umbenennen(projekt,umbenennung)
        AKTUELL.update(projekt)
        projekt=AKTUELL
    _vorbereiten_sicher(projekt, prompts)


# Felder, die es in Plänen vor 2.4.0 noch nicht gab, mit dem damaligen Verhalten (wie NEUE_FELDER in index.html)
NEUE_FELDER = dict(licht="an", cliplaenge="maestro", videoart="geschichte", besetzungsart="", buehne_instrument="", buehne_gaeste="unscharf", buehne_details="")


def variante(body, kopie):
    """Eigenständiger Entwurf ohne übertragbare Renderfreigabe."""
    from copy import deepcopy
    import shutil
    import stil
    daten = dict(body["daten"])
    basis = body.get("basis")
    if not kopie and not (basis and AKTUELL.get("prompts")):
        raise ValueError("Keine Prompts vorhanden.")
    if basis:
        alt = {**NEUE_FELDER, **json.loads(basis)}
        if not set(NEUE_FELDER) & set(daten):   # Aufruf ohne die neuen Felder
            alt = json.loads(basis)
        if (AKTUELL.get("formularstand") and basis != AKTUELL["formularstand"]) or (
                alt.get("name") and alt["name"] != AKTUELL.get("name")):
            raise ValueError("Projekt geändert. Bitte erneut öffnen.")
        if not kopie and stil.auswahl(alt)[0] == stil.auswahl(daten)[0]:
            alt["stil"] = daten.get("stil")
        if alt != daten:
            raise ValueError("Bitte zuerst die geänderten Eingaben neu planen.")
    name = str((body.get("name") or "") if kopie else AKTUELL["name"]).strip()
    if not name or (kopie and planer.sicherer_name(name).lower() == planer.sicherer_name(daten.get("name","")).lower()):
        raise ValueError("Bitte einen neuen Projektnamen wählen.")
    ziel = planer.PROJEKTE / planer.sicherer_name(name)
    daten["name"] = name
    p = deepcopy(AKTUELL) if basis else {}
    for key in list(p):
        if key.startswith(("job_", "nachdreh", "render_", "polish_")) or key in (
                "prepared_id","vorbereitet","tabelle","einstellungen","ampel","renderzeit","zeitprognose","_kontext",
                "context_id","request_id","request_submit","verwaist","pid","abgebrochen","ergebnis","ausgabe","claude_auftrag","konzept_auftraege",
                "pipeline_id","video","datei","fehler","review","budget_id","projekt_id"):
            p.pop(key)
    p.update(name=name, formularstand=json.dumps(daten, ensure_ascii=False, separators=(",",":")))
    if kopie:
        p.pop("testlaeufe", None)
    if isinstance(p.get("plan"), dict):
        p["plan"].pop("context_id", None)
    if body.get("konzept") and p.get("status") == "konzept_wartet":
        p["konzept"] = body["konzept"]
        if p.get("hybrid"):
            for z,wert in zip(p["positionsliste"],p["konzept"].get("positionen",[])):
                z["wert"]=wert
                z.pop("vorschlag",None)
    if p.get("prompts"):
        p.update(status="ungeprueft", _wortgetreu=True)
        for neu in body.get("clips", []):
            i = int(neu["nr"]) - 1
            for k in ("video_prompt", "image_prompt", "label"):
                if k in neu:
                    p["prompts"][i][k] = str(neu[k])
                    p["clips_anzeige"][i][k] = str(neu[k])
                    if i < len((p.get("plan") or {}).get("clips", [])):
                        p["plan"]["clips"][i][k] = str(neu[k])
        if not kopie:
            genres, look = stil.auswahl(daten)
            p["stil"] = dict(genres=genres, look=look)
            for clip in p["prompts"] + p["clips_anzeige"] + (p.get("plan") or {}).get("clips", []):
                for key in ("video_prompt","image_prompt"):
                    if clip.get(key) and (key == "video_prompt" or stil.MARKE_STIL in clip[key]):
                        clip[key] = stil.nur_look(clip[key], p)
                for key in ("prompt_de","image_de","_quelle_video_prompt","_quelle_image_prompt"):
                    clip.pop(key, None)
    else:
        p["status"] = "konzept_wartet" if p.get("konzept") else "neu"
    if kopie:
        try:
            ziel.mkdir(parents=True, exist_ok=False)
        except FileExistsError:
            raise ValueError("Dieser Projektname ist bereits vergeben.")
    try:
        if basis:
            planer.projekt_speichern(p)
        planer.eingaben_speichern(name, daten)
    except Exception:
        if kopie:
            shutil.rmtree(ziel, ignore_errors=True)
        raise
    AKTUELL.clear()
    AKTUELL.update(p)
    import render
    render.TEST.clear()
