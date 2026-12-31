"""Figuren-Steckbrief (seit v1.10.0): festes Aussehen pro Figur, wortgleich in jedem Clip.

Problem vorher: Jede KI (Ollama, Claude, Gemini) beschrieb Kleidung und Haare in jedem Clip etwas anders oder
erfand sie neu – H3 rendert jeden Clip einzeln, also wechselte das Outfit von Clip zu Clip.

Loesung: Pro Figur ein englischer Steckbrief (Haare, Kleidung, Schuhe, Accessoires). Vor dem Pruefen durch Maestro
fuegt der Assistent fuer jede Figur, die im Clip vorkommt, genau diesen Text in Shot 1 ein ("Fixed look: …").
Der Prompt-Check warnt, wenn ein Prompt der Figur zusaetzlich eine andere Kleidung gibt.
"""
from __future__ import annotations

import sprache

import re
from pathlib import Path

import planer
import stil

MARKE = "Fixed look (identical in every clip):"
MAX_LAENGE = 450          # laengere Texte verdraengen sonst die eigentliche Handlung im Prompt
KLEIDUNG = re.compile(r"\b(wear(?:s|ing)?|dressed|outfit|clothes|clothing|jacket|vest|coat|shirt|t-shirt|top|crop top|"
                      r"hoodie|sweater|dress|skirt|jeans|pants|trousers|shorts|sneakers|boots|shoes|hat|cap|"
                      r"hair(?:style)?|ponytail|bob|braid)\b", re.I)


MARKE_ORT = "Scene (identical in every clip):"
MARKE_STIMMEN = "Voices (identical in every clip):"   # Klang je Figur ohne Stimmprobe (B6u)
MARKE_NEBEN = "Other people (identical in every clip):"   # Nebenfiguren/Gruppen ohne Referenzbild (seit v1.17.0)
# Personen-/Gruppenwoerter: stehen sie im Prompt ohne festes Aussehen, uebernimmt H3 gern das Outfit der Hauptfigur
GRUPPE = re.compile(r"\b(guests?|friends|crowd|dancers|partygoers|party-goers|audience|spectators|onlookers|bystanders|"
                    r"neighbou?rs|relatives|family members|fans|people|colleagues|band members|backup singers|extras)\b", re.I)
# Mikrofon pro Figur (seit v1.12.0): "" = KI entscheidet
MIKRO = {
    "kein": "never holds or sings into a microphone",
    "hand": "always holds own chrome handheld microphone in the right hand, never puts it down or passes it on",
    "staender": "sings into a single fixed microphone on a stand directly in front, the stand never moves",
    "buehne": "a single fixed microphone on a stand directly in front, the stand never moves",   # spielt in Instrumentalteilen, singt dort nicht
}
MIKRO_DE = {"": "KI entscheidet", "kein": "kein Mikro", "hand": "eigenes Handmikro", "staender": "Mikroständer", "buehne": "Mikroständer"}
KEIN_MIKRO_SZENE = "no microphones and no microphone stands anywhere"
MIKRO_WORT = re.compile(r"\b(microphones?|mics?|mic stands?)\b", re.I)


def voll(b: dict) -> str:
    """Steckbrief einer Figur inklusive Mikrofon-Regel."""
    teile = [planer.eine_zeile(b.get("steckbrief")).rstrip(". ")]
    teile[0] = re.sub(r"(?i)(?:^|[,;]\s*)(?:both\s+)?(?:empty hands|hands (?:are )?empty|leere Hände)(?=\s*[,;]|$)", "", teile[0]).strip(" ,;")
    if b.get("dabei")=="ja" and b.get("ausruestung"):
        teile.append(planer.eine_zeile(b["ausruestung"]))
    if MIKRO.get(b.get("mikro") or ""):
        teile.append(MIKRO[b["mikro"]])
    return "; ".join(t for t in teile if t)


def figuren(projekt: dict) -> list[dict]:
    return [b for b in projekt.get("bilder") or [] if b.get("rolle", "character") == "character" and b.get("label")]


def steckbriefe(projekt: dict) -> dict[str, str]:
    """{Figurenname: englischer Steckbrief (+ Mikro-Regel)} fuer alle Figuren mit Steckbrief oder Mikro-Wahl."""
    return {b["label"]: voll(b) for b in figuren(projekt) if voll(b)}


# Verdeckt die Theke den Unterkörper, darf der feste Look keine Hose und Schuhe verlangen. Sonst zeigt H3 die Figur
# ganz und stellt sie dafür vor die Theke (Testvideo 22.12.2026, Seed 581385075).
UNTEN = re.compile(r"\b(?:jeans|pants|trousers|shorts|leggings|chinos|skirt|boots?|shoes?|sneakers|sandals|slippers|socks)\b", re.I)
VERDECKT = re.compile(r"hides the lower body of (.+?) inside while")


def sichtbare_kleidung(prompt: str, briefe: dict[str, str]) -> dict[str, str]:
    verdeckt = {n for m in VERDECKT.findall(prompt or "") for n in m.split(" and ")}
    aus = dict(briefe)
    for name in verdeckt & set(briefe):
        teile = re.split(r"([,;]\s*)", briefe[name])
        rest = [(teile[i - 1] if i else "", t) for i, t in enumerate(teile) if i % 2 == 0 and not UNTEN.search(t)]
        if rest:
            aus[name] = "".join(("" if k == 0 else trenner) + t for k, (trenner, t) in enumerate(rest)).strip(" ,;")
    # Beginnt der Clip mit einer Ersatzhand, passen zwei Handschuhe im festen Aussehen nicht mehr.
    anfang = (prompt or "").split("<d>")[0].split("Final state:")[0]
    for name in aus:
        if re.search(r"(?<![\w-])" + re.escape(name) + r" wears the [^.]*\bhand\b", anfang, re.I):
            aus[name] = re.sub(r"(?<![\w-])(?:(?:a )?pair of )?((?:[\w-]+ )?)gloves\b", r"one \1glove on the other hand", aus[name], count=1, flags=re.I)
    return aus


def mikro(projekt: dict) -> dict[str, str]:
    """{Figurenname: 'kein'|'hand'|'staender'} – nur Figuren mit fester Wahl."""
    return {b["label"]: b["mikro"] for b in figuren(projekt) if b.get("mikro") in MIKRO}


def ohne_mikro(projekt: dict) -> bool:
    """Alle Figuren 'kein Mikro' -> im ganzen Video kein Mikrofon."""
    f = figuren(projekt)
    return bool(f) and all(b.get("mikro") == "kein" for b in f)


def pruef_extras(projekt: dict) -> dict:
    return {"mikro_wahl": mikro(projekt), "kein_mikro": ohne_mikro(projekt), "nebenfiguren": nebenfiguren(projekt),
            "ortsplan": ortsplan(projekt), "look": stil.look(projekt),
            "showlicht": (__import__("licht").verboten(projekt), projekt.get("licht_behalten") or [])}


def orte(projekt: dict) -> dict[str, str]:
    """{Ortsname: englische Beschreibung} – eigener Ort-Steckbrief hat Vorrang vor der automatischen Uebersetzung."""
    aus = dict((projekt.get("orte_auto") or {}))
    bild_orte = {}
    for b in projekt.get("bilder") or []:
        if b.get("rolle") == "scene" and b.get("label") and planer.eine_zeile(b.get("steckbrief")):
            bild_orte[b["label"]] = planer.eine_zeile(b["steckbrief"])
    # v1.26.4: 'Weihnachtsmarkt (fest)' aus dem Konzept ist derselbe Ort wie das Bild 'Weihnachtsmarkt'
    basis = {_ort_basis(n) for n in bild_orte}
    aus = {n: t for n, t in aus.items() if _ort_basis(n) not in basis}
    aus.update(bild_orte)
    return {n: t for n, t in aus.items() if t}


def _ort_basis(name: str) -> str:
    return re.sub(r"\s*\([^)]*\)\s*", " ", str(name or "")).strip().lower()


DEUTSCH = re.compile(r"[äöüß]|\b(?:der|die|das|und|mit|ein|eine|einem|hinten|links|rechts|vorne)\b", re.I)


def ist_deutsch(text: str) -> bool:
    """Grobe Pruefung, ob eine 'Uebersetzung' noch deutsch ist (H3 versteht nur Englisch)."""
    return len(DEUTSCH.findall(text or "")) >= 3


def orte_ohne_steckbrief(projekt: dict) -> list[tuple[str, str]]:
    """[(Ortsname, Konzepttext)] fuer Orte aus dem Konzept, die noch keine englische Beschreibung haben."""
    vorhanden = orte(projekt)
    aus = []
    for eintrag in ((projekt.get("konzept") or {}).get("orte") or []):
        name, _, text = str(eintrag).partition(":")
        name, text = name.strip(), text.strip()
        if name and text and name not in vorhanden and _ort_basis(name) not in {_ort_basis(n) for n in vorhanden}:
            aus.append((name, text))
    return aus


def _satzteile(text: str) -> str:
    return re.sub(r"[.]+\s+", "; ", text)


def szenen_satz(prompt: str, ortsliste: dict[str, str], kein_mikro: bool = False) -> str:
    """'Scene (identical in every clip): Neonhalle = …; no microphones … .' – nur passende Orte."""
    if len(ortsliste) == 1:
        gewaehlt = list(ortsliste.items())
    else:
        gewaehlt = [(n, t) for n, t in ortsliste.items() if _kommt_vor(n, prompt)]
        if not gewaehlt and ortsliste:   # v1.26.4: Prompt nennt den Ort nicht beim Namen -> Ort aus dem Bild (zuletzt)
            gewaehlt = [list(ortsliste.items())[-1]]
    gewaehlt = [(n, t) for n, t in gewaehlt if not ist_deutsch(t)]
    teile = [f"{n} = {_satzteile(t.rstrip('. '))}" for n, t in gewaehlt]
    licht = licht_satz(" ".join(t for _, t in gewaehlt))
    if licht:   # v1.28.0: Tageszeit fest – sonst springt das Licht bei einer neuen Totale (Einer geht noch, Clip 18)
        teile.append(licht)
    if kein_mikro:
        teile.append(KEIN_MIKRO_SZENE)
    return (MARKE_ORT + " " + "; ".join(teile) + ". ") if teile else ""


LICHT = [(r"\bnight\b|\bnighttime\b|\bmidnight\b", "it is night in every shot and the sky stays dark"),
         (r"\bsunset\b|\bgolden hour\b", "it is sunset in every shot with the same warm low sunlight"),
         (r"\bsunrise\b|\bdawn\b", "it is dawn in every shot with the same soft early light"),
         (r"\bdusk\b|\bblue hour\b|\bevening\b|\btwilight\b", "it is the same evening blue hour in every shot"),
         (r"\bdaylight\b|\bsunny\b|\bmidday\b|\bnoon\b|\bmorning\b|\bdaytime\b", "it is daytime in every shot with the same light")]


def licht_satz(text: str) -> str:
    """v1.28.0: feste Tageszeit aus der Ortsbeschreibung (erste passende Angabe)."""
    for muster, satz in LICHT:
        if re.search(muster, text or "", re.I):
            return satz
    return ""


EINZEL = re.compile(r"\b(?:a|the) single ((?:[\w-]+,? ){0,5}?)(candelabra|chandelier|mirror|table|chair|armchair|lamp|bed|sofa|couch|piano|"
                    r"throne|altar|clock|wardrobe|desk|bench|fireplace|christmas tree|tree|figure|statue|sculpture|snowman)\b", re.I)


