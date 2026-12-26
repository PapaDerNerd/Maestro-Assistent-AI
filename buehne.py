"""Videoart „Bühnenauftritt“: Die Figur performt den Song auf der Bühne vor Gästen, ohne Geschichte aus dem Songtext.

Wunsch vom 24.12.2026 nach „Dam Dam Dudi“. Der Ablauf (Bild, Kamera, Licht, Gäste, Instrument) kommt aus festen Bausteinen
nach Songabschnitt, Energie und gesungenen Zeilen. So bleibt klar, was in welcher Hand ist. Ändert der Nutzer die Idee
eines Shots im Konzept, schreibt die KI diesen Clip mit denselben Bühnenregeln."""
from __future__ import annotations

import re

import sprache
from handlung import msg

GAESTE = "Stage Guests"
GAESTE_TEXT = ("a small crowd of adults of mixed ages and genders in casual evening clothes, standing in loose clusters on the floor "
               "in front of the stage, seen from behind, softly out of focus")
# Schlüssel: (deutsch, englisch, beim Singen spielbar, Spielhaltung)
INSTRUMENTE = {
    "geige": ("Geige", "violin", False, "the violin under {pron} chin, the left hand on its neck and the right hand moving the bow"),
    "saxofon": ("Saxofon", "saxophone", False, "the saxophone at {pron} lips, both hands on its keys"),
    "gitarre": ("Akustikgitarre", "acoustic guitar", True, "both hands on the acoustic guitar that hangs from a strap"),
    "egitarre": ("E-Gitarre", "electric guitar", True, "both hands on the electric guitar that hangs from a strap"),
    "banjo": ("Banjo", "banjo", True, "both hands on the banjo that hangs from a strap"),
    "akkordeon": ("Akkordeon", "accordion", True, "both hands on the accordion that hangs from its straps"),
}
SPIELEN_AB, WECHSEL = 5.0, 2.5   # so lange Pausen lohnen das Instrument; so lange dauert ein Handgriff
SINGEN_AB, KURZ = 1.5, 6.0   # Sekunden Gesang für einen Gesangsclip; darunter lohnt sich kein Instrumentenwechsel

# (deutsch, englisch, Gäste sichtbar)
WEIT = [("Totale aus dem Saal", "Wide shot from the middle of the room at eye level, the whole stage in view", True),
        ("Halbtotale von vorn", "Medium wide shot from the front of the room at eye level, {wer} from head to feet on the stage", True)]
WEIT_HOCH = [("Ganzkörper aus dem Saal", "Full-length shot from the front of the room at eye level, {wer} from head to feet on the stage", True),
             ("Ganzkörper von vorn links", "Full-length shot from the front left of the stage, {wer} from head to feet", True)]
MITTE = [("Halbnah von vorn", "Medium shot from the front of the stage at eye level, {wer} from the waist up", False),
         ("Halbnah von vorn rechts", "Medium shot from the front right of the stage, {wer} from the waist up", False),
         ("Halbnah von unten", "Medium low-angle shot from the front edge of the stage, {wer} from the knees up", False),
         ("Halbnah von vorn links", "Medium shot from the front left of the stage, {wer} from the waist up", False)]
NAH = [("Nahaufnahme", "Close-up from the front of the stage, face and shoulders of {eins} fill the frame", False),
       ("Nahaufnahme von der Seite", "Close-up from the front left of the stage, face and shoulders of {eins} in three-quarter view", False)]
SPIEL_NAH = ("Nahaufnahme von der Seite", "Close-up from the front left of the stage, {eins} from the chest up in three-quarter view, the {ding} and both hands in the frame")
BEWEGUNG = {1: ["The camera pushes in very slowly.", "The camera holds still.", "The camera drifts slowly to the right."],
            2: ["The camera pushes in slowly.", "The camera drifts slowly to the left.", "The camera pulls back slowly."],
            3: ["The camera pushes in smoothly.", "The camera moves in a gentle arc around the front of the stage.", "The camera pulls back smoothly."]}
LICHT = {1: "A soft warm spotlight rests on {wer}, the rest of the stage stays dim.",
         2: "Warm stage lights glow behind {wer} and change color slowly.",
         3: "Bright colored stage lights sweep across the stage behind {wer}."}
LICHT_ORT = {1: "The light around {wer} stays soft and dim.",   # Test V: „Disco- und Neonlichter: Nie“
             2: "Warm light falls on {wer} from the side.",
             3: "Warm light flares up behind {wer}."}
MENGE = {1: "{g}, softly out of focus, stand in front of the stage along the bottom of the frame and sway gently.",
         2: "{g}, softly out of focus, stand in front of the stage along the bottom of the frame and move to the beat.",
         3: "{g}, softly out of focus, dance in front of the stage along the bottom of the frame with raised arms."}
SINGT = {1: ["sings calmly with half-closed eyes", "sings softly and looks out over the room", "sings with a quiet smile"],
         2: ["sings with open eyes and an easy smile", "sings and nods to the beat", "sings and leans slightly forward"],
         3: ["sings with full power and a wide smile", "sings with head tilted back and shining eyes", "sings and bounces to the beat"]}
FREI = {1: ["stands calmly and listens to the music", "breathes in and looks out over the room"],
        2: ["moves to the beat and smiles", "sways to the beat and looks out over the room"],
        3: ["dances on the spot with a wide smile", "bounces to the beat and laughs"]}
TEIL_DE = {"Intro": "Intro", "Verse": "Strophe", "Pre-Chorus": "Pre-Chorus", "Chorus": "Refrain", "Bridge": "Bridge",
           "Outro": "Schluss", "Instrumental": "Instrumental"}


def aktiv(projekt: dict) -> bool:
    return projekt.get("art") != "kurzfilm" and projekt.get("videoart") == "buehne"


def instrument(projekt: dict):
    return INSTRUMENTE.get(str(projekt.get("buehne_instrument") or ""))


def _namen(projekt: dict) -> list[str]:
    import planer
    return planer.namen(projekt)


def _saenger(projekt: dict) -> str:
    import steckbrief
    namen = _namen(projekt)
    singt = [n for n in steckbrief.saenger(projekt) if n in namen]
    return (singt or namen or ["The singer"])[0]


def _pron(projekt: dict, name: str) -> str:
    wert = next((b.get("pronomen") for b in projekt.get("bilder") or [] if b.get("label") == name), "")
    return wert if wert in ("his", "her", "their") else "their"


def einrichten(projekt: dict) -> list[str]:
    """Mikrofon und Gäste festlegen. Rückgabe: Hinweise für das Protokoll."""
    hinweise = []
    lead, inst = _saenger(projekt), instrument(projekt)
    for b in projekt.get("bilder") or []:
        if b.get("label") != lead or b.get("rolle", "character") != "character" or b.get("mikro") == "kein":
            continue
        soll = "buehne" if inst else b.get("mikro") or "hand"
        if b.get("mikro") != soll:
            b["mikro"] = soll
            hinweise.append(f"Bühnenauftritt: {lead} singt am Mikrofonständer, damit beide Hände für das Instrument frei sind."
                            if inst else f"Bühnenauftritt: {lead} singt mit eigenem Handmikrofon.")
    auto = {n: t for n, t in (projekt.get("nebenfiguren_auto") or {}).items() if n != GAESTE}
    if projekt.get("buehne_gaeste") != "keine":
        auto[GAESTE] = GAESTE_TEXT
    projekt["nebenfiguren_auto"] = auto
    return hinweise


def details_englisch(ollama, projekt: dict) -> str:
    """„Nebel, roter Vorhang“ einmal übersetzen, damit es in jedem Clip gleich heißt."""
    import planer
    import prompt_sprache
    text = planer.eine_zeile(projekt.get("buehne_details")).rstrip(". ")
    if not text:
        projekt.pop("buehne_details_en", None)
        return ""
    if projekt.get("_buehne_details_von") == text and projekt.get("buehne_details_en"):
        return projekt["buehne_details_en"]
    schema = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}
    neu = ollama.json_chat("You translate short stage descriptions into natural English for a video model. Keep every fact, add nothing. "
                           "Return a noun phrase list without a full stop. English input stays unchanged.", text, schema, temperatur=0.1, max_ausgabe=200)
    en = planer.eine_zeile(neu.get("text")).rstrip(". ")
    if not en or prompt_sprache.deutsch(en, _namen(projekt)):
        raise ValueError("„Besonderes auf der Bühne“ ließ sich nicht übersetzen. Bitte kürzer oder auf Englisch schreiben.")
    projekt["buehne_details_en"], projekt["_buehne_details_von"] = en[:240], text
    return projekt["buehne_details_en"]