def einzelstuecke(text: str) -> list[str]:
    """Moebel/Einzelstuecke, die der Prompt mit 'a single …' beschreibt (Reihenfolge des Auftretens, ohne Doppelte)."""
    aus = []
    for m in EINZEL.finditer(text or ""):
        w = m.group(2).lower()
        if w in ("tree", "figure", "statue", "sculpture", "snowman"):   # v1.26.4/1.27.3: volle Beschreibung behalten
            w = (m.group(1).replace(",", "").strip() + " " + w).strip()
        if w not in aus:
            aus.append(w)
    return aus


def _ortsplan_noetig(projekt, text):
    # Neutrale Bestandsfassungen wie bisher aufbauen. Bei Spielanweisungen
    # zählen Ortswechsel, keine Mundbewegungen, Blickwechsel oder Dialogworte.
    import drehbuch
    if not re.search(r"\(S\d+\) " + drehbuch.EMOTIONSREDE, text):
        return True
    for shots in (projekt.get("standorte") or {}).values():
        if len({tuple(sorted(pos.items())) for pos in shots.values()}) > 1:
            return True
    regie = re.sub(r"<d>.*?</d>", "", text, flags=re.I|re.S)
    return bool(re.search(r"\b(?:walks?|runs?|steps?|crosses|enters?|exits?|approaches|leaves|"
                          r"moves? (?:to|across|towards?|away|into|from|behind|through)|tracking shot)\b", regie, re.I))


def alles_einfuegen(prompt: str, projekt: dict) -> str:
    """Figuren-Steckbriefe, Ort, Mikro-Regel und Nebenfiguren in Shot 1 einsetzen (idempotent)."""
    import aussen
    if aussen.im_prompt(prompt):   # draußen gelten Ortsbild, Ortsplan und feste Gegenstände des Innenraums nicht
        prompt = prompt.replace("Soundscape: " + planer.ortston(projekt), "Soundscape: Quiet street ambience")
        projekt = {**projekt, "bilder": [b for b in projekt.get("bilder") or [] if b.get("rolle") != "scene"],
                   "orte_auto": {}, "ortsplan": [], "gegenstaende": [], "kulisse_fest": False}
    dinge = gegenstaende(projekt)
    if dinge:   # v1.29.0: volle Beschreibung im Text -> kurzer Name (genau einmal beschrieben, im festen Satz)
        prompt = dinge_kuerzen(_dinge_weg(prompt or ""), dinge)
    plan = ortsplan(projekt)
    if plan and not projekt.get("kulisse_fest") and not _ortsplan_noetig(projekt, _alten_satz_weg(prompt or "")):
        plan = []
    if plan:   # v1.30.0: Seitenangaben im Handlungstext an den Ortsplan angleichen
        prompt = seiten_angleichen(prompt or "", plan)[0]
    neu = einfuegen(prompt, sichtbare_kleidung(prompt, steckbriefe(projekt)))
    rest = _alten_satz_weg(neu)
    ort_satz = szenen_satz(rest, orte(projekt), ohne_mikro(projekt))
    einzeln = einzelstuecke(rest)
    if ort_satz and einzeln:   # v1.24.0: doppelte Kerzenleuchter u. Ae. vermeiden
        ort_satz = ort_satz.rstrip()[:-1] + "; exactly one " + " and one ".join(einzeln) + " in the whole scene. "
    if plan and projekt.get("kulisse_fest"):
        basis = ort_satz.rstrip()[:-1] + "; " if ort_satz else MARKE_ORT + " "
        ort_satz = basis + "fixed layout: " + ", ".join(
            _satzteile(e["ding"] + " " + e["lage"]) for e in plan) + ". "
    elif ort_satz and plan:   # v1.30.0: fester Ortsplan – wo jedes feste Element steht
        ort_satz = ort_satz.rstrip()[:-1] + "; " + plan_text(plan) + ". "
    satz = ort_satz + stil.satz(projekt) + neben_satz(rest, nebenfiguren(projekt), list(steckbriefe(projekt))) \
        + stimmen_satz(rest, projekt) \
        + dinge_satz(rest + " " + _start_text(prompt), dinge, bool(projekt.get("kulisse_fest") and (plan or orte(projekt))))   # ohne Ort wechselt die Kulisse: nur wo genannt (Test G)   # v1.33.0: Stil-Satz hinter dem Ort
    if not satz:
        return neu
    m = re.match(r"\s*\[Shot 1\](?: At 00:00\.000,)?\s*", neu)
    start = m.end() if m else 0
    i = neu.find(MARKE, start)
    if i == start:     # hinter den Figuren-Satz
        rest = neu[i:]
        e = re.search(r"\.\s", rest)
        start = i + (e.end() if e else len(rest))
    return neu[:start] + satz + neu[start:]


# --- Nebenfiguren (seit v1.17.0) ---------------------------------------------------------------------------
# Problem (Christmas Time Again, 05.12.2026): Gaeste ohne Beschreibung trugen in vielen Clips dieselbe Santa-Jacke wie
# die Hauptfigur – H3 rendert jeden Clip einzeln und nimmt die einzige beschriebene Kleidung. Loesung wie beim Ort:
# Nebenfiguren aus dem Konzept bekommen ein festes englisches Aussehen, das wortgleich in jeden Clip kommt, in dem
# ihr Name vorkommt – plus der Satz, dass niemand sonst das Outfit der Hauptfigur traegt.

def nebenfiguren(projekt: dict) -> dict[str, str]:
    """{Name: englisches Aussehen} – eigener Eintrag hat Vorrang vor der automatischen Uebersetzung."""
    haupt = {b.get("label") for b in figuren(projekt)}
    aus = dict(projekt.get("nebenfiguren_auto") or {})
    for name, text in (projekt.get("nebenfiguren") or {}).items():
        aus[name] = text
    return {n: planer.eine_zeile(t) for n, t in aus.items() if n and n not in haupt and planer.eine_zeile(t)}


KEIN_NAME = re.compile(r"(?:image|bild|foto|photo|picture|img|screenshot|bildschirmfoto|chatgpt|gemini|download|unbenannt|untitled|figur|character|person|"
                       r"charakter|turnaround|sheet|referenz|reference|final|neu|new|copy|kopie|\w*vorlage)$", re.I)


def dateiname(pfad: str) -> str:
    """„Suse_Schrubber_ Singlevorlage_00_5.png“ -> „Suse_Schrubber“. Leer, wenn kein Name erkennbar ist."""
    stamm, teile = re.split(r"[\\/]", str(pfad or ""))[-1].rsplit(".", 1)[0], []
    for t in re.split(r"[\s_]+", stamm):
        if KEIN_NAME.match(t) or not re.fullmatch(r"[A-ZÄÖÜ][^\W\d_](?:[^\W\d_]|['-]){0,18}", t) or len(teile) == 3:
            break
        teile.append(t)
    return ("_" if "_" in stamm else " ").join(teile)


def doppelte_namen(projekt: dict) -> list[tuple[str, str]]:
    """[(Name im Drehbuch, Name in der Besetzung)], wenn dieselbe Person zwei Namen hat. Anlass: Piratenfilm vom 28.12.2026, Suse lief
    doppelt durchs Bild, weil der Dialog Figur_2 sagte und die Handlung Suse_Schrubber."""
    text, aus = str(projekt.get("szenen") or ""), []
    labels = {str(b.get("label") or "").casefold() for b in figuren(projekt)}
    for b in figuren(projekt):
        name, label = dateiname(b.get("pfad")), str(b.get("label") or "")
        teile = re.split(r"[ _]", name)
        if len(teile) < 2 or name.casefold() in labels or label.casefold() in {t.casefold() for t in teile}:
            continue
        if m := re.search(r"(?<!\w)" + r"[ _]".join(map(re.escape, teile)) + r"(?!\w)", text):
            aus.append((m[0], label))
    return aus


def _besetzt(projekt: dict, name: str) -> bool:
    """Gehört der Name zu einer besetzten Figur? „Suse Schrubber“ = Bild „Suse_Schrubber.png“, auch wenn sie in der Besetzung Figur_1 heißt."""
    glatt = lambda t: re.sub(r"[\s_-]+", " ", str(t or "")).strip().casefold()
    kern = glatt(name)
    for b in figuren(projekt):
        for voll in (glatt(b.get("label")), glatt(dateiname(b.get("pfad")))):
            if kern and voll and (kern == voll or " " in voll and kern == voll.split()[0] and not voll.split()[1][:1].isdigit()):
                return True
    return False


def nebenfiguren_konzept(projekt: dict) -> list[tuple[str, str]]:
    """[(Name, Konzeptbeschreibung)] aller Konzept-Figuren ohne eigenes Referenzbild."""
    haupt = {b.get("label") for b in figuren(projekt)}
    aus = []
    for f in ((projekt.get("konzept") or {}).get("figuren") or []):
        name = str((f or {}).get("name") if isinstance(f, dict) else str(f).partition(":")[0]).strip()
        text = str((f or {}).get("beschreibung") if isinstance(f, dict) else str(f).partition(":")[2]).strip()
        if name and name not in haupt and not _besetzt(projekt, name):
            aus.append((name, text))
    # Auftritte aus der Handlungsliste, z. B. "Joker lowers himself". Ohne Aussehen erfindet H3 die Figur.
    bekannt = {n.casefold() for n in haupt | {n for n, _ in aus} if n}
    for a in projekt.get("beats") or []:
        name = gast_name(a)
        if name and name.casefold() not in bekannt and not _besetzt(projekt, name):
            bekannt.add(name.casefold())
            aus.append((name, ""))
    return aus


def gast_name(a: dict, namen=()) -> str:
    """Eigenname eines Gasts, z. B. „Joker“. Er steht in beiden Sprachen gleich, Dinge wie Konfetti nicht."""
    m = re.match(r"([A-ZÄÖÜ][\w-]+)\b \w+", a.get("en") or "") if a.get("gast") else None
    if not m or str(a.get("typ", "")).casefold() in ("effect", "effekt") or not re.search(
            r"(?<!\w)" + re.escape(m[1]) + r"(?!\w)", a.get("text") or a["en"]):
        return ""
    if m[1].casefold() in {"a", "an", "the", "another", "one", "someone", "both", "they", "he", "she", "it", "confetti", "smoke", "rain",
                           "snow", "fog", "water", "music", "light", "lights", "fire", "dust", "everyone", "everybody", "people", "nobody",
                           "his", "her", "their", "its", "suddenly", "then", "two", "three", "glitter", "sparks", "steam", "wind"}:
        return ""
    return "" if any(n and n.split()[0].casefold() == m[1].casefold() for n in namen) else m[1]


def gaeste_ohne_aussehen(projekt: dict, prompt: str) -> list[str]:
    """Benannte Gäste im Prompt, deren Aussehen H3 nur raten könnte."""
    da = {n.casefold() for n in nebenfiguren(projekt)} | {str(b.get("label")).casefold() for b in figuren(projekt)}
    namen = dict.fromkeys(filter(None, (gast_name(a) for a in projekt.get("beats") or [])))
    return [n for n in namen if n.casefold() not in da and _kommt_vor(n, prompt)]


def nebenfiguren_ohne_steckbrief(projekt: dict) -> list[tuple[str, str]]:
    vorhanden = nebenfiguren(projekt)
    return [(n, t) for n, t in nebenfiguren_konzept(projekt) if n not in vorhanden and t]


ZAHLWORT = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8,
            "neun": 9, "zehn": 10, "elf": 11, "zwölf": 12}