def _energie(wert, teil: str) -> int:
    t = str(wert or "").strip().lower()
    try:
        z = float(t)
        z = z / 100 if z > 1 else z
        stufe = 1 if z < .35 else 2 if z < (.4 if teil == "Chorus" else .7) else 3
    except ValueError:
        stufe = (3 if re.search(r"high|hoch|peak|intense|strong|loud", t) else 1 if re.search(r"low|niedrig|quiet|calm|soft|ruhig", t) else 2)
    if teil == "Chorus":
        return max(2, stufe) if t else 3
    return min(2, stufe) if teil in ("Intro", "Outro") else stufe


def _gesungen(projekt: dict, fenster: dict, info: dict):
    """Sekunden Gesang im Clip oder None, wenn keine Zeiten bekannt sind. Hat Whisper dort nichts erkannt (Chor, „Dam Dam dudi“),
    zählen die aus dem Liedtext geschätzten Zeilen. Sehr lange geschätzte Zeilen überspannen eher ein Solo und zählen nicht.
    Im Refrain sind sie länger, weil der Chor sie wiederholt."""
    zeilen = [z for z in ((projekt.get("ausrichtung") or {}).get("zeilen") or []) if z.get("start") is not None]
    if not any(z.get("sicher", True) for z in zeilen):
        return None
    a, e = float(fenster.get("start_seconds") or 0), float(fenster.get("end_seconds") or 0)

    def summe(auswahl):
        return sum(max(0.0, min(e, float(z.get("ende") or z["start"])) - max(a, float(z["start"]))) for z in auswahl)
    sicher = summe(z for z in zeilen if z.get("sicher", True))
    if sicher >= SINGEN_AB:
        return sicher
    return max(sicher, summe(z for z in zeilen if not z.get("sicher", True) and float(z.get("ende") or z["start"]) - float(z["start"]) <= (12 if z.get("typ") == "Chorus" else 6)))


def _teil(info: dict, fenster: dict) -> str:
    import suno
    for text in (info.get("suno_abschnitt"), fenster.get("section_label")):
        if text and (typ := suno.abschnitt_typ(str(text).split(",")[0])) in TEIL_DE:
            return "Instrumental" if "(instrumental)" in str(text) and typ not in ("Intro", "Outro") else typ
    return ""


def _verlauf(projekt: dict, ende: float):
    """Ganzer Song als [(art, von, bis)] nach dem herausgehörten Gesang. art: singt, spielt, frei. None ohne Messung."""
    if projekt.get("stimme_zeiten") is None:
        return None
    inst = instrument(projekt)
    wechsel = bool(inst) and not inst[2]
    mindest = SPIELEN_AB if wechsel else 3.0
    gesang = []
    for a, e in projekt["stimme_zeiten"]:
        a, e = float(a), min(float(e), ende)
        if e <= a:
            continue
        if gesang and a - gesang[-1][1] < mindest:
            gesang[-1][1] = e
        else:
            gesang.append([a, e])
    if gesang and gesang[0][0] < 2:
        gesang[0][0] = 0.0
    pause, aus, t = "spielt" if wechsel else "frei", [], 0.0
    for a, e in gesang:
        if a > t:
            aus.append((pause, t, a))
        aus.append(("singt", a, e))
        t = e
    if ende - t > .01:
        aus.append((pause, t, ende))
    return aus