def gruppen_anzahl(projekt: dict, name: str, text: str = "") -> int:
    """Wie viele Personen hat die Gruppe? Aus den Prompts („eight Party Friends“) oder dem Konzepttext (v1.21.4)."""
    quellen = [str(p.get("video_prompt") or "") for p in (projekt.get("prompts") or [])] + [text or ""]
    zahl = r"(\d{1,2}|" + "|".join(ZAHLWORT) + r")"
    zaehlung = {}
    for q in quellen:
        for m in re.finditer(zahl + r"\s+(?:[\w-]+\s+){0,2}?" + re.escape(name), q, re.I):
            w = m.group(1).lower()
            n = int(w) if w.isdigit() else ZAHLWORT.get(w, 0)
            if 2 <= n <= 30:
                zaehlung[n] = zaehlung.get(n, 0) + 1
    return max(zaehlung, key=zaehlung.get) if zaehlung else 0


def _einzeln_sichern(name: str, text: str) -> str:
    """Einzelne Figur oder Tier: „A single …“ voranstellen, damit H3 sie nicht doppelt zeigt (Requisiten-Regel, v1.21.4)."""
    t = text.strip()
    if not t or ist_gruppe(name, t) or re.match(r"(?i)(a single|one|exactly one)\b", t):
        return t
    if re.match(r"(?i)an?\s", t):
        return re.sub(r"(?i)^an?\s+", "A single ", t, count=1)
    return "A single " + t[0].lower() + t[1:]


LEER_WOERTER = {"none", "nothing", "n/a", "na", "null", "-", "—", "keine", "keins", "nichts", "nichts.", "none.", "nothing."}


def _nichts_leer(text) -> str:
    """„None“, „nichts“ & Co. aus der Bild-KI als leer behandeln (sonst stand „Schwer zu erkennen: None“, v1.21.5)."""
    t = planer.eine_zeile(text)
    return "" if t.strip().lower() in LEER_WOERTER else t


def nebenfigur_uebersetzen(ollama, name: str, text: str, hauptfiguren: list[str] | None = None, anzahl: int = 0) -> str:
    """Konzept-Beschreibung einer Nebenfigur/Gruppe -> eine englische Zeile mit festem Aussehen (Kleidung, Farben).
    v1.21.4: Gruppen mit genauer Zahl und fester Aufteilung (z. B. four men and four women), Einzelne/Tiere mit
    „A single …“, kein Teil des Hauptfiguren-Outfits (auch keine Muetzen/Accessoires daraus)."""
    text = " ".join(str(text or "").split())
    if not text:
        return ""
    system, nutzer = nebenfigur_anweisung(name, text, hauptfiguren, anzahl)
    import prompt_sprache
    aussehen = ""
    for zusatz in ("", "\n\nYour last answer contained German words. Write every word in English."):   # Test V: „feiernde Wikinger“ blieb deutsch
        d = ollama.json_chat(system, nutzer + zusatz,
            {"type": "object", "properties": {"aussehen": {"type": "string"}}, "required": ["aussehen"]},
            temperatur=0.3, max_ausgabe=300)
        aussehen = planer.eine_zeile(d.get("aussehen"))
        uebernommen = {w.lower() for w in re.findall(r"[^\W\d_]{7,}", aussehen)} & {w.lower() for w in re.findall(r"[^\W\d_]{7,}", text)}
        if not prompt_sprache.deutsch(aussehen) and not (prompt_sprache.deutsch(text) and len(uebernommen) >= 2):
            break
    return _einzeln_sichern(name, aussehen)


def nebenfigur_anweisung(name: str, text: str, hauptfiguren: list[str] | None = None, anzahl: int = 0, art: str = "music video") -> tuple[str, str]:
    """(Systemtext, Nutzertext) fuer den Nebenfiguren-Vorschlag – fuer Ollama und fuer die Claude/Gemini-Bruecke.
    v1.27.3: Gruppen bekommen abwechslungsreiche, zum Ort passende Kleidung je Person statt alle Pullover + Jeans."""
    verbot = (" Never give them a costume, uniform, signature outfit, hat or accessory of the main character(s) "
              + ", ".join(hauptfiguren) + ". Describe only what is visible, never what is absent.") if hauptfiguren else ""
    zahl = (f" The group has exactly {anzahl} people – use this number." if anzahl else "")
    system = ("You turn a German or English description of a supporting character or a group of people in a "
              f"{art} into ONE concise English line that fixes their look for a video model. For a group: the exact "
              "number of people and a concrete split instead of vague words like 'mixed genders' (e.g. 'four men and "
              "four women, aged 25 to 50'), then VARIED individual outfits that fit the place, season and mood: give "
              "the people different garments, colours and styles (e.g. 'a navy parka, a camel wool coat, a red puffer "
              "jacket, a grey hoodie under a denim jacket, a green knit sweater; jeans, chinos, a long skirt; beanies "
              "and scarves on some'), not one uniform look for everybody. If the place suggests it, add what they hold "
              "(e.g. 'each holding a plain brown ceramic mug of mulled wine' at a Christmas market, drinks at a bar), "
              "clearly different from any prop of the main character; what the text excludes stays out completely (e.g. no fur). For a single person or an animal: start with "
              "'A single', then species/age, clothing or colours and size. Keep what the text says. No actions, no "
              "camera, no names of other characters." + zahl + verbot + " Max 60 words.")
    return system, f"{name}:\n{text}"


def nebenfiguren_ergaenzen(projekt: dict, ollama, melden=print) -> list[str]:
    """Fehlende Nebenfiguren einmal uebersetzen und im Projekt merken. Rueckgabe: neu uebersetzte Namen."""
    offen = nebenfiguren_ohne_steckbrief(projekt)
    if not offen:
        return []
    auto = dict(projekt.get("nebenfiguren_auto") or {})
    neu = []
    for name, text in offen:
        try:
            auto[name] = nebenfigur_uebersetzen(ollama, name, text, list(steckbriefe(projekt)),
                                                gruppen_anzahl(projekt, name, text) if ist_gruppe(name, text) else 0)
            neu.append(name)
        except Exception as e:   # ohne Ollama: ohne Nebenfiguren-Satz weiter, aber sagen
            melden(f"Nebenfigur „{name}“ konnte nicht beschrieben werden ({e}) – bitte das Aussehen selbst eintragen.")
    projekt["nebenfiguren_auto"] = {n: t for n, t in auto.items() if t}
    return neu


GRUPPEN_TEXT = re.compile(r"\b(group|crowd|guests|friends|dancers|people|adults|kids|children|several|many|"
                         r"(?:two|three|four|five|six|seven|eight|nine|ten|twelve|\d+)\s+(?:\w+\s+)?"
                         r"(?:adults|people|guests|friends|dancers|kids|children|men|women))\b", re.I)
UNSCHARF = re.compile(r"\b(out of focus|blurred|blurry|bokeh|shallow depth of field|soft focus|defocused)\b", re.I)
TOTALE = re.compile(r"\b(wide|extreme wide|full shot|establishing|long shot)\b", re.I)
GRUPPE_ZUSATZ = "in wide shots they stay in the softly blurred background"
# v1.27.6: Einer geht noch – Gaeste standen wie Statisten in einer Reihe und schauten in die Kamera
GRUPPE_LOCKER = ("spread out in small clusters of two or three at different depths, chatting with each other, "
                 "turned partly away from the camera")   # v1.28.0: positiv – "never in a line" wurde als Reihe gelesen


def ist_gruppe(name: str, text: str = "") -> bool:
    """Gruppe statt Einzelperson (Party Friends, eight guests …)?"""
    if GRUPPE.search(name or ""):
        return True
    # v1.29.1: "Jonas = one of the Market Friends: a man …" ist eine Einzelperson, keine Gruppe
    if re.match(r"\s*(?:a|an|one)\s+(?:(?:young|old|older|tall|short|[\w-]+-year-old)\s+)?(?:man|woman|boy|girl|person|guy|lady)\b|"
                r"\s*one of the\b", text or "", re.I):
        return False
    return bool(GRUPPEN_TEXT.search(text or ""))


def gruppe_im_prompt(prompt: str, liste: dict[str, str]) -> bool:
    """Kommt im Prompt eine Gruppe vor (benannte Gruppen-Nebenfigur oder Gruppenwort)?"""
    text = _alten_satz_weg(re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S))
    text = eigene_weg(text).split("Soundscape:", 1)[0]
    text = re.sub(r"\b(?:both|the two|two|2|pair of)\s+(?:\w+\s+)?(?:people|friends|dancers|guests|fans)\b"
                  r"|\b(?:no|without|never|exclude)\s+(?:(?:any|more|other|additional|extra|visible|background)\s+)*"
                  r"(?:people|guests|crowds?|extras|dancers|friends|onlookers|bystanders)\b", " ", text, flags=re.I)
    if any(ist_gruppe(n, t) and _kommt_vor(n, text) for n, t in liste.items()):
        return True
    return any(not re.search(r"\b(no|without|any|never)\s+(other\s+|more\s+)?$", text[max(0, w.start() - 25):w.start()], re.I)
               for w in GRUPPE.finditer(text))


def scharfe_totale(prompt: str, liste: dict[str, str]) -> str:
    """Shot mit Totale + Gruppe, aber ohne Unschaerfe-Angabe -> Shot-Anfang als Fundstelle, sonst ''."""
    text = eigene_weg(_alten_satz_weg(re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S)))
    gruppen = [n for n, t in liste.items() if ist_gruppe(n, t)]
    for shot in re.split(r"(?=\[Shot \d+\])", text):
        if not TOTALE.search(shot) or UNSCHARF.search(shot):
            continue
        if gruppe_im_prompt(shot, liste):
            m = TOTALE.search(shot)
            return shot[max(0, m.start() - 10):m.end() + 30].strip()
    return ""


def stimmen_satz(prompt: str, projekt: dict) -> str:
    """'Voices (identical in every clip): Tom has a deep calm male voice. ' – nur wer hier spricht und keine Stimmprobe hat."""
    teile = [f"{b['label']} has {planer.eine_zeile(b['stimmtext']).rstrip('. ')}" for b in figuren(projekt)
             if planer.eine_zeile(b.get("stimmtext")) and not b.get("stimme")
             and re.search(r"(?<![\w-])" + re.escape(b["label"]) + r" \(S\d", prompt, re.I)]
    return f"{MARKE_STIMMEN} {_satzteile('; '.join(teile))}. " if teile else ""


def neben_satz(prompt: str, liste: dict[str, str], hauptfiguren: list[str] | None = None) -> str:
    """'Other people (identical in every clip): Party Friends = …; only Chris wears the outfit …. ' –
    nur Nebenfiguren, deren Name im Prompt vorkommt."""
    gewaehlt = [(n, t) for n, t in liste.items() if _kommt_vor(n, prompt)]
    if not gewaehlt:
        return ""
    teile = [f"{n} = {_satzteile(t.rstrip('. '))}"
             + (f", {GRUPPE_ZUSATZ}" if ist_gruppe(n, t) and GRUPPE_ZUSATZ not in t and "seen from behind" not in t else "")
             + (f", {GRUPPE_LOCKER}" if ist_gruppe(n, t) and not re.search(r"\bclusters?\b", t, re.I) else "")
             for n, t in gewaehlt]
    if hauptfiguren:
        wer = " and ".join(hauptfiguren)
        teile.append(f"only {wer} {'wears' if len(hauptfiguren) == 1 else 'wear'} the outfit from the fixed look, "
                     "nobody else copies it")
    return MARKE_NEBEN + " " + "; ".join(teile) + ". "


# v1.35.0: Saetze, die der Assistent selbst einfuegt (Format, Dialog-Regeln) – nie anmeckern, nie umschreiben
EIGENE_SAETZE = re.compile(r"(?:Vertical 9:16 portrait frame|Vertical 3:4 portrait frame|Horizontal 16:9 widescreen frame"
                           r"|Upright vertical portrait shot|While talking, the characters look at each other"
                           r"|Only the written dialogue lines are spoken|No dialogue: nobody speaks|[^.]*\beach appear exactly once"
                           r"|[^.]*\bappears exactly once)[^.]*\.", re.I)