def _stuecke(verlauf, s: float, e: float) -> list[list]:
    """Verlauf im Clip als [[art, von, bis]] ab Clipbeginn. Stücke unter 2 Sekunden gehen im Nachbarn auf."""
    roh = [[art, max(a, s) - s, min(b, e) - s] for art, a, b in verlauf if min(b, e) - max(a, s) > .01]
    while len(roh) > 1 and min(x[2] - x[1] for x in roh) < 2:
        k = min(range(len(roh)), key=lambda n: roh[n][2] - roh[n][1])
        nachbar = max((n for n in (k - 1, k + 1) if 0 <= n < len(roh)), key=lambda n: roh[n][2] - roh[n][1])
        roh[nachbar][1], roh[nachbar][2] = min(roh[nachbar][1], roh[k][1]), max(roh[nachbar][2], roh[k][2])
        del roh[k]
        for n in range(len(roh) - 1, 0, -1):
            if roh[n][0] == roh[n - 1][0]:
                roh[n - 1][2] = roh[n][2]
                del roh[n]
    return roh


def _szenenfolge(stuecke: list[list], danach: str) -> list[tuple]:
    """Einstellungen [(art, start)] eines Clips mit Instrument auf dem Ständer. Das Spielen beginnt immer mit einem harten Schnitt
    auf den Ton: Bis H3 ein Instrument vom Ständer genommen hat, vergehen 2,5 bis 3,5 s, so lange geigt es ohne Geiger
    (Rückmeldung vom 26.12.2026). Zurückstellen bleibt sichtbar, weil dabei nichts verpasst wird."""
    folge = []
    for k, (art, a, e) in enumerate(stuecke):
        folge.append((art, a))
        naechstes = stuecke[k + 1][0] if k + 1 < len(stuecke) else danach
        if art == "spielt" and naechstes and naechstes != "spielt" and e - a - WECHSEL >= 2:
            folge.append(("stellt", e - WECHSEL))
    return folge