def eigene_weg(text: str) -> str:
    return EIGENE_SAETZE.sub(" ", text or "")


def gruppe_ohne_aussehen(prompt: str, liste: dict[str, str]) -> str:
    """Personen-/Gruppenwort im Prompt, aber keine Nebenfigur mit festem Aussehen genannt -> das Wort, sonst ''."""
    text = eigene_weg(_alten_satz_weg(re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S)))   # v1.35.0: ohne eigene Saetze
    if any(_kommt_vor(n, text) for n in liste):
        return ""
    for w in GRUPPE.finditer(text):   # "no other people", "without any guests" ist eine Verneinung, kein Auftritt
        if not re.search(r"\b(no|without|any|never)\s+(other\s+|more\s+)?$", text[max(0, w.start() - 25):w.start()], re.I):
            return w.group(0)
    return ""


def _kommt_vor(name: str, text: str) -> bool:
    # v1.27.5: 'the Market Friends' auch als 'the blurred Market Friends' / 'Market Friends' finden
    kern = re.sub(r"^(?:the|a|an)\s+", "", str(name or "").strip(), flags=re.I) or name
    return bool(re.search(rf"(?<![\w-]){re.escape(kern)}(?![\w-])", text, re.I))


def einfuegen(prompt: str, briefe: dict[str, str]) -> str:
    """Steckbriefe der Figuren, die im Prompt vorkommen, direkt hinter [Shot 1] einsetzen (idempotent)."""
    if not prompt:
        return prompt
    ohne = _alten_satz_weg(prompt, lippen=False)   # Test J: Testclip und Nachdreh verloren sonst den Lippen-Satz
    if not briefe:   # v1.30.0: auch ohne Figuren die alten festen Saetze entfernen (sonst doppelt)
        return ohne
    i = prompt.find("Opening state (continues from the previous clip):")   # v1.23.0: Figuren aus der Uebergabe zaehlen mit
    start_text = prompt[i:prompt.find(". ", i) + 1] if i >= 0 else ""
    figuren = [(n, t) for n, t in briefe.items() if _kommt_vor(n, ohne + " " + start_text)]
    if not figuren:
        return ohne
    # Punkte im Steckbrief zu Semikolons, damit der Satz eindeutig am ersten ". " endet (wichtig fuers Ersetzen)
    satz = MARKE + " " + ", ".join(f"{n} ({_satzteile(t.rstrip('. '))})" for n, t in figuren) + ". "
    m = re.match(r"\s*\[Shot 1\](?: At 00:00\.000,)?\s*", ohne)
    if m:
        return ohne[:m.end()] + satz + ohne[m.end():]
    return satz + ohne


def _alten_satz_weg(prompt: str, lippen: bool = True) -> str:
    """Entfernt die eingefuegten Saetze 'Fixed look …', 'Scene …' und 'Other people …' (enden jeweils am ersten '. ')."""
    for marke in (MARKE, MARKE_ORT, stil.MARKE_STIL, MARKE_NEBEN, MARKE_STIMMEN, MARKE_DINGE, MARKE_MOEBEL, MARKE_GESANG, "Motion: the movement keeps", "Opening state (continues from the previous clip):"):
        i = prompt.find(marke)
        if i < 0 or not lippen and marke in (MARKE_GESANG, "Motion: the movement keeps"):
            continue
        rest = prompt[i:]
        m = re.search(r"\.\s", rest)
        ende = i + (m.end() if m else len(rest))
        prompt = (prompt[:i] + prompt[ende:]).replace("  ", " ")
    return prompt


def konflikte(prompt: str, briefe: dict[str, str]) -> list[dict]:
    """Saetze ausserhalb des Steckbriefs, die einer Figur mit Steckbrief Kleidung/Haare zuschreiben."""
    if not briefe:
        return []
    text = _alten_satz_weg(re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S))
    funde = []
    for satz in re.split(r"(?<=[.!?])\s+|\[Shot \d+\]", text):
        for name in briefe:
            if _kommt_vor(name, satz):
                # v1.28.0: Kleidung einer Statue/Figur ("red painted coat") gehoert nicht der Person
                pruef = re.sub(r"\b(?:statue|figure|sculpture|snowman|mannequin|doll)\b[^.;]*", " ", satz, flags=re.I)
                pruef = re.sub(r"\b(?:painted|carved)\s+(?:[\w-]+\s+){0,2}", " ", pruef, flags=re.I)
                pruef = re.sub(r"\b(?:on|at the) top of\b", " ", pruef, flags=re.I)
                w = KLEIDUNG.search(pruef) if _kommt_vor(name, pruef) else None
                if w and not re.search(r"\b(microphone|mic)\b", w.group(0), re.I):
                    funde.append({"name": name, "stelle": w.group(0), "satz": satz.strip()[:160]})
                    break
    return funde


def mikro_konflikte(prompt: str, wahl: dict[str, str], kein_mikro: bool = False) -> list[dict]:
    """Saetze, die der Mikro-Einstellung widersprechen (Mikro trotz 'kein', Weitergeben trotz 'eigenes')."""
    if not wahl and not kein_mikro:
        return []
    text = _alten_satz_weg(re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S))
    funde = []
    for satz in re.split(r"(?<=[.!?])\s+|\[Shot \d+\]", text):
        w = MIKRO_WORT.search(satz)
        if not w:
            continue
        betroffen = [n for n, m in wahl.items() if _kommt_vor(n, satz)]
        if kein_mikro or any(wahl[n] == "kein" for n in betroffen):
            funde.append({"art": "kein", "stelle": w.group(0), "satz": satz.strip()[:160]})
        elif any(wahl[n] in ("hand", "staender", "buehne") for n in betroffen) and re.search(
                r"\b(hands?|pass(es)?|gives?|takes?|grabs?|picks? up|places?|puts?|sets?|lays?|drops?)\b[^.]{0,40}\bmic", satz, re.I):
            funde.append({"art": "wechsel", "stelle": w.group(0), "satz": satz.strip()[:160]})
    return funde


GERAET = re.compile(r"\b(keyboards?|synthesi[sz]ers?|synths?|pianos?|keytars?|DJ (?:decks?|consoles?|controllers?|booths?)|"
                    r"turntables?|mixing (?:desks?|consoles?)|drum (?:kits?|sets?)|organs?)\b", re.I)
AUSRICHTUNG = re.compile(r"\b(facing|faces|keys? (?:face|facing|toward|towards|pointing)|front (?:side|panel)|back panel|"
                         r"rear panel|turned toward|oriented|upright|keyboard side)\b", re.I)


def ausrichtung_fehlt(prompt: str) -> str:
    """Name des Geraets, wenn im Prompt ein Geraet mit Vorder-/Rueckseite ohne Ausrichtung vorkommt."""
    text = re.sub(r"Final state:[^\[]*", " ", _alten_satz_weg(prompt or ""))
    erster = ""
    for satz in re.split(r"(?<=[.!?])\s+|\[Shot \d+\]", text):
        g = GERAET.search(satz)
        if not g:
            continue
        # Ausrichtung zaehlt nur, wenn sie im selben Satz nah beim Geraet steht (nicht "Cyntia faces the camera")
        nah = satz[max(0, g.start() - 80): g.end() + 120]
        if AUSRICHTUNG.search(nah) and not re.search(r"\b(?:he|she|they|\w+2?)\s+(?:faces|facing)\s+(?:the camera|each other)\b",
                                                      nah[nah.lower().find(g.group(0).lower()):], re.I):
            return ""
        erster = erster or g.group(0)
    return erster


def pruefen_text(text: str) -> list[str]:
    hinweise = []
    if len(text) > MAX_LAENGE:
        hinweise.append(f"Steckbrief ist lang ({len(text)} Zeichen) – besser unter {MAX_LAENGE}, sonst bleibt im Prompt "
                        "weniger Platz für die Handlung.")
    if planer._ist_deutsch(text):
        hinweise.append("Der Steckbrief scheint Deutsch zu sein – bitte übersetzen lassen (H3 versteht Englisch zuverlässiger).")
    return hinweise


def uebersetzen(ollama, text: str) -> str:
    """Deutsch (oder Stichworte) -> ein englischer Steckbrief-Satz. Nichts hinzuerfinden."""
    text = " ".join(str(text or "").split())
    if not text:
        return ""
    d = ollama.json_chat(
        "You turn a German or English description of a character's fixed look into ONE concise English line for a "
        "video model: hair, face accessories, upper body, lower body, shoes, other accessories – in that order, "
        "separated by commas or semicolons. Translate faithfully; do not add anything that is not in the text; "
        "no names, no actions, no background. Max 60 words.",
        f"Description:\n{text}",
        {"type": "object", "properties": {"look": {"type": "string"}}, "required": ["look"]},
        temperatur=0.1, max_ausgabe=300)
    return planer.eine_zeile(d.get("look")) or text


# ------------------------------------------------------------ Steckbrief aus dem Bild (v1.11.0)
BILD_ENDUNGEN = {".png", ".jpg", ".jpeg", ".webp"}
MAX_BILD_BYTES = 15 * 1024 * 1024

BILD_REGELN = (
    "You describe the FIXED LOOK of ONE character from a reference image, for a video model that must keep the "
    "outfit identical in every clip. For non-human characters prioritize visible anatomy and markings "
    "(colours, surface, belly, limbs, claws, tail, spikes) instead of human clothing categories. "
    "Omit absent items and negative lists. The image may show the same person several times (turnaround: front, side, "
    "back view) – it is ONE person; combine what the views show. Describe ONLY what is clearly visible, in this "
    "order: hair (colour, length, style) and facial hair; glasses or other face accessories; upper body (every "
    "layer, colours, materials, prints, logos as 'logo' without text); lower body; shoes; worn accessories "
    "(jewellery, gloves, belts, chains, watches). Use precise colour and material words (e.g. 'royal-blue glossy "
    "puffer vest', 'silver metallic cargo pants'). Do NOT describe background, pose, facial expression, lighting, "
    "body shape, skin, age, ethnicity or image style, no names, no hand-held props (a microphone is a prop, not "
    "clothing). Never guess hidden parts. One English line, items separated by commas or semicolons, max 60 words."
)
BILD_REGELN_OLLAMA = BILD_REGELN + " In 'unsicher' list in German, briefly, what was hard to see (or leave empty)."


def _bild_laden(pfad: str) -> tuple[Path, str]:
    import base64
    p = Path(pfad or "")
    if p.suffix.lower() not in BILD_ENDUNGEN or not p.is_file():
        raise ValueError("Bild nicht gefunden – bitte ein PNG-, JPG- oder WEBP-Bild aus der Besetzung nehmen.")
    if p.stat().st_size > MAX_BILD_BYTES:
        raise ValueError("Das Bild ist größer als 15 MB – bitte verkleinern.")
    return p, base64.b64encode(p.read_bytes()).decode("ascii")


def _kontext(name: str, beschreibung: str) -> str:
    teile = [f"Character name (do not write it in the answer): {name or 'unknown'}"]
    if (beschreibung or "").strip():
        teile.append(f"Role: {beschreibung.strip()}")
    return "\n".join(teile)


ORT_REGELN = (
    "You describe a LOCATION from a reference image so a video model can rebuild exactly this place in every clip. "
    "Describe only what is clearly visible: type of place, architecture and materials (walls, ceiling, beams, "
    "pillars), floor, fixed installations, light sources and colours, atmosphere (fog, haze). Do NOT describe people, "
    "crowds, text, logos or the image style; no camera words. One English line, max 50 words."
)


def aus_bild(ollama_bild, pfad: str, name: str = "", beschreibung: str = "", ort: bool = False) -> dict:
    """Bildmodell beschreibt das Aussehen. Rueckgabe {look, unsicher, modell}."""
    from ollama_client import OllamaFehler
    p, b64 = _bild_laden(pfad)
    info = ollama_bild.modell_info()
    if not info["installiert"]:
        raise OllamaFehler(f"Das Bildmodell „{ollama_bild.modell}“ ist in Ollama nicht installiert. Bitte in der "
                           f"Eingabeaufforderung: ollama pull {ollama_bild.modell} – oder in den Einstellungen "
                           f"ein anderes Bildmodell eintragen.")
    if info["sehen"] is False:
        raise OllamaFehler(f"„{ollama_bild.modell}“ kann keine Bilder sehen. Bitte in den Einstellungen ein "
                           f"Bildmodell eintragen, z. B. qwen3-vl:8b-instruct.")
    try:
        d = ollama_bild.bild_json_chat(
            (ORT_REGELN + " In 'unsicher' list in German, briefly, what was hard to see (or leave empty).") if ort
            else BILD_REGELN_OLLAMA,
            (f"Location name (do not write it): {name}" if ort else _kontext(name, beschreibung))
            + ("\nDescribe the location shown in the image." if ort else "\nDescribe the fixed look shown in the image."), [b64],
            {"type": "object", "properties": {"look": {"type": "string"}, "unsicher": {"type": "string"}},
             "required": ["look"]})
    finally:
        try:
            ollama_bild.entladen()   # Grafikspeicher fuer Maestro freigeben
        except Exception:
            pass
    look = planer.eine_zeile(d.get("look"))
    if not look:
        raise OllamaFehler("Das Bildmodell hat keine Beschreibung geliefert – bitte noch einmal versuchen.")
    return {"look": look, "unsicher": _nichts_leer(d.get("unsicher")), "modell": ollama_bild.modell, "bild": p.name}


def projektart_en(art: str) -> str:
    return "short film" if art == "kurzfilm" else "music video"


@sprache.ki_text
def bild_auftrag(ziel_name: str, pfad: str, name: str = "", beschreibung: str = "", ort: bool = False,
                 art: str = "musikvideo") -> str:
    """Text fuer Claude/Gemini im Browser; das Bild haengt der Nutzer selbst an."""
    p = Path(pfad or "")
    if ort:
        return (f"Hallo {ziel_name}! Im Anhang ist das Referenzbild „{p.name}“ eines Drehorts („{name}“). "
                f"Project type: {projektart_en(art)} (Maestro / H3). Bitte beschreibe den Ort so, dass das Videomodell ihn in jedem Clip "
                f"gleich aufbaut.\n\nRegeln:\n{ORT_REGELN}\n\nAntworte NUR mit der einen englischen Zeile – ohne "
                "Einleitung, ohne Anführungszeichen, ohne Markdown. Wenn etwas schwer zu erkennen war, schreib es "
                "danach in einer zweiten Zeile, die mit „Hinweis:“ beginnt.")
    return (f"Hallo {ziel_name}! Im Anhang ist das Referenzbild „{p.name}“ einer Figur. "
            f"Project type: {projektart_en(art)} (Maestro / H3). Bitte schreibe mir daraus einen Steckbrief für das feste Aussehen.\n\n"
            f"{_kontext(name, beschreibung)}\n\nRegeln:\n{BILD_REGELN}\n\n"
            "Antworte NUR mit der einen englischen Zeile – ohne Einleitung, ohne Anführungszeichen, ohne Markdown. "
            "Wenn etwas schwer zu erkennen war, schreib es danach in einer zweiten Zeile, die mit „Hinweis:“ beginnt.")


def antwort_lesen(text: str) -> dict:
    """Antwort aus Claude/Gemini: erste sinnvolle Zeile = Steckbrief, 'Hinweis:'-Zeile = unsicher."""
    kandidaten, hinweis = [], ""
    for zeile in str(text or "").replace("\r", "").split("\n"):
        z = zeile.strip().strip("`").strip().strip('"„“”*').strip()
        if not z or z.startswith("```"):
            continue
        if z.lower().startswith(("hinweis:", "note:")):
            hinweis = z.split(":", 1)[1].strip()
        elif not z.endswith(":"):
            kandidaten.append(z)
    # Einleitungssaetze ("Hier ist …") sind deutsch und kurz: englische, laengste Zeile nehmen
    englisch = [k for k in kandidaten if not planer._ist_deutsch(k)] or kandidaten
    look = max(englisch, key=len) if englisch else ""
    if not look:
        raise ValueError("In der Antwort steht keine Beschreibung.")
    return {"look": planer.eine_zeile(look), "unsicher": _nichts_leer(hinweis)}


def ort_uebersetzen(ollama, name: str, text: str) -> str:
    """Konzept-Ortsbeschreibung (oft deutsch) -> eine englische Zeile fuer H3. Nichts hinzuerfinden."""
    text = " ".join(str(text or "").split())
    if not text:
        return ""
    d = ollama.json_chat(
        "You turn a German or English description of a film location into ONE concise English line for a video "
        "model: type of place, architecture and materials, floor, light colours and atmosphere (fog, haze). "
        "Translate faithfully; add nothing that is not in the text; no people, no actions, no camera. Max 45 words.",
        f"Location {name}:\n{text}",
        {"type": "object", "properties": {"ort": {"type": "string"}}, "required": ["ort"]},
        temperatur=0.1, max_ausgabe=250)
    ort = planer.eine_zeile(d.get("ort"))
    ort = re.sub(r"^\s*" + re.escape(name) + r"\s*:\s*", "", ort)
    if ist_deutsch(ort):   # v1.26.4: Ollama hat nicht uebersetzt – lieber kein Ortssatz als ein deutscher
        raise ValueError("Übersetzung blieb deutsch")
    return ort


# --- Haltungs-Uebergabe (seit v1.23.0) -----------------------------------------------------------------------
# Problem (My Wife, My Life, My Destiny, 10.12.2026): Clip endet im Sitzen, der naechste beginnt stehend. H3 sieht nur
# den eigenen Prompt – der "Final state" des vorigen Clips muss deshalb am Anfang des naechsten stehen. Nur am selben
# Ort; ein Ortswechsel ist ein gewollter Schnitt.
MARKE_START = "Opening state (continues from the previous clip):"
LEER_ENDE = re.compile(r"[;,]?\s*(?:all )?(?:props|everything) (?:unchanged|as before)\b|[;,]?\s*same positions\b", re.I)


def letzter_endzustand(prompt: str) -> str:
    """Der letzte 'Final state: …' eines Prompts (ohne 'props unchanged')."""
    text = re.sub(r"<d>.*?</d>", "", prompt or "", flags=re.I | re.S)
    import planer
    letzter = re.split(r"\[Shot\s+\d+\]|"+planer.OHNE_SCHNITT, text, flags=re.I)[-1]
    letzter = re.split(r"\bSoundscape\s*:", letzter, flags=re.I)[0]
    treffer = re.findall(r"\bFinal\s+state\s*[:–-]\s*([^.!?\n\[]+)", letzter, re.I)
    if not treffer:
        return ""
    t = LEER_ENDE.sub("", treffer[-1]).strip(" ;,")
    return t


# v1.27.0: Bildausschnitt am Ende des vorigen Clips -> Fluss-Pruefung (Nah -> Totale ohne Abschnittswechsel = Sprung)
AUSSCHNITT = re.compile(r"\b(extreme close-up|medium close-up|close-up|medium-wide shot|medium wide shot|medium-wide|"
                        r"medium shot|wide shot|long shot|establishing shot|two-shot|full shot)\b", re.I)
AUSSCHNITT_STUFE = {"extreme close-up": 0, "close-up": 1, "medium close-up": 2, "medium shot": 3, "two-shot": 3,
                    "medium-wide shot": 4, "medium wide shot": 4, "medium-wide": 4, "full shot": 4,
                    "wide shot": 5, "long shot": 5, "establishing shot": 5}
MARKE_AUSSCHNITT = "the previous clip ended on a"


def ausschnitt_ende(prompt: str) -> str:
    """Bildausschnitt, auf dem der letzte Shot endet (letzte Nennung, z. B. 'pulls back to a wide shot')."""
    teile = re.split(r"\[Shot \d+\]", prompt or "")
    letzter = re.split(r"Final state:", teile[-1])[0] if teile else ""
    treffer = AUSSCHNITT.findall(letzter)
    return treffer[-1].lower() if treffer else ""


def orte_im_clip(prompt: str, ortsliste) -> set[str]:
    """Welche Orte der Clip nutzt ('Inside the X', sonst Ortsname im Text)."""
    rest = _alten_satz_weg(_start_weg(prompt or ""))
    m = re.search(r"\bInside (?:the )?(\S+?)[.,\s]", rest)
    namen = [n for n in (ortsliste or {})]
    if m:
        gefunden = {n for n in namen if n.lower() == m.group(1).lower()}
        if gefunden:
            return gefunden
    return {n for n in namen if _kommt_vor(n, rest)}


def _start_weg(prompt: str) -> str:
    i = prompt.find(MARKE_START)
    if i < 0:
        return prompt
    e = prompt.find(". ", i)
    return prompt[:i] + (prompt[e + 2:] if e >= 0 else "")


# 2.4.1 Test G: Musikvideo ohne Ortsbild (Nothing Is Impossible, 29.12.2026). Ohne Ortsliste galt jeder Clip als "gleicher
# Ort": Der Hügel begann mit dem Endzustand aus der Straße. Dann entscheidet der Kulissensatz am Anfang des Clips.
_KULISSE_FUELL = set("a an the of in on at with and to from by its their under behind above over beside along through very soft softly "
                     "warm bright cool pale light sunlight sun morning midday afternoon evening late low is are wide small open quiet far across into for".split())


# Reine Kamerasätze vor dem Ort zählen nicht (2.4.1 Test M): "One continuous take without any cut." verdeckte den Ortswechsel.
_NUR_KAMERA = re.compile(r"(?:One|A|This is one) (?:single )?(?:continuous|unbroken|long) (?:take|shot)\b[^.]*\.|(?:[\w-]+ ){1,3}shot\.", re.I)


def kulisse_satz(prompt: str) -> str:
    """Der erste Satz der Handlung, der nur den Ort beschreibt ('A wide green hilltop under … .'), sonst ''."""
    text = re.sub(r"^\s*\[Shot 1\](?: At 00:00\.000,)?\s*", "", _alten_satz_weg(_start_weg(prompt or "")))
    for satz in re.split(r"(?<=[.!?])\s+", text.strip())[:4]:
        if _NUR_KAMERA.fullmatch(satz):
            continue
        return satz if re.match(r"(?:An?|The)\s", satz) and not re.search(r"\b(?:shot|camera)\b", satz, re.I) else ""
    return ""


def kulisse_woerter(prompt: str, namen: list[str]) -> set[str]:
    """Inhaltswörter des Ortssatzes, leer ohne Ortssatz oder wenn eine Figur darin vorkommt."""
    satz = kulisse_satz(prompt)
    if not satz or any(n and _kommt_vor(n, satz) for n in namen):
        return set()
    worte = {w for w in re.findall(r"[a-z]{3,}", satz.lower()) if w not in _KULISSE_FUELL}
    return worte if len(worte) >= 4 else set()


def anderer_ort(vorher: str, jetzt: str, namen: list[str]) -> bool:
    """Beide Clips beschreiben am Anfang eine Kulisse, und die hat fast nichts gemeinsam."""
    a, b = kulisse_woerter(vorher, namen), kulisse_woerter(jetzt, namen)
    return bool(a and b) and len(a & b) / min(len(a), len(b)) < 0.35