def plan(projekt: dict, fenster: list[dict]) -> list[dict]:
    """Je Clip: Abschnitt, Energie, Einstellungen (singt/spielt/frei mit Startzeit), Kameras und Instrumentenwechsel."""
    infos = {i["nr"]: i for i in projekt.get("shot_infos") or []}
    inst, hoch = instrument(projekt), projekt.get("format") in ("9:16", "3:4", "4:5", "2:3")
    verlauf = _verlauf(projekt, float(fenster[-1].get("end_seconds") or 0)) if fenster else None
    aus = []
    for i, f in enumerate(fenster):
        info = infos.get(f["index"], {})
        teil = _teil(info, f)
        s, e = float(f.get("start_seconds") or 0), float(f.get("end_seconds") or 0)
        dauer = e - s
        if verlauf is not None:
            stuecke = _stuecke(verlauf, s, e) or [["frei", 0.0, dauer]]
            singt = sum(b - a for art, a, b in stuecke if art == "singt") >= dauer / 2
            if not singt and teil not in ("Intro", "Outro"):
                teil = "Instrumental" if info.get("suno_abschnitt") else "Intro" if i < len(fenster) / 2 else "Outro"
            elif singt and teil in ("", "Instrumental"):
                teil = "Verse"
        else:
            sek = _gesungen(projekt, f, info)
            singt = sek >= SINGEN_AB if sek is not None else teil not in ("Intro", "Instrumental")
            if not singt and not info.get("suno_abschnitt") and any(z.get("start") is not None for z in (projekt.get("ausrichtung") or {}).get("zeilen") or []):
                teil = "Intro"   # vor der ersten Zeile; Maestro nennt es oft „verse“
            stuecke = [["singt" if singt else "spielt" if inst and not inst[2] and dauer >= KURZ else "frei", 0.0, dauer]]
        aus.append(dict(nr=f["index"], teil=teil or ("Verse" if singt else "Instrumental"), dauer=dauer, stuecke=stuecke,
                        singt=any(x[0] == "singt" for x in stuecke), spielt=bool(inst) and (inst[2] or any(x[0] == "spielt" for x in stuecke)),
                        energie=_energie(f.get("energy"), teil), erster=i == 0, letzter=i == len(fenster) - 1, hoch=hoch))
    for i, c in enumerate(aus):
        if inst and not inst[2]:   # Geige: Schnitt aufs Spielen, sichtbar zurückstellen
            danach = aus[i + 1]["stuecke"][0][0] if i + 1 < len(aus) else ""
            c["folge"] = _szenenfolge(c["stuecke"], danach)
        else:
            c["folge"] = [(art, a) for art, a, _ in c["stuecke"]]
        c["stellt"] = any(a == "stellt" for a, _ in c["folge"])
    mehrere = len(_namen(projekt)) > 1
    zaehler = {"w": 0, "m": 0, "n": 0}

    def kamera(art):
        liste = {"w": WEIT_HOCH if hoch else WEIT, "m": MITTE, "n": MITTE if mehrere else NAH}[art]
        if mehrere:   # Seitenkamera und Bildseiten der Figuren verträgt H3 nicht zusammen
            liste = [k for k in liste if not re.search(r"\b(?:left|right)\b", k[1])]
        zaehler[art] += 1
        return liste[(zaehler[art] - 1) % len(liste)]
    tausch = {"w": "m", "m": "n", "n": "m"}
    zuletzt = ""
    for i, c in enumerate(aus):
        arten = [a for a, _ in c["folge"]]
        if len(arten) > 1 or arten[0] == "stellt":   # Wechsel im Clip: je Einstellung eine Kamera, Handgriffe immer halbnah
            folge = ""
            for k, a in enumerate(arten):
                letzte = folge[-1:] or zuletzt
                folge += "m" if a == "stellt" else "n" if a == "spielt" and k else (   # Schnitt aufs Spielen: nah, ohne Ständer im Bild
                    "w" if letzte != "w" and c["energie"] >= 2 and not k else "n" if letzte == "m" else "m")
            if (c["erster"] and arten[0] != "stellt"):
                folge = "w" + folge[1:]
        else:
            if c["erster"] or c["letzter"]:
                folge = "w"
            elif c["energie"] == 3:
                folge = "wm" if i % 2 else "mw"
            elif c["energie"] == 2:
                folge = ("mn", "wm", "m")[i % 3]
            else:
                folge = ("n", "m", "w")[i % 3]
            if c["dauer"] < 7:
                folge = folge[:1]
            if folge[0] == zuletzt:   # nicht zweimal hintereinander dieselbe Größe am Schnitt
                folge = folge[::-1] if len(folge) > 1 and folge[1] != zuletzt else tausch[folge[0]] + folge[1:].replace(tausch[folge[0]], "")
            if (c["erster"] or c["letzter"]) and "w" not in folge:
                folge = "w"
            if len(folge) > 1:
                c["folge"] = [(arten[0], round(c["dauer"] * k / len(folge), 1)) for k in range(len(folge))]
        zuletzt = folge[-1]
        c["kameras"] = [kamera(x) for x in folge]
        if inst and not inst[2] and not mehrere:   # nach dem Schnitt aufs Spielen: Hände und Instrument im Bild, Ständer nicht
            for k in range(1, len(folge)):
                if c["folge"][k][0] == "spielt" and c["folge"][k - 1][0] != "spielt":
                    c["kameras"][k] = SPIEL_NAH[:1] + (SPIEL_NAH[1].replace("{ding}", inst[1]), False)
    return aus