def uebergabe_satz(vorher: str, jetzt: str, projekt: dict) -> str:
    """'Opening state (…): <letzter Endzustand des vorigen Clips>. ' – oder '' (anderer Ort, keine Figur, schon da)."""
    ende = letzter_endzustand(vorher)
    figuren_namen = list(steckbriefe(projekt)) or [b.get("label") for b in figuren(projekt) if b.get("label")]
    if not ende or not any(_kommt_vor(n, ende) for n in figuren_namen if n) and not re.search(r"\b(both|they|he|she)\b", ende, re.I):
        return ""
    ol = orte(projekt)
    if ol and orte_im_clip(vorher, ol) != orte_im_clip(jetzt, ol):
        return ""
    if not ol and anderer_ort(vorher, jetzt, figuren_namen):
        return ""
    if not any(_kommt_vor(n, ende) for n in figuren_namen if n):   # "both seated …" -> Namen davor (H3 braucht Namen)
        im_clip = [n for n in figuren_namen if n and _kommt_vor(n, _alten_satz_weg(vorher))]
        if 1 <= len(im_clip) <= 3:
            ende = " and ".join([", ".join(im_clip[:-1]), im_clip[-1]] if len(im_clip) > 1 else im_clip) + ": " + ende
    import buehne
    rahmen = "" if buehne.aktiv(projekt) else ausschnitt_ende(vorher)   # Bühne: H3 zeigte sonst kurz noch das alte Bild (Clip 20, 25.12.2026)
    if rahmen:   # v1.27.0: H3 und die Fluss-Pruefung wissen, wo die Kamera stand
        ende += f"; {MARKE_AUSSCHNITT} {rahmen}"
    return f"{MARKE_START} {ende}. "


def uebergabe_einfuegen(jetzt: str, vorher: str, projekt: dict, nr: int = 0) -> str:
    """Endzustand des vorigen Clips hinter 'Inside the …' (sonst hinter die festen Saetze) in Shot 1 setzen (idempotent)."""
    if projekt.get("beats"):
        return jetzt
    ohne = _start_weg(jetzt or "")
    import bausteine
    if bausteine.eigene_aufstellung(projekt, nr, ohne):   # Test O: der Baustein stellt alle neu auf
        return ohne
    satz = uebergabe_satz(vorher, ohne, projekt)
    if not satz:
        return ohne
    m = re.match(r"\s*\[Shot 1\](?: At 00:00\.000,)?\s*", ohne)
    start = m.end() if m else 0
    for marke in (MARKE, MARKE_ORT, MARKE_NEBEN, MARKE_DINGE):   # hinter die festen Saetze
        i = ohne.find(marke, start)
        if i >= 0:
            e = ohne.find(". ", i)
            start = max(start, e + 2 if e >= 0 else start)
    drinnen = re.match(r"Inside (?:the )?[^.]*\.\s*", ohne[start:])
    if drinnen:
        start += drinnen.end()
    return ohne[:start] + satz + ohne[start:]


MARKE_GESANG = "Lip-sync:"
SINGT = re.compile(r"\b(?:sing|sings|singing|sung|belts?|belting|lip-sync\w*|mouths? the (?:words|lyrics))\b", re.I)
SAENGER_WORT = re.compile(r"\b(?:s[äa]nger\w*|singt|singer|sings|vocal\w*|lead)\b", re.I)


def saenger(projekt: dict) -> list[str]:
    """Wer singt? Eine Figur -> sie; sonst die Figuren, die das Konzept als Saenger beschreibt."""
    namen = [b.get("label") for b in figuren(projekt) if b.get("label")]
    if len(namen) == 1:
        return namen
    konzept = {str(f.get("name")): str(f.get("beschreibung") or "") for f in
               ((projekt.get("konzept") or {}).get("figuren") or []) if isinstance(f, dict)}
    return [n for n in namen if SAENGER_WORT.search(konzept.get(n, ""))]


def gesang_alle(prompts: list[dict], fenster: list[dict], projekt: dict) -> list[int]:
    """v1.27.3: Clips mit gesungenen Zeilen (Whisper-Zeiten), deren Prompt den Saenger nicht singen laesst, bekommen
    'Lip-sync: Michael sings the words heard in this part …' (sonst kein Lippensync, z. B. Einer geht noch Clip 2).
    Rueckgabe: Clip-Nummern mit eingesetztem Satz."""
    if projekt.get("art") == "kurzfilm":
        return []
    import singen
    if singen.rollen(projekt):   # 2.4.1 Test I: Rollen je Figur
        singen.anwenden(prompts, fenster, projekt)
        return []
    if projekt.get("ausschnitt"):
        return []
    import buehne
    if buehne.aktiv(projekt) and projekt.get("stimme_zeiten") is not None:   # Bühne: Singen und Spielen stehen schon sekundengenau im Clip
        return []
    zeilen = [z for z in ((projekt.get("ausrichtung") or {}).get("zeilen") or [])
              if z.get("start") is not None and z.get("sicher", True)]
    wer = saenger(projekt)
    aus = []
    for i, p in enumerate(prompts):
        text = re.sub(re.escape(MARKE_GESANG) + r"[^.]*\.\s*", "", p.get("video_prompt", ""))
        p["video_prompt"] = text
        if not wer or i >= len(fenster) or not zeilen:
            continue
        a, e = float(fenster[i].get("start_seconds") or 0), float(fenster[i].get("end_seconds") or 0)
        gesungen = sum(max(0.0, min(e, float(z.get("ende") or z["start"])) - max(a, float(z["start"]))) for z in zeilen)
        if gesungen < 1.5:
            continue
        handlung = re.sub(r"never holds or sings into a microphone", "", _alten_satz_weg(text))
        if SINGT.search(handlung):
            continue
        satz = f"{MARKE_GESANG} {' and '.join(wer)} {'sing' if len(wer) > 1 else 'sings'} the words heard in this part with clear, accurate mouth movements, also while moving or gesturing. "
        k = text.find("Final state:")
        k = k if k >= 0 else (text.find("[Shot 2]") if "[Shot 2]" in text else len(text))
        p["video_prompt"] = text[:k] + satz + text[k:]
        aus.append(i + 1)
    return aus


MARKE_MOEBEL = "Fixed furniture (identical in every clip):"
# v1.26.3: Sitzmoebel, die in irgendeinem Clip vorkommen, stehen in JEDEM Clip mit diesem Tisch – sonst ist die
# Bank mal da, mal nicht. Anker = das Moebel, zu dem sie gehoeren.
MOEBEL_FEST = [
    ("table", re.compile(r"\bbench(?:es)?\b", re.I), "the long dark wooden table always has one long wooden bench along its back side, present even when empty"),
    ("table", re.compile(r"\bstanding table\b", re.I),   # v1.28.0: Form fest (Einer geht noch: rund vs. lang)
     "the standing table is one round high wooden table on a single central post, the same table in every shot"),
    ("table", re.compile(r"\bchairs?\b[^.;]{0,60}\btable\b|\btable\b[^.;]{0,60}\bchairs?\b", re.I), "the long dark wooden table always has wooden chairs along it, present even when empty"),
]


TISCH_FORM = re.compile(r"\b(?:an?|the|one|single)\s+(?:[\w-]+,?\s+){0,3}(?:small|round|square|rectangular|oval|long|low|kitchen|dining)\s+(?:[\w-]+\s+){0,4}table\b", re.I)


def _moebel_weg(prompt: str) -> str:
    return re.sub(re.escape(MARKE_MOEBEL) + r"[^.]*\.\s*", "", prompt or "")


def moebel_alle(prompts: list[dict], projekt: dict) -> list[str]:
    """Feste Sitzmoebel in alle Clips setzen, deren Ort den Anker (Tisch) hat. Rueckgabe: eingesetzte Saetze."""
    ortsliste = orte(projekt)
    texte = [_moebel_weg(p.get("video_prompt", "")) for p in prompts]
    # Stehen Tisch und Stühle schon im Ortsplan, ist alles gesagt. Ein "long dark wooden table" wäre dann ein zweiter Tisch.
    fest = "; ".join([*ortsliste.values(), *(f"{e.get('ding', '')} {e.get('lage', '')}" for e in projekt.get("ortsplan") or [] if isinstance(e, dict))])
    # Test K: „a small rectangular light oak table“ ist schon beschrieben. Der lange dunkle Tisch wäre ein zweiter (Nothing Is Impossible, Küche).
    if not fest and any(TISCH_FORM.search(t) for t in texte):
        for p, t in zip(prompts, texte):
            p["video_prompt"] = t
        return []
    eigener = re.search(r"\btables?\b", fest, re.I)
    saetze = [satz.replace("the long dark wooden table", "the table") if eigener else satz for anker, muster, satz in MOEBEL_FEST
              if any(muster.search(t) for t in texte) and not muster.search(fest)]
    if not saetze:
        for p, t in zip(prompts, texte):
            p["video_prompt"] = t
        return []
    satz = MARKE_MOEBEL + " " + "; ".join(saetze) + ". "
    for p, t in zip(prompts, texte):
        clip_orte = orte_im_clip(t, ortsliste)
        hat_tisch = any(re.search(r"\btables?\b", ortsliste.get(o, ""), re.I) for o in clip_orte) \
            or (not clip_orte and re.search(r"\btables?\b", t, re.I))
        if hat_tisch:
            m = re.search(r"\bInside (?:the )?\S+?[.,]?\s", t)
            if m:   # direkt nach 'Inside the X.' – vor Uebergabe und Requisiten
                e = t.find(". ", m.start())
                pos = e + 2 if e >= 0 else m.end()
            else:
                k = t.find("[Shot 2]")
                pos = k if k >= 0 else len(t)
            t = t[:pos] + satz + t[pos:]
        p["video_prompt"] = t
    return saetze


def uebergaben_alle(prompts: list[dict], projekt: dict) -> int:
    """Fuer alle Clips ab 2 die Haltungs-Uebergabe setzen. Rueckgabe: Anzahl Clips mit Uebergabe."""
    n = 0
    for i in range(1, len(prompts)):
        neu = uebergabe_einfuegen(prompts[i].get("video_prompt", ""), prompts[i - 1].get("video_prompt", ""), projekt, i + 1)
        prompts[i]["video_prompt"] = neu
        n += MARKE_START in neu
    if prompts:
        prompts[0]["video_prompt"] = _start_weg(prompts[0].get("video_prompt", ""))
    return n


# --- Feste Gegenstaende (v1.29.0) ---------------------------------------------------------------------------
# Problem (Einer geht noch, 13.12.2026): Die Weihnachtsmann-Statue stand mal links, mal rechts der Bude und hob mal
# die Arme – die Lage stand nur in Clip 1 ("at the stall's right front corner"), sonst "at its corner", eine Haltung
# nirgends. In Clip 5 stand sie im selben Shot zweimal im Text (Startzustand + volle Beschreibung) -> zwei Statuen.
# Loesung wie beim Ort: ein fester Satz mit Aussehen, Lage und Haltung, wortgleich in jedem Clip, der den Gegenstand
# nennt; im Handlungstext steht danach nur noch der kurze Name.

MARKE_DINGE = "Fixed objects (identical in every clip):"
DING_WORT = re.compile(r"\b(statue|figure|sculpture|snowman|mannequin|scarecrow|fountain|christmas tree|tree)\b", re.I)
HALTUNG_STANDARD = {
    "statue": "facing the camera, both carved arms resting straight down at its sides, the pose never changes",
    "figure": "facing the camera, both arms resting straight down at its sides, the pose never changes",
    "sculpture": "facing the camera, the pose never changes",
    "mannequin": "facing the camera, both arms resting straight down at its sides, the pose never changes",
    "scarecrow": "facing the camera, both arms stretched out to the sides, the pose never changes",
    "snowman": "facing the camera",
}
LAGE_VAGE = re.compile(r"\s*,?\s*\b(?:stands? |is |sits? )?(?:at its (?:corner|side|edge|base)|at the corner|in the corner|"
                       r"nearby|close by|next to it|beside it|somewhere(?: [\w-]+){0,3})\b", re.I)