def idee(projekt: dict, c: dict, en: bool | None = None) -> str:
    """Satz fürs Konzept in der Sprache der Oberfläche."""
    en = sprache.englisch() if en is None else en
    m = lambda de, engl: engl if en else de
    lead, inst = _saenger(projekt), instrument(projekt)
    ding = inst[1 if en else 0] if inst else ""
    strapp = bool(inst and inst[2])
    tut = {"singt": m(f"{lead} singt und spielt {ding}", f"{lead} sings and plays the {ding}") if strapp else m(f"{lead} singt", f"{lead} sings"),
           "spielt": m(f"{lead} spielt {ding}", f"{lead} plays the {ding}"),
           "frei": m(f"{lead} spielt {ding}", f"{lead} plays the {ding}") if strapp else m(f"{lead} bewegt sich zur Musik", f"{lead} moves to the music")}
    was = m(", dann ", ", then ").join(tut[art] + (m(f" (ab Sekunde {round(a)})", f" (from second {round(a)})") if k else "")
                                      for k, (art, a, _) in enumerate(c["stuecke"]))
    bilder = m(", dann ", ", then ").join(k[1].split(",")[0].split(" at eye")[0] if en else k[0] for k in c["kameras"])
    stimmung = {1: m("ruhig im Spot", "calm in the spotlight"), 2: m("bei warmem Bühnenlicht", "in warm stage light"),
                3: m("mit voller Kraft im bunten Licht", "at full power in colorful light")}[c["energie"]]
    teile = [f"{c['teil'] if en else TEIL_DE.get(c['teil'], c['teil'])}: {bilder}. {was}, {stimmung}."]
    if c.get("stellt"):
        teile.append(m(f"Danach stellt {lead} das Instrument zurück.", f"Then {lead} puts the instrument back."))
    if projekt.get("buehne_gaeste") != "keine" and any(k[2] for k in c["kameras"]):
        teile.append({1: m("Die Gäste hören zu.", "The guests listen."), 2: m("Die Gäste gehen mit.", "The guests move along."),
                      3: m("Die Gäste tanzen.", "The guests dance.")}[c["energie"]])
    if c["erster"]:
        teile.append(m("Das Licht geht an.", "The lights come up."))
    if c["letzter"]:
        teile.append(m("Schlusspose, das Licht wird ruhiger.", "Final pose, the lights settle."))
    return " ".join(teile)


def konzept(projekt: dict, fenster: list[dict]) -> dict:
    lead, inst = _saenger(projekt), instrument(projekt)
    gaeste = projekt.get("buehne_gaeste") != "keine"
    ort = next((b.get("label") for b in projekt.get("bilder") or [] if b.get("rolle") == "scene"), "")
    return {"grundidee": msg(f"{lead} performt den ganzen Song live auf der Bühne{' vor Gästen' if gaeste else ''}. Es gibt keine Geschichte aus dem Songtext.",
                             f"{lead} performs the whole song live on stage{' in front of guests' if gaeste else ''}. There is no story from the lyrics."),
            "story_bogen": msg("Das Licht geht an, die Energie steigt bis zu den Refrains, am Ende steht eine ruhige Schlusspose.",
                               "The lights come up, the energy rises towards the choruses, and a calm final pose ends the video."),
            "look": "", "orte": [ort] if ort else [],
            "figuren": [{"name": n, "beschreibung": msg("Sänger, singt den Song", "singer, sings the song") if n == lead else
                         msg("steht mit auf der Bühne und bewegt sich zur Musik", "stands on stage too and moves to the music")} for n in _namen(projekt)],
            "motive": ([f"{inst[0]} = a single {inst[1]}: " + (msg(f"hängt bei {lead} am Gurt", f"hangs from a strap on {lead}") if inst[2] else
                                                             msg(f"Ständer neben {lead} → {lead} → Ständer", f"stand beside {lead} → {lead} → stand"))] if inst else []),
            "shots": [{"nr": c["nr"], "idee": idee(projekt, c)} for c in plan(projekt, fenster)]}


def _stand(projekt: dict, spielt: bool) -> str:
    """Wo Mikrofon und Instrument sind. Nur hier formuliert, damit es überall gleich heißt."""
    inst, lead = instrument(projekt), _saenger(projekt)
    pron = _pron(projekt, lead)
    mikro = next((b.get("mikro") for b in projekt.get("bilder") or [] if b.get("label") == lead), "")
    if inst:
        haltung = inst[3].format(pron=pron)
        return haltung if spielt else f"the single {inst[1]} rests on its own small stand beside {lead}"
    return f"the single chrome handheld microphone in {pron} right hand" if mikro == "hand" else ""


def _plaetze(projekt: dict) -> str:
    lead = _saenger(projekt)
    rest = [n for n in _namen(projekt) if n != lead]
    if not rest:
        return f"{lead} stands at the center of the stage"
    if len(rest) == 1:
        return f"{lead} stands on the stage on the left side of the frame; {rest[0]} stands on the stage on the right side of the frame"
    orte = ["on the left side of the frame", "on the right side of the frame", "behind them on the stage"]
    return "; ".join([f"{lead} stands at the center of the stage"] + [f"{n} stands {orte[i % 3]}" for i, n in enumerate(rest)])


def clip(projekt: dict, c: dict) -> dict:
    """Fertige Shots im Format der KI-Antwort, danach laufen alle üblichen Schritte."""
    lead, inst = _saenger(projekt), instrument(projekt)
    pron, i = _pron(projekt, lead), c["nr"] - 1
    mit = [n for n in _namen(projekt) if n != lead]
    e, gaeste = c["energie"], projekt.get("buehne_gaeste") != "keine"
    import licht as licht_wahl
    ortslicht = licht_wahl.meiden(projekt)
    lichter = LICHT_ORT if ortslicht else LICHT
    mikro_hand = _stand(projekt, False) if not inst else ""
    haelt = lambda spielt: spielt or bool(mikro_hand)   # Gehaltenes gehört zur Figur, Abgestelltes ist ein eigener Satzteil

    def ende(spielt):
        stand = _stand(projekt, spielt)
        plaetze = _plaetze(projekt)
        if stand and haelt(spielt):
            erster, trenner, rest = plaetze.partition(";")
            return f"Final state: {erster}, {stand}{trenner}{rest}."
        return "Final state: " + "; ".join(x for x in (plaetze, stand) if x) + "."

    def aktion(k, spielt, art):
        if art == "singt":
            text = f"{lead} {SINGT[e][(i + k) % len(SINGT[e])]}{' while playing' if spielt else ''}, every word heard in this part clear on {pron} face"
        elif spielt:
            return f"{lead} plays the {inst[1]} with {'gentle' if e == 1 else 'lively' if e == 2 else 'fast, energetic'} movements, {_stand(projekt, True)}."
        else:
            text = f"{lead} {FREI[e][(i + k) % len(FREI[e])]}"
        if spielt:
            return text + f", {_stand(projekt, True)}."
        if mikro_hand:
            return text + f", {mikro_hand}, {pron} left hand open and moving with the music."
        return text + ", both hands free and moving with the music."

    def szene(kam, k, spielt, art):
        wer = wer_alle   # alle stehen im Bild, sonst widersprächen sich Ausschnitt und Plätze
        teile = [kam[1].format(wer=wer, eins=lead) + ".", _plaetze(projekt) + "." if not k else "", aktion(k, spielt, art)]
        if mit and not k:
            teile.append(f"{' and '.join(mit)} {'moves' if len(mit) == 1 else 'move'} to the beat with closed lips.")
        if gaeste and kam[2]:
            teile.append(MENGE[e].format(g="The " + GAESTE))
        if not k:
            teile.append(f"The stage is dark at first, then {'warm light' if ortslicht else 'a warm spotlight'} comes up on {lead}."
                         if c["erster"] else lichter[e].format(wer=lead))
            teile.append(besonderes.strip())
        fahrt = BEWEGUNG[e][i % 3]
        if kam[2]:   # aus dem Saal nur heranfahren oder stehen: Neben dem Ortsbild erfindet H3 Räume und Leuchtschilder mit Buchstabensalat
            fahrt = "The camera holds still." if i % 3 == 1 else BEWEGUNG[e][0]
        teile.append(fahrt if not k else "The camera holds still.")   # eine Fahrt je Clip reicht
        return " ".join(t for t in teile if t)

    d, kam = c["dauer"], c["kameras"]
    wer_alle = " and ".join([lead, *mit])
    besonderes = f" On the stage: {projekt['buehne_details_en']}." if projekt.get("buehne_details_en") else ""
    shots = []
    # Ohne diesen Satz nahm H3 im zweiten Shot den hellen Hintergrund des Figurenbildes (Clip 17, 26.12.2026)
    hinten = f" The background is the same stage with the same walls and {'light' if ortslicht else 'stage lights'} as in the first shot."
    leer = f" The small stand beside {lead} is empty." if inst and not inst[2] else ""   # sonst stellt H3 eine zweite Geige daneben
    for k, ((art, start), x) in enumerate(zip(c["folge"], kam)):
        bild = x[1].format(wer=wer_alle, eins=lead)
        licht = f" {lichter[e].format(wer=lead)}{besonderes}" if not k else ""
        if art == "stellt":
            text = (f"{bild}. {lead} lowers the {inst[1]} and holds the {inst[1]} until it touches its small stand, then lets go,"
                    f" and turns to the front with empty hands.{licht} The camera holds still.")
        else:
            text = szene(x, k, art == "spielt" or bool(inst and inst[2]), art) + (leer if art == "spielt" and x not in NAH and x[0] != SPIEL_NAH[0] else "")
            if art == "spielt" and k and c["folge"][k - 1][0] != "spielt":
                text = text.replace(f". {lead} plays the {inst[1]}", f". Already playing in the first frame of this shot, {lead} plays the {inst[1]}", 1)
        if k:
            text += hinten
        shots.append((round(start, 1), text, art == "spielt" or bool(inst and inst[2])))
    if c["letzter"]:
        start, text, sp = shots[-1]
        shots[-1] = (start, text + f" At the end {lead} holds a proud final pose and the lights settle into one warm spotlight.", sp)
    return {"label": f"{TEIL_DE.get(c['teil'], c['teil'])} · {kam[0][0]}",
            "shots": [{"start_sek": s, "beschreibung": t + " " + ende(sp)} for s, t, sp in shots], "soundscape": "", "prompt_de": ""}