def _start_text(prompt: str) -> str:
    i = (prompt or "").find(MARKE_START)
    return prompt[i:prompt.find(". ", i) + 1] if i >= 0 else ""


def _dinge_weg(prompt: str) -> str:
    return re.sub(re.escape(MARKE_DINGE) + r"[^.]*\.\s*", "", prompt or "")


def gegenstaende(projekt: dict) -> list[dict]:
    """[{name, aussehen, lage, haltung, bild}] – nur Eintraege mit Name und Aussehen."""
    aus = []
    for g in projekt.get("gegenstaende") or []:
        if not isinstance(g, dict):
            continue
        name = planer.eine_zeile(g.get("name")).strip()
        aussehen = planer.eine_zeile(g.get("aussehen")).strip().rstrip(".")
        if name and aussehen:
            if projekt.get("beats"):
                import kurzregie
                if kurzregie.bewegt(name, projekt):
                    # wird im Drehbuch genommen oder getauscht, also kein fester Gegenstand.
                    if kurzregie.gehalten(name, projekt) and not g.get("vorschlag"):   # Test Z9: das selbst eingetragene Aussehen bleibt, Platz und „never moves“ nicht
                        aus.append({"name": name, "aussehen": aussehen, "lage": "", "haltung": "", "bild": str(g.get("bild") or ""), "beweglich": True})
                    continue
            aus.append({"name": name, "aussehen": aussehen, "lage": planer.eine_zeile(g.get("lage")).strip().rstrip("."),
                        "haltung": planer.eine_zeile(g.get("haltung")).strip().rstrip("."), "bild": str(g.get("bild") or ""),
                        **({"beweglich": True} if not g.get("lage") and name.lower().split()[-1] in INSTRUMENTE_TRAGBAR else {})})
    return aus


def _kern(text: str) -> str:
    """Beschreibung ohne fuehrendes 'a single' / 'the' / 'one'."""
    return re.sub(r"^(?:(?:a|an|the|one)\s+)?(?:single\s+)?", "", (text or "").strip(), flags=re.I)


def ding_hauptwort(g: dict) -> str:
    m = list(DING_WORT.finditer(g.get("name", ""))) or list(DING_WORT.finditer(g.get("aussehen", "")))
    if m:
        return m[-1].group(1).lower()
    worte = re.findall(r"[A-Za-z][\w'-]*", g.get("name", ""))   # v1.30.2: beliebiger Gegenstand -> letztes Wort des Namens
    return worte[-1].lower() if worte and worte[-1].lower() != "the" else ""


def _ding_kommt_vor(g: dict, text: str, alle: list[dict]) -> bool:
    if _kommt_vor(g["name"], text) or _kern(g["aussehen"]).lower() in (text or "").lower():
        return True
    wort = ding_hauptwort(g)   # "the Santa statue" findet auch "the wooden statue", wenn es nur eine Statue gibt
    return bool(wort) and sum(ding_hauptwort(x) == wort for x in alle) == 1 and \
        bool(re.search(rf"\b{re.escape(wort)}\b", text or "", re.I))


def dinge_kuerzen(prompt: str, liste: list[dict]) -> str:
    """Volle Beschreibung im Handlungstext -> kurzer Name; vage Lage ("at its corner") dahinter weg (Lage steht fest)."""
    for g in liste:
        kern = _kern(g["aussehen"])
        if len(kern) > 25:
            muster = r"\b(?:(?:a|an|the|one)\s+)?(?:single\s+)?" + r"\s+".join(map(re.escape, kern.split()))
            prompt = re.sub(muster, g["name"], prompt, flags=re.I)
        if g.get("lage"):
            prompt = re.sub(rf"({re.escape(g['name'])}){LAGE_VAGE.pattern}", r"\1", prompt, flags=re.I)
    return prompt


def dinge_satz(prompt: str, liste: list[dict], alle=False) -> str:
    """'Fixed objects (identical in every clip): the Santa statue = …; it stands …, facing …; it never moves … .'"""
    teile = []
    for g in liste:
        if not alle and not _ding_kommt_vor(g, prompt, liste):
            continue
        t = f"{g['name']} = {_satzteile(g['aussehen'])}"
        lage = re.sub(r"^(?:it\s+)?", "", g.get("lage") or "", flags=re.I)
        haltung = g.get("haltung") or HALTUNG_STANDARD.get(ding_hauptwort(g), "")
        if lage:
            verb = re.match(r"(?:stands?|is|sits?|hangs?|lies)\b", lage)
            t += "; it " + (lage if verb else "stands " + lage)
        if haltung:
            t += f", {haltung}"
        if g.get("beweglich"):
            teile.append(t + "; it exists exactly once in the whole scene")
            continue
        t += "; it never moves and exists exactly once in the whole scene"
        # "bar stools" und "tables": eine Mehrzahl gibt es nicht "genau einmal"
        if re.search(r"(?:[^s'u]s|ches|shes|xes)$", g["name"].strip(), re.I) and not re.search(r"\b(?:canvas|christmas|gas|glass|chaos|atlas)$", g["name"].strip(), re.I):
            t = re.sub(r"; it stands? ", "; they stand ", t).replace("; it ", "; they ").replace("they never moves and exists exactly once in the whole scene", "they never move")
        teile.append(t)
    return (MARKE_DINGE + " " + "; ".join(teile) + ". ") if teile else ""


# v1.30.2: jeder Gegenstand, den die Prompts mit "a single …" beschreiben – nicht mehr nur Statuen/Baeume
VORSCHLAG = re.compile(r"\b(?:a|the) single ((?:(?!\bsingle\b)[^.;]){3,420}?)(?=\s+(?:stands?|is|are|was|were|sits?|hangs?|lies|leans?|rests?|remains?|stays?|"
                       r"glows?|flickers?|shines?|sparkles?|turns?|rotates?|burns?|"
                       r"at (?:its|the)|on the (?:cobblestones|floor|ground))\b|;|\.\s|$)", re.I)
LAGE_SATZ = re.compile(r"\s+((?:stands? |hangs? |sits? |lies |leans? )?(?:on the [\w ]{3,30}? )?(?:at|in front of|beside|next to|on|"
                       r"against|to the (?:left|right) of) (?:the|its) [\w' -]{3,60})", re.I)
FIGURWORTE = {"statue", "figure", "sculpture", "snowman", "mannequin", "scarecrow"}
# 2.4.1 Test O: umgehängte Instrumente bewegen sich mit („it never moves“ stand im Pop-Rock-Test bei beiden Gitarren)
INSTRUMENTE_TRAGBAR = {"guitar", "bass", "violin", "fiddle", "ukulele", "banjo", "mandolin", "saxophone", "trumpet", "trombone", "flute",
                       "accordion", "tambourine", "harmonica", "drumstick", "drumsticks"}
# wandern mit der Person mit (Hand, Kleidung) oder sind Personen/Teile -> kein fester Gegenstand
NICHT_FEST = {"mug", "cup", "glass", "bottle", "phone", "smartphone", "microphone", "mic", "drink", "beer", "pint", "can",
              "cigarette", "ring", "necklace", "earring", "cap", "scarf", "jacket", "coat", "hoodie", "bag", "letter",
              "photo", "card", "flower", "rose", "candle", "tear", "shot", "take", "word", "line", "beat", "moment", "step",
              "man", "woman", "boy", "girl", "person", "guest", "friend", "dancer", "child", "dog", "cat", "bird", "table",
              "light", "spotlight", "ray", "beam", "snowflake", "flake", "spark", "note", "kiss", "hand", "arm", "eye", "smile"}
ADJ_WEG = {"single", "small", "large", "big", "tall", "old", "new", "decorated", "red", "white", "black", "blue", "green",
           "golden", "gold", "silver", "brown", "grey", "gray", "wooden", "metal", "glass", "life-size", "carved", "painted",
           "shiny", "bright", "dark", "warm", "lit", "glowing", "pink", "yellow", "orange", "purple", "vintage"}


def _kopf(besch: str) -> tuple[str, str]:
    """('small decorated fir tree with golden baubles' ) -> (Kopfwort 'tree', Kurzname 'fir tree')."""
    vorn = re.split(r"\s+(?:with|on|in|at|of|from|that|which|whose|under|behind|beside|near|and|is|are|was|were|stands?|"
                    r"glows?|flickers?|shines?|sits?|hangs?|lies|leans?|rests?|remains?|stays?)\b|,", besch, maxsplit=1)[0]
    worte = [w for w in re.findall(r"[A-Za-z][\w'-]*", vorn)]
    if not worte:
        return "", ""
    kopf = worte[-1].lower()
    eigen = [w for w in worte[:-1] if w[0].isupper()]
    if eigen:                        # "Santa Claus statue" -> "Santa statue"
        return kopf, f"{eigen[0]} {kopf}"
    davor = [w for w in worte[:-1] if w.lower() not in ADJ_WEG]
    return kopf, (f"{davor[-1]} {kopf}" if davor else kopf)


def gegenstaende_vorschlagen(prompts: list[dict]) -> list[dict]:
    """Feste Gegenstaende aus den Prompts ('a single …', in mind. 2 Clips oder mit genauer Lage): haeufigste
    Beschreibung, erste genaue Lage, Standard-Haltung bei Figuren. Nur Vorschlag."""
    funde: dict[str, dict] = {}
    for nr, p in enumerate(prompts, start=1):
        text = _alten_satz_weg(p.get("video_prompt", "") if isinstance(p, dict) else str(p))
        for m in VORSCHLAG.finditer(text):
            besch = m.group(1).strip(" ,")
            kopf, kurz = _kopf(besch)
            if kopf == "kit" and re.search(r"\bdrum kit\b", besch, re.I):
                continue   # Test P: Der Baustein beschreibt es mit der Spielerin zusammen, der ganze Halbsatz wurde sonst zum Aussehen
            if not kopf or kopf in INSTRUMENTE_TRAGBAR or kopf in NICHT_FEST or kopf.rstrip("s") in NICHT_FEST or len(kopf) < 3:
                continue
            if re.search(rf"\b(?:holds?|holding|raises?|lifts?|carries|carrying|grabs?|in (?:his|her|their) (?:right |left )?hands?)\b"
                         rf"[^.;]{{0,60}}\b{re.escape(kopf)}\b", text, re.I):
                continue   # Requisit in der Hand wandert mit
            if kopf not in FIGURWORTE:   # v1.30.1: "… baubles on its counter and the Santa statue" abschneiden
                besch = re.split(r"\s+(?:and|on its|on the|at its|at the|in front of|beside|next to)\s+(?=(?:the|a|its)\b)", besch)[0]
            f = funde.setdefault(kurz.lower(), {"kurz": kurz, "kopf": kopf, "lage": "", "zaehler": {}, "clips": set()})
            f["clips"].add(nr)
            f["zaehler"][besch] = f["zaehler"].get(besch, 0) + 1
            l = LAGE_SATZ.match(text[m.end():])
            if l and not f["lage"] and re.search(r"\b(left|right|front|back|corner|end|centre|center|wall)\b", l.group(1), re.I):
                f["lage"] = re.sub(r"\bits\b", "the", l.group(1).strip())   # "its counter" ist im festen Satz mehrdeutig
    aus = []
    for f in funde.values():
        if len(f["clips"]) < 2 and not f["lage"]:
            continue
        aussehen = max(f["zaehler"], key=lambda b: (f["zaehler"][b], len(b)))   # haeufigste, bei Gleichstand laengere
        aus.append({"name": "the " + f["kurz"], "aussehen": "a single " + aussehen, "lage": f["lage"],
                    "haltung": HALTUNG_STANDARD.get(f["kopf"], ""), "bild": "", "vorschlag": True})
    return aus[:8]