def anweisung(projekt: dict, c: dict | None = None) -> str:
    """Bühnenregeln für KI-Texte (Ollama bei geänderten Ideen, externe Chats)."""
    lead, inst = _saenger(projekt), instrument(projekt)
    regeln = [f"STAGE PERFORMANCE: {lead} performs the whole song live on the stage. No story, no other location, nobody leaves the stage. "
              "The lyrics set the mood only. Never illustrate them literally."]
    if inst and not inst[2]:
        regeln.append(f"{lead} sings at a fixed microphone stand. The single {inst[1]} rests on its small stand beside {lead} while singing. "
                      f"{lead} plays it only in instrumental parts and then uses both hands.")
    elif inst:
        regeln.append(f"{lead} wears the single {inst[1]} on a strap, plays it with both hands and sings into a fixed microphone stand.")
    regeln.append(f"Guests are always called the {GAESTE}. They stay in front of the stage, seen from behind and out of focus, and appear only in wide framing."
                  if projekt.get("buehne_gaeste") != "keine" else "There is no audience.")
    regeln.append("No drinks or other hand props. Vary framing between neighboring clips.")
    if projekt.get("buehne_details_en"):
        regeln.append("Fixed on the stage: " + projekt["buehne_details_en"] + ".")
    if c:
        regeln.append(f"THIS CLIP: {', then '.join({'singt': 'singing', 'spielt': 'instrumental, plays the ' + (inst[1] if inst else ''), 'frei': 'instrumental, moves to the music'}[a] + (f' from second {round(s)}' if k else '') for k, (a, s, _) in enumerate(c['stuecke']))}, "
                      f"energy {c['energie']} of 3, framing: "
                      + ", then ".join(k[1].format(wer=lead, eins=lead) for k in c["kameras"]) + ".")
    return "\n".join(regeln)


def clip_prompts(projekt: dict, fenster: list[dict], ki) -> list[dict]:
    """Alle Clips. ki(fenster, vorher, regeln) schreibt nur die Clips, deren Idee der Nutzer geändert hat."""
    import planer
    ideen = {s.get("nr"): str(s.get("idee") or "").strip() for s in (projekt.get("konzept") or {}).get("shots") or []}
    aus, vorher = [], None
    for f, c in zip(fenster, plan(projekt, fenster)):
        neu = ideen.get(c["nr"], "")
        if neu and neu not in (idee(projekt, c, False), idee(projekt, c, True)):
            p = ki(f, vorher, anweisung(projekt, c))
        else:
            antwort = clip(projekt, c)
            antwort["_figuren"] = planer.namen(projekt)
            p = planer._antwort_aufbereiten(antwort, f, mit_ton=False, format_=projekt.get("format", ""))
            p["buehne"] = True   # fester Text: planung.vorbereiten kürzt hier nichts und ersetzt keine Personen
        aus.append(p)
        vorher = p["video_prompt"]
    return aus