def gegenstand_bild_prompt(g: dict) -> str:
    """Prompt fuer ein Referenzbild des Gegenstands (freigestellt, frontal, neutral)."""
    haltung = g.get("haltung") or HALTUNG_STANDARD.get(ding_hauptwort(g), "")
    return (f"Product-style reference photo of {_kern(g['aussehen']) and 'a ' + _kern(g['aussehen'])}"
            + (f", {haltung}" if haltung else "")
            + ". Full view from the front, centered, the whole object visible from top to bottom, plain light grey "
              "studio background, soft even light, sharp detail, no people, no text, no watermark.")


# --- Fester Ortsplan (v1.30.0) --------------------------------------------------------------------------------
# Problem (Einer geht noch, 13.12.2026, 2. Render): Das Karussell stand in 10 von 23 Clips auf der falschen Seite, mal
# ein, mal zwei Tannenbaeume. Das Ortsbild zeigt Karussell links, Bude Mitte, grossen Baum rechts – die Prompts sagten
# teils "carousel in the right background", meist gar nichts. Loesung: ein fester Plan, wo jedes feste Element im
# Bild steht, wortgleich in jedem Clip; widersprechende Seitenangaben im Handlungstext werden angeglichen.

PLAN_SATZ = "fixed layout seen from the front"
GENERISCH = {"tree", "table", "lights", "house", "houses", "lantern", "bench", "booth", "stand"}


def ortsplan(projekt: dict) -> list[dict]:
    """[{ding, lage}] – nur Eintraege mit beidem, Englisch."""
    aus = []
    for e in projekt.get("ortsplan") or []:
        if isinstance(e, dict):
            d, l = planer.eine_zeile(e.get("ding")).strip(), planer.eine_zeile(e.get("lage")).strip().rstrip(".")
            d = re.sub(r"(?i)\bbushe\b", "bush", d)   # Tippfehler aus der Übersetzung
            if d and l and not ist_deutsch(d + " " + l):
                aus.append({"ding": d if re.match(r"(?i)the\b", d) else "the " + d, "lage": l})
    return aus


def plan_schluessel(ding: str) -> str:
    """'the tall Christmas tree' -> 'christmas tree'; 'the old-fashioned carousel' -> 'carousel'."""
    worte = re.sub(r"(?i)^the\s+", "", ding).lower().split()
    if not worte:
        return ""
    if worte[-1] in GENERISCH and len(worte) > 1:
        return " ".join(worte[-2:])
    return worte[-1]


def plan_text(plan: list[dict]) -> str:
    if not plan:
        return ""
    return (PLAN_SATZ + ": " + ", ".join(f"{e['ding']} {e['lage']}" for e in plan)
            + "; each of these exists exactly once and keeps its place in every shot, also when the camera moves or turns")


def _seite(lage: str) -> str:
    m = re.search(r"\b(left|right)\b", lage or "", re.I)
    if m:
        return m.group(1).lower()
    return "center" if re.search(r"\b(center|centre|middle)\b", lage or "", re.I) else ""


SEITE_IM_TEXT = re.compile(r"\b(?:(?:on|to|at|in) the (left|right)(?! (?:hand|end|arm|corner|front|of (?:the )?(?:counter|table|stall|"
                           r"his|her)))|(left|right)(?:-hand)? (?:background|foreground|side|edge|half))\b", re.I)


# Seite gehoert zu einem anderen Ding, wenn dazwischen ein weiteres Hauptwort/eine Figur steht
ANDERES_DING = re.compile(r"\b(?:stall|table|tree|statue|carousel|counter|camera|lantern|mug|[A-Z][a-z]+)\b")


def seiten_konflikte(prompt: str, plan: list[dict]) -> list[tuple[str, str, str]]:
    """[(Teilsatz, Element, richtige Seite)] – Handlungstext nennt fuer ein Plan-Element die andere Seite."""
    aus = []
    text = _alten_satz_weg(prompt or "")
    for teil in re.split(r"[.;]|,(?=\s+(?:the|and|while|as)\b)", text):
        for e in plan:
            soll = _seite(e["lage"])
            schl = plan_schluessel(e["ding"])
            if soll not in ("left", "right") or not schl or not re.search(rf"\b{re.escape(schl)}\b", teil, re.I):
                continue
            # die Seite muss zum Element gehoeren: hoechstens 60 Zeichen nach dem Element, ohne anderes Hauptwort dazwischen
            m = re.search(rf"\b{re.escape(schl)}\b(?!'s)(.{{0,60}})", teil, re.I)
            s = SEITE_IM_TEXT.search(m.group(1)) if m else None
            if s and (s.group(1) or s.group(2)).lower() != soll and not ANDERES_DING.search(m.group(1)[:s.start()]):
                aus.append((teil.strip(), e["ding"], soll))
    return aus


def seiten_angleichen(prompt: str, plan: list[dict]) -> tuple[str, int]:
    """Widersprechende Seite im Handlungstext auf die Seite aus dem Ortsplan setzen. Rueckgabe (Prompt, Anzahl)."""
    n = 0
    for _ in range(12):   # nach jeder Aenderung neu suchen (zwei Konflikte im selben Teilsatz)
        k = seiten_konflikte(prompt, plan)
        if not k:
            break
        teil, ding, soll = k[0]
        schl = plan_schluessel(ding)
        m = re.search(rf"\b{re.escape(schl)}\b(?!'s)(.{{0,60}})", teil, re.I)
        falsch = "right" if soll == "left" else "left"
        stueck = m.group(0)
        neu_stueck = re.sub(rf"\b{falsch}\b", soll, stueck, count=1, flags=re.I)
        neu_teil = teil.replace(stueck, neu_stueck, 1)
        if neu_teil == teil or teil not in prompt:
            break
        prompt = prompt.replace(teil, neu_teil, 1)
        n += 1
    return prompt, n


def seiten_uneinheitlich(prompts: list, schluessel: list[str]) -> dict[str, dict[str, list[int]]]:
    """Ohne Ortsplan: {element: {'left': [Clips], 'right': [Clips]}} fuer Elemente, die mal links, mal rechts stehen."""
    aus = {}
    for schl in schluessel:
        seiten: dict[str, list[int]] = {}
        for i, p in enumerate(prompts, start=1):
            text = _alten_satz_weg(p.get("video_prompt", "") if isinstance(p, dict) else str(p))
            for m in re.finditer(rf"\b{re.escape(schl)}\b(?!'s)(.{{0,60}})", text, re.I):
                s = SEITE_IM_TEXT.search(m.group(1))
                if s and not ANDERES_DING.search(m.group(1)[:s.start()]):
                    seiten.setdefault((s.group(1) or s.group(2)).lower(), []).append(i)
        if len(seiten) > 1:
            aus[schl] = {k: sorted(set(v)) for k, v in seiten.items()}
    return aus


ORTSPLAN_REGELN = (
    "List the large FIXED elements of this location as seen in the image (buildings or stalls, rides, trees, fountains, "
    "statues, stages, bars – no people, no small props), each with its exact place in the frame as seen from the front: "
    "'in the left background', 'in the center', 'in the right foreground', 'at the stall's right front corner'. "
    "Use short English names with 'the' ('the carousel', 'the tall Christmas tree'). Max 8 elements, from left to right."
)


def ortsplan_aus_bild(ollama_bild, pfad: str, name: str = "") -> dict:
    """Bildmodell (Ollama) liest den Ortsplan aus dem Ortsbild. Rueckgabe {plan:[{ding,lage}], modell}."""
    from ollama_client import OllamaFehler
    p, b64 = _bild_laden(pfad)
    info = ollama_bild.modell_info()
    if not info["installiert"]:
        raise OllamaFehler(f"Das Bildmodell „{ollama_bild.modell}“ ist in Ollama nicht installiert. Bitte in der "
                           f"Eingabeaufforderung: ollama pull {ollama_bild.modell} – oder in den Einstellungen "
                           f"ein anderes Bildmodell eintragen.")
    if info["sehen"] is False:
        raise OllamaFehler(f"„{ollama_bild.modell}“ kann keine Bilder sehen. Bitte in den Einstellungen ein "
                           f"Bildmodell eintragen, z. B. qwen3-vl:8b-instruct.")
    try:
        d = ollama_bild.bild_json_chat(ORTSPLAN_REGELN, f"Location: {name}\nList the fixed layout of the image.", [b64],
                                       {"type": "object", "properties": {"plan": {"type": "array", "maxItems": 8, "items": {
                                           "type": "object", "properties": {"ding": {"type": "string"}, "lage": {"type": "string"}},
                                           "required": ["ding", "lage"]}}}, "required": ["plan"]})
    finally:
        try:
            ollama_bild.entladen()
        except Exception:
            pass
    plan = ortsplan({"ortsplan": d.get("plan") or []})[:8]
    if not plan:
        raise OllamaFehler("Das Bildmodell hat keinen Ortsplan geliefert – bitte noch einmal versuchen.")
    return {"plan": plan, "modell": ollama_bild.modell, "bild": p.name}


def ortsplan_auftrag(ziel_name: str, pfad: str, name: str = "", art: str = "musikvideo") -> str:
    """Kopier-Auftrag fuer Claude/Gemini (Englisch; das Bild haengt der Nutzer an)."""
    return (f"Hello {ziel_name}! Attached is the reference image “{Path(pfad or '').name}” of a location (“{name}”). "
            f"Project type: {projektart_en(art)} (video model MiniMax H3). Every clip is rendered on its own, so the video model needs a fixed "
            "plan of where each element stands.\n\n=== TASK ===\n" + ORTSPLAN_REGELN
            + '\n\n=== RESPONSE FORMAT (JSON only) ===\n```json\n{"plan": [{"ding": "the carousel", "lage": "in the left background"}]}\n```')


# --- Requisiten der Nebenfiguren (v1.30.0) -----------------------------------------------------------------
# Gaeste tranken nichts mit (Einer geht noch). Requisiten stehen im Aussehen der Nebenfigur ("each holding a plain brown
# ceramic mug of mulled wine"); sie duerfen dem Einzelstueck der Hauptfigur ("a single red ceramic mug with a white star
# pattern") nicht aehneln, sonst vertauscht H3 sie.
REQUISIT = re.compile(r"\b(mugs?|cups?|glass(?:es)?|bottles?|microphones?|guitars?|phones?|smartphones?|lanterns?|candles?|umbrellas?)\b", re.I)
FARBEN = r"red|white|black|blue|green|yellow|gold(?:en)?|silver|brown|grey|gray|pink|purple|orange|star|striped|dotted"


def requisit_verwechslung(prompt: str, neben: dict[str, str]) -> str:
    """Hauptrequisit 'a single red … mug' und Gruppen-Requisit 'red mugs' mit gleicher Farbe/Muster -> Fundstelle."""
    haupt = re.search(r"\b(?:a|the) single ((?:[\w-]+ ){0,6}?)(" + REQUISIT.pattern[3:-3] + r")\b", prompt or "", re.I)
    if not haupt:
        return ""
    wort = haupt.group(2).lower().rstrip("s")
    merkmale = set(re.findall(FARBEN, haupt.group(1).lower()))
    for text in neben.values():
        for m in re.finditer(rf"((?:[\w-]+ ){{0,5}}){wort}(?:e?s)?\b", text or "", re.I):
            if merkmale & set(re.findall(FARBEN, m.group(1).lower())) or not re.findall(FARBEN, m.group(1).lower()):
                return m.group(0).strip()[:60]
    return ""
