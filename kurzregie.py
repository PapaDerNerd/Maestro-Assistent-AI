"""Handlungsliste ohne Handarbeit (Easy-Modus).

Das Drehbuch bestimmt, WAS passiert: Der Assistent zerlegt jede Szene selbst in Teilsätze. So kann keine Handlung
verloren gehen, und Szene sowie Reihenfolge müssen nicht geraten werden. Die KI übersetzt nur noch je Szene in kurze
englische Bewegungen und ordnet sie ein. Ein Aufruf je Szene, Nachfragen nur für fehlerhafte Zeilen."""
import hashlib
import re

import bewegung
import drehbuch
import handlung
import prompt_sprache
import regieliste
import steckbrief

# Teilsatz beginnt mit einem Verb ("wühlt in …") – ohne Wortartenerkennung an Endung und Ausnahmen erkannt.
KEIN_VERB = set("nicht mit dort jetzt selbst fast fest weit laut seit sonst leicht sanft bereits zuletzt erst bunt alt kalt "
                "nackt rechts gut echt direkt schlecht spät breit bereit tot rot mitsamt samt somit damit womit "
                "ernst with without that what out it but not left right about front shut".split())
VERB = r"(?:\w{2,}(?:t|st)|\w{3,}s)"
SCHEITERN = re.compile(r"\b(?:klappt|funktioniert|gelingt|geht|schafft|works?|succeeds?)\b[^.!?]*\b(?:nicht|not)\b|"
                       r"\b(?:nicht|not|n't)\b[^.!?]*\b(?:klappt|funktioniert|gelingt|geht|schafft|work|succeed)|"
                       r"\b(?:misslingt|scheitert|vergeblich|fails?)\b", re.I)
RUHE = re.compile(r"\b(?:steht|stehen|sitzt|sitzen|liegt|liegen|ist|sind|wartet|warten|befinde\w+|stands?|sits?|lies|is|are|waits?)\b", re.I)
KAMERA = re.compile(r"\b(?:kamera|totale|nahaufnahme|schwenk\w*|zoom\w*|schnitt|camera|wide shot|close-up)\b", re.I)

# Kamerafahrten aus dem Drehbuch. "camera" selbst ist in Handlungszeilen gesperrt, daher "the view".
FAHRT = ((re.compile(r"\b(?:fährt|zoomt|geht|pulls|zooms|moves)\b.*\b(?:zurück|heraus|raus|weg|back|out)\b", re.I),
          "The view pulls back smoothly to a wide shot of the whole scene"),
         (re.compile(r"\b(?:fährt|zoomt|geht|pushes|zooms|moves)\b.*\b(?:heran|ran|näher|hinein|rein|in|closer)\b", re.I),
          "The view moves smoothly closer"),
         (re.compile(r"\b(?:schwenkt|fährt|pans|tilts|moves)\b.*\b(?:oben|hoch|up)\b", re.I), "The view tilts smoothly upward"),
         (re.compile(r"\b(?:schwenkt|fährt|pans|tilts|moves)\b.*\b(?:unten|runter|down)\b", re.I), "The view tilts smoothly downward"))
# Eine benannte Figur außerhalb der Besetzung steht schon da: "Joker steht oben auf einem Metallsteg".
STEHT = re.compile(r"\b(?:steht|sitzt|wartet|hockt|lehnt|kniet|lauert|stands|sits|waits|crouches|leans|kneels)\b", re.I)
WEG = re.compile(r"\b(?:floats|flies|rises|walks|runs|steps|climbs|jumps|leaves|disappears|vanishes|swings|glides|rides|drives|hovers|"
                 r"moves|goes)\b[^.]*\b(?:out of (?:the )?(?:frame|picture|image|shot|view|scene)|off[- ]?screen)\b", re.I)

BEWEGT = re.compile(r"\b(?:nimmt|hebt|holt|zieht|wirft|reicht|gibt|übergibt|klaut|schnappt|tauscht|austauscht|trägt|"
                    r"takes?|lifts?|pulls?|throws?|hands|gives?|passes|steals?|grabs?|swaps?|carries|drops?)\b", re.I)
ARTIKEL = re.compile(r"(?:der|die|das|ein|eine|einer|sein|seine|ihr|ihre|er|sie|es|the|an?|his|her|he|she|it|they)\b", re.I)

SYSTEM = """You prepare physical actions for a video model. Input: one scene, its cast and numbered German or English clauses.
Answer in English only. Return one entry per clause number, in order, with
actions: the visible physical actions of this clause as short English present-tense sentences. Usually one, split only
 if the clause contains several movements. Every sentence is complete: named character + verb + body part or object.
 Keep the subject of the clause. Replace pronouns by the character name. Translate literally, never invent, soften or repeat actions of other clauses.
 If the clause only names a place or describes someone standing or sitting, return [].
 If something fails, show the visible failure (e.g. "Tom's hand stays closed"), not the word failure.
type: attempt, failure, reaction, search, discovery, transfer, swap, payoff, effect, arrival, rescue, exit or action.
 transfer = an object goes to another character. swap = a character replaces a part, garment or object of their own.
result: only for swap, arrival, rescue or exit: one short positive English sentence that describes what stays visibly
 different afterwards (e.g. "Tom wears the new hat"). Otherwise an empty string.
Never write spoken words, quotes, camera directions or sounds."""

TYPEN = ("action", "attempt", "failure", "reaction", "search", "discovery", "transfer", "swap", "payoff", "effect",
         "arrival", "rescue", "exit")


def _mehrere(text, namen):
    """Satz mit mehreren Figuren als Subjekt: 'Tom und Mia sitzen …'"""
    return bool(re.match(r"(?:beide|die beiden|both|they)\b", text, re.I) or
                any(re.match(re.escape(drehbuch.kurzname(n)) + r"(?: [A-ZÄÖÜ][\w-]+)*(?:, [A-ZÄÖÜ][\w-]+)* (?:und|and) [A-ZÄÖÜ]", text, re.I)
                    for n in namen if n))


def _plural(wort):
    return re.fullmatch(r"[a-zäöü]{2,}(?:en|ern|eln)", wort.strip(",.;:")) is not None


def _verb(wort):
    w = wort.strip(",.;:–-").casefold()
    return bool(w) and wort[:1].islower() and (w in ("wird", "werden") or re.fullmatch(VERB, w) is not None and w not in KEIN_VERB)


def teilsaetze(text, namen=()):
    """'Tom schaut hin, wühlt in der Tasche und lacht.' -> drei Teilsätze. Reine Aufzählungen bleiben zusammen."""
    aus = []
    personen = [n for n in namen if n]
    saetze = []
    for satz in re.split(r"(?<=[.!?;])\s+|\n+", (text or "").strip()):
        # "Alte Bibliothek, Tom und Mia tanzen": Der Ort gehört nicht zur Handlung des Paars
        wer = "|".join(re.escape(n) for n in personen)
        m = re.match(rf"([^,.;]{{3,80}}),\s+(?=(?:{wer})\s+(?:und|and)\s+(?:{wer})\s)", satz) if len(personen) > 1 else None
        saetze += [m[1], satz[m.end():]] if m and not any(_verb(w) or w in personen for w in m[1].split()[1:]) and m[1] not in personen else [satz]
    for satz in saetze:
        satz = satz.strip(" .;")
        if not satz:
            continue
        stuecke = re.split(r"(\s*,\s*(?:und|and|dann|then|aber|but|doch)?\s*|\s+[–—-]\s+|\s+(?:und dann|und|and then|and)\s+)", satz)
        teile, mehrere = [stuecke[0]], _mehrere(satz, personen)
        for trenner, stueck in zip(stuecke[1::2], stuecke[2::2]):
            woerter = stueck.split()
            erstes = woerter[0] if woerter else ""
            name = next((n for n in personen if re.match(re.escape(drehbuch.kurzname(n)) + r"\b", stueck, re.I)), "")
            neu = (_verb(erstes) or (_mehrere(stueck, personen) and any(_plural(w) for w in woerter[1:5])) or (mehrere and _plural(erstes)) or bool(SCHEITERN.search(stueck))
                   or bool((name or ARTIKEL.match(stueck)) and any(_verb(w) for w in woerter[1:4])))
            if neu and stueck.strip():
                teile.append(stueck)
            else:
                teile[-1] += trenner + stueck
        aus.extend(t.strip(" ,.;") for t in teile if t.strip(" ,.;"))
    return aus


UMSTAND = re.compile(r"(?:dann|danach|plötzlich|jetzt|nun|dort|hier|da|dabei|dazu|zuerst|zuletzt|schließlich|endlich|anschließend|"
                     r"daraufhin|langsam|schnell|sofort|then|suddenly|now|there|here|finally|slowly|quickly)$", re.I)


def mit_subjekt(teile, namen):
    """[(Teilsatz mit ausgeschriebenem Subjekt, Figur oder "")] – 'wühlt in der Tasche' -> 'Tom wühlt in der Tasche'."""
    aus, wer, person = [], "", ""
    paar = [n for n in namen if n]
    for teil in teile:
        if len(paar) == 2:   # "die beiden" sagt der KI und dem Videomodell nicht, wer gemeint ist
            teil = re.sub(r"^(?:die beiden|beide|both of them|both)\b", f"{paar[0]} und {paar[1]}", teil, flags=re.I)
        woerter = teil.split()
        if _mehrere(teil, namen):
            i = next((k for k, w in enumerate(woerter) if k and _plural(w)), 0)
            wer = " ".join(woerter[:i])
            aus.append((teil, ""))
            continue
        if wer and _plural(woerter[0]) and _mehrere(wer + " X", namen):
            aus.append((wer + " " + teil, ""))
            continue
        figur = next((n for n in namen if n and re.match(re.escape(drehbuch.kurzname(n)) + r"(?![\w'-])", teil, re.I)), "")
        i = next((k for k, w in enumerate(woerter[:5]) if _verb(w)), None)
        # „Das Schiff liegt vor Anker. Sie zieht das Schwert.“ meint die zuletzt genannte Figur, nicht das Schiff.
        if i == 1 and person and re.match(r"(?:er|sie|he|she)\b", teil, re.I) and aus and not aus[-1][1] and RUHE.search(aus[-1][0]) \
                and sum(any(re.search(r"(?<!\w)" + re.escape(drehbuch.kurzname(n)) + r"(?!\w)", x, re.I) for x, _ in aus) for n in paar) == 1:
            teil, figur, woerter = person + teil[len(woerter[0]):], person, (person + teil[len(woerter[0]):]).split()
            wer = person
            aus.append((teil, figur))
            continue
        if i == 0 and person and wer and not any(n and wer.casefold().startswith(drehbuch.kurzname(n).casefold()) for n in namen) \
                and aus and RUHE.search(aus[-1][0]):   # nach einer ruhenden Sache handelt wieder die Figur
            wer = person
        if i == 0:
            if wer:
                teil = wer + " " + teil
            figur = next((n for n in namen if n and wer.casefold().startswith(drehbuch.kurzname(n).casefold())), "")
        elif figur:
            wer = " ".join(woerter[:i]) if i else figur
        elif i and ARTIKEL.match(teil):
            if not re.match(r"(?:er|sie|es|he|she|it|they)\b", teil, re.I):
                wer = " ".join(woerter[:i])
        elif i == 1 and woerter[0][:1].isupper() and not UMSTAND.match(woerter[0]):
            wer = woerter[0]   # weitere Figur oder Sache ohne Artikel: "Joker seilt sich ab"
        elif not SCHEITERN.search(teil):
            wer = ""
        person = figur or person
        aus.append((teil, figur))
    return aus


def kamerafahrt(teil):
    if not re.search(r"\b(?:kamera|camera)\b", teil, re.I):
        return ""
    return next((en for muster, en in FAHRT if muster.search(teil)), "")


def gast_steht(teil, namen):
    """'Joker steht oben auf einem Steg' – Joker gehört nicht zur Besetzung, sein Platz muss in den Prompt."""
    wort = teil.split()[0] if teil.split() else ""
    return bool(wort[:1].isupper() and not UMSTAND.match(wort) and not ARTIKEL.match(teil) and not _mehrere(teil, namen)
                and not any(n and re.match(re.escape(drehbuch.kurzname(n)) + r"(?![\w'-])", teil, re.I) for n in namen)
                and len(teil.split()) > 2 and STEHT.fullmatch(teil.split()[1]))


def hinsetzen(teil, wer, namen):
    """'Tom setzt sich ihr gegenüber' – ohne das Gegenüber setzt H3 beide auf denselben Stuhl."""
    andere = [n for n in namen if n and n != wer]
    if not wer or not (re.search(r"\bsetzt sich\b.*\bgegenüber\b", teil, re.I) or
                       re.search(r"\bsits (?:down )?(?:opposite|across from)\b", teil, re.I)):
        return None
    ziel = next((n for n in andere if re.search(r"(?<!\w)" + re.escape(drehbuch.kurzname(n)) + r"(?!\w)", teil, re.I)),
                andere[0] if len(andere) == 1 else "")
    return ([f"{wer} pulls out the empty chair opposite {ziel} and sits down on it"], "action", "") if ziel else None


# Wer den Platz wechselt, steht am Ende nicht mehr dort, wo Schritt 6 ihn hingestellt hat.
PLATZ = (
    (re.compile(r"pulls out the empty chair opposite (.+?) and sits down"), r"sits opposite \1"),
    (re.compile(r"(?:sits|settles) down (on|at|beside|opposite|next to) ((?:the|an?) [\w -]+)$"), r"sits \1 \2"),
    (re.compile(r"sits (on|at|beside|opposite|next to) ((?:the|an?) [\w -]+)$"), r"sits \1 \2"),
    (re.compile(r"sits down$"), "is seated"),
    (re.compile(r"(?:stands|gets) up$"), "stands upright"),
    (re.compile(r"(?:approaches|(?:walks|comes|steps|goes|runs|hurries|returns|moves) (?:over |up |back |closer )?(?:to|towards?)) (the [\w-]+(?: [\w-]+)?)$"),
     r"stands at \1"),
)


def gemeinsam(en, namen):
    """'Tom walks out. Mia walks out' -> 'Tom and Mia walk out together'. Sonst gehen sie nacheinander."""
    teile = en.rstrip(". ").split(". ")
    if len(teile) != 2:
        return en
    wer = [next((n for n in namen if n and t.startswith(n + " ")), "") for t in teile]
    rest = [t[len(n) + 1:] for t, n in zip(teile, wer)]
    if not all(wer) or wer[0] == wer[1] or rest[0] != rest[1]:
        return en
    verb, _, ziel = rest[0].partition(" ")
    if not re.fullmatch(r"(?:walk|run|step|stroll|leave|exit|hurr|go|jog|march|wander)(?:s|es|ies)", verb):
        return en
    verb = verb[:-3] + "y" if verb.endswith("ies") else "go" if verb == "goes" else verb[:-1]
    return f"{wer[0]} and {wer[1]} {verb} {ziel} together".replace("  ", " ")


def neuer_platz(en, figur):
    """'Tom approaches the table' -> 'Tom stands at the table'. Leer, wenn die Figur ihren Platz behält."""
    letzter = en.rstrip(". ").split(". ")[-1]
    if not figur or not letzter.startswith(figur + " "):
        return ""
    rest = letzter[len(figur) + 1:]
    return next((figur + " " + m.expand(ziel) for muster, ziel in PLATZ if (m := muster.match(rest))), "")


# "5. Reaktion: beide lächeln" – die Überschrift gehört nicht zur Handlung.
UEBERSCHRIFT = re.compile(r"^\s*(?:Reaktion|Aktion|Handlung|Ende|Schluss|Finale|Reaction|Action|Ending|End)\s*:\s*", re.I)


KULISSE = re.compile(r"\b(?:trees|palms|bushes|rocks|waves|clouds|stones|plants|leaves|flowers|houses|walls|lights|stars|mountains|hills|dunes|"
                     r"barrels|boxes|crates|windows|doors|steps|stairs|ruins|woods|shelves|tables|chairs|shells|boats|ships|coconuts)\b"
                     r"(?=\s*(?:$|[,;.]|(?:and|with|of|in|on|at|near|behind|along|around|under|between|by|beside|above|below)\b))", re.I)
# Englische Mehrzahl: „The two women walk along the beach“ ist eine Handlung, kein Ort
MEHRZAHL = re.compile(r"^(?:they|both|(?:the )?(?:two|three|four)(?: \w+){1,2}|the \w+(?:s|men|women|people)|[A-Z][\w-]*(?: [A-Z\d][\w-]*)? and [A-Z][\w-]*(?: [A-Z\d][\w-]*)?) "
                      r"(?:\w+ly )?(?:walk|run|go|come|look|turn|stare|gaze|dig|open|take|pick|put|pull|push|jump|climb|lift|carry|hold|point|leave|"
                      r"enter|follow|search|hide|laugh|smile|nod|shake|eat|drink|dance|fight|kneel|arrive|approach|stop|step|reach|sneak|hug|wave|have landed)\b", re.I)


# „the opened empty treasure chest in the earth“, „fresh footprints in the sand“: Ohne Figur und ohne eindeutiges englisches Verb ist es Kulisse
ENGLISCH = re.compile(r"\b(?:the|an?|of|with|outdoors|indoors|outside|inside|between|behind|on|at|near|fresh)\b", re.I)
EN_TUT = re.compile(r"\b(?:the|an?|it|he|she|they|one|another)?\b.*?\b(?:walk|run|go(?:e)?|come|look|turn|stare|dig|open|take|pick|put|pull|push|jump|climb|lift|carrie|carry|hold|"
                    r"point|leave|enter|follow|hide|laugh|smile|shake|drink|eat|dance|fight|kneel|arrive|approach|stop|step|reach|roll|fall|rise|fly|flie|"
                    r"explode|burn|flicker|appear|disappear|vanish|crash|break|blow|swing|slide|slam|float|drift|sail|anchor|glide|spin|drop|hit|shoot|splash|"
                    r"flap|crawl|move|start|begin|shine|glow|bark|sneak|close|burst|collapse|land|throw|grab|catch|give|hand|show|swim|sink|ring)(?:s|es)\b", re.I)


# „The stones fall onto the chest“
EN_MEHRZAHL = re.compile(r"\b\w+s (?:\w+ly )?(?:fall|roll|rise|fly|burn|flicker|appear|disappear|break|swing|slide|crash|blow|move|start|shine|glow|spin|drop|splash|open|close)\b", re.I)


def _kulisse(teil, namen):
    if any(n and re.search(r"(?<!\w)" + re.escape(drehbuch.kurzname(n)) + r"(?!\w)", teil, re.I) for n in namen):
        return False
    return bool(ENGLISCH.search(teil)) and not re.search(r"[äöüß]|\b(?:der|die|das|dem|den|ein|eine|und|mit|von|im|am)\b", teil, re.I) \
        and not re.match(r"(?:he|she|it|they|both|who|then|and)\b", teil, re.I) and not EN_TUT.search(teil) and not EN_MEHRZAHL.search(teil) and not MEHRZAHL.search(teil) \
        and (not re.match(r"[a-z]+(?:s|es) ", teil) or teil.split()[0] in ("trees", "palms", "waves", "footprints"))


def _nur_ort(teil, namen=()):
    """Ortsangabe oder Ausgangslage. Darf ohne Handlung bleiben."""
    if re.search(r"\b(?:stands?|gets?|sits?) (?:\w+ly )?(?:up|down)\b", teil, re.I):
        return False
    if _kulisse(teil, namen) and not KAMERA.search(teil):
        return True
    if KAMERA.search(teil):
        return not kamerafahrt(teil)
    if gast_steht(teil, namen):
        return False
    # „On the beach between the palm trees“: Mehrzahl in einer Ortsangabe ist kein Verb
    if not any(n and re.search(r"(?<!\w)" + re.escape(drehbuch.kurzname(n)) + r"(?!\w)", teil, re.I) for n in namen):
        rest = KULISSE.sub(" ", teil)
        if rest != teil and not any(_verb(w) for w in rest.split()) and not MEHRZAHL.search(teil):
            return True
    if MEHRZAHL.search(teil) and not RUHE.search(teil):
        return False
    woerter = teil.split()
    # "steht auf" und "bleibt plötzlich stehen" sind Bewegungen, "bleibt allein in der Gasse stehen" nicht
    if re.search(r"\b(?:steht|stehen|stands?|gets?)\b.*\b(?:auf|up)$|\bbleib(?:t|en) (?:plötzlich|abrupt|erschrocken|sofort|ruckartig) stehen$", teil, re.I):
        return False
    if _mehrere(teil, namen) and not RUHE.search(teil) and any(_plural(w) for w in woerter[1:6]):
        return False
    return bool(RUHE.search(teil)) or not (any(_verb(w) for w in woerter) or
                                           bool(re.search(r" (?:und|and) ", teil)) and any(_plural(w) for w in woerter[1:]))


def _ruhendes(p, text):
    """[(Teilsatz, schon englisch)] – was in der Szene zu sehen ist, ohne dass jemand etwas tut."""
    import requisiten
    namen, obj, aus = p.get("namen") or [b.get("label", "") for b in p.get("bilder", []) if b.get("rolle") == "character"], None, []
    for teil, _ in mit_subjekt(teilsaetze(UEBERSCHRIFT.sub("", text or ""), namen), namen):
        en = _kulisse(teil, namen)
        if len(teil.split()) < 3 or KAMERA.search(teil) or not (en or ARTIKEL.match(teil) and RUHE.search(teil) and _nur_ort(teil, namen)
                                                                and not any(n and drehbuch.kurzname(n).casefold() in teil.casefold() for n in namen)):
            continue
        obj = requisiten.inventar(p) if obj is None else obj
        if not any(o.genannt(teil) for o in obj.values()):   # Requisiten verfolgt schon die Requisitenliste
            aus.append((teil, en))
    return aus


def kulissen_uebersetzen(p, client):
    """Deutsche Sätze wie „Das Schiff liegt im Hintergrund vor Anker“ einmal übersetzen und merken."""
    import eingaben_en
    import prompt_sprache
    alt, neu = p.get("kulissen_en") or {}, {}
    for s in handlung.struktur(p):
        for teil, en in _ruhendes(p, s["text"]):
            if en or teil in neu:
                continue
            satz = alt.get(teil) or eingaben_en.phrase(client, "stand", teil)
            if satz and not prompt_sprache.deutsch(satz):
                neu[teil] = satz
    p["kulissen_en"] = neu


def kulisse_satz(p, text):
    """2.4.1: Schiff, Fußspuren und „die leere Truhe“ standen in keinem Prompt. H3 kennt nur, was dort steht."""
    orte, dinge = [], []
    for teil, en in _ruhendes(p, text):
        satz = (teil if en else (p.get("kulissen_en") or {}).get(teil, "")).strip(" .")
        if satz:
            satz = satz[0].lower() + satz[1:]
            (orte if re.match(r"(?:outdoors|indoors|outside|inside|on|at|in|near|under|between|behind)\b", satz) else dinge).append(satz)
    return ([f"This clip takes place {'; '.join(orte)}"] if orte else []) + ([f"Also visible: {'; '.join(dinge)}"] if dinge else [])


def namen_angleichen(satz, namen):
    """'Harley Quinn' und 'Harley' heißen im Prompt genau wie in der Besetzung. Sonst entsteht eine zweite Figur."""
    for n in sorted((x for x in namen if x), key=len, reverse=True):
        kopf = drehbuch.kurzname(n)
        if " " in kopf:   # „Figur 1“ hat keine Kurzform
            continue
        satz = re.sub(r"(?<![\w'-])" + (r"(?i:" if kopf.islower() else "(?:") + re.escape(kopf) + r")(?:[ -][A-ZÄÖÜ][\w-]+)*(?![\w-])",
                      lambda m, n=n: n if m[0].split()[0].casefold() == kopf.casefold()
                      and not any(x != n and x.split()[0].casefold() in m[0].casefold().split() for x in namen if x) else m[0],
                      satz)
    return satz


def _sauber(satz, namen, reden):
    if not isinstance(satz, str):
        return ""
    satz = namen_angleichen(re.sub(r"\s+", " ", satz).strip(" .\"'"), namen)
    if len(satz.split()) < 2 or len(satz) > 160 or bewegung.unbrauchbar(satz, namen, reden):
        return ""
    return satz[0].upper() + satz[1:] if not any(satz.startswith(n) for n in namen if n) else satz


def _form(nummern):
    zeile = bewegung.objekt(actions=dict(type="array", maxItems=3, items=bewegung.TEXT),
                            type=bewegung.auswahl(TYPEN), result=bewegung.TEXT)
    return bewegung.objekt(**{str(n): zeile for n in nummern})


def _subjekt(satz, wer, namen):
    """Satz mit richtigem Subjekt oder "". Vertauscht das Modell nur den Namen vorn, wird er zurückgetauscht."""
    if not wer or re.match(re.escape(wer) + r"(?![\w-])", satz):
        return satz
    falsch = next((n for n in namen if n and re.match(re.escape(n) + r"(?![\w-])", satz)), "")
    if falsch and not re.search(r"(?<!\w)" + re.escape(wer) + r"(?!\w)", satz):
        return wer + satz[len(falsch):]
    return ""


def _szene(client, text, teile, namen, reden, figuren=(), requisiten=None):
    """{Nummer: (sätze, typ, danach)} – unbrauchbare Zeilen werden einmal gezielt nachgefragt."""
    offen, fertig, notfalls = list(range(1, len(teile) + 1)), {}, {}
    for versuch in range(2):
        daten = dict(scene=text, cast=[n for n in namen if n], clauses={str(i): teile[i - 1] for i in offen})
        if requisiten:
            daten["fixed_names"] = requisiten
        if versuch:
            daten["note"] = ("The last answer was unusable. Write complete English sentences, keep the subject of each clause "
                             "and name the thing instead of writing it or them. If something fails, describe what the body part "
                             "or object visibly does instead. If someone only tries, write tries to.")
        antwort = bewegung.frage(client, SYSTEM, daten, _form(offen), 200 + 170 * len(offen))
        for i in list(offen):
            z = antwort.get(str(i))
            if not isinstance(z, dict) or not isinstance(z.get("actions"), list):
                continue
            wer = figuren[i - 1] if figuren else ""
            saetze = [x for x in (_sauber(s, namen, reden) for s in z["actions"]) if x]
            if wer and not any(_subjekt(x, wer, namen) == x for x in saetze):
                saetze = [_subjekt(x, wer, namen) for x in saetze]
            saetze = list(dict.fromkeys(filter(None, saetze)))
            if not saetze or any(bewegung.fremdtausch(teile[i - 1], s) for s in saetze):
                continue
            typ = _typ(teile[i - 1], z.get("type"))
            if typ == "attempt" and not re.search(r"\b(?:tries|try|attempts?)\b", " ".join(saetze)):
                continue   # sonst zeigt das Video ein Gelingen
            ergebnis = (saetze, typ, _sauber(z.get("result") or "", namen, reden))
            if not versuch and any(re.search(r"\b(?:it|them)\b", s) for s in saetze):
                notfalls[i] = ergebnis
                continue
            fertig[i] = ergebnis
            offen.remove(i)
        if not offen:
            break
    for i in offen:
        if i in notfalls:
            fertig[i] = notfalls[i]
        elif SCHEITERN.search(teile[i - 1]):
            wer = next((w for w in reversed((figuren or [""])[:i]) if w), "")
            if wer:
                fertig[i] = ([f"{wer} stops halfway and looks puzzled"], "failure", "")
    return fertig


# Eindeutige Verben gehen vor der Einordnung durch das Modell.
ARTEN = (
    ("failure", SCHEITERN),
    ("attempt", re.compile(r"\b(?:versucht|versuchen|probiert|tries|try|attempts?)\b", re.I)),
    ("swap", re.compile(r"\b\w*tauscht\b|\b(?:wechselt|ersetzt|swaps|replaces)\b", re.I)),
    ("transfer", re.compile(r"\b(?:reicht|übergibt|überreicht|hands|passes|gives)\b|\b(?:drückt|legt|steckt|schiebt)\b(?!.*\bsich\b).*\bin die (?:Hand|Hände)\b|\b(?:pushes|presses|puts|places|slips) .*\binto [\w' -]+? hands?\b|\bgibt\b.*\b(?:den|die|das|einen?)\b", re.I)),
    ("search", re.compile(r"\b(?:sucht|wühlt|kramt|durchsucht|searches|rummages)\b", re.I)),
    ("arrival", re.compile(r"\bseilt sich ab\b|\b(?:kommt|rennt|läuft|springt|stürmt|tritt|platzt|fliegt|schwebt|fährt|reitet)\b.*"
                           r"\b(?:herein|rein|hinein|dazu|herunter|runter|von oben|ins bild)\b|\b(?:erscheint|taucht)\b|"
                           r"\b(?:enters|appears|arrives)\b|\b(?:runs|walks|comes|bursts) in\b", re.I)),
)


def _typ(teil, vorschlag):
    for typ, muster in ARTEN:
        if muster.search(teil):
            return typ
    return vorschlag if vorschlag in TYPEN and vorschlag not in ("failure", "transfer", "swap") else "action"


# Mimik, Blicke und kleine Gesten laufen neben der Rede her und brauchen kaum eigene Zeit.
KLEIN = re.compile(r"\b(?:smiles|grins|smirks|laughs|giggles|chuckles|looks|glances|nods|blinks|winks|shrugs|frowns|puffs|"
                   r"points|waves|freezes)\b", re.I)


def einzeln(client, text, szene, nr, namen, reden=(), requisiten=None):
    """Eine von Hand geänderte Zeile neu übersetzen."""
    paar = mit_subjekt([text.strip(" .")], namen)[0]
    saetze, typ, danach = _szene(client, szene, [paar[0]], namen, list(reden), [paar[1]], requisiten).get(1, ([], "action", ""))
    return _zeile(nr, text, ". ".join(saetze), typ, danach, namen)


def _zeile(nr, text, en, typ, danach, namen):
    deutsch = dict(bewegung.TYPEN, exit="Abgang")
    a = dict(szene=nr, nach=0, text=text, en=en, typ=typ if handlung.sprache.englisch() else deutsch.get(typ, "Handlung"),
             pflicht=True, voraus=[], zeit={"transfer": "wechsel", "swap": "wechsel", "effect": "teil"}.get(typ, "solo"),
             gast=False)
    if a["zeit"] == "solo" and KLEIN.search(en):
        a["zeit"] = "teil"
    figur = next((n for n in namen if n and re.match(re.escape(n) + r"(?!\w)", en)), "")
    if weg := re.search(r"\b(?:pulls|lifts|carries|drags|hoists) (" + "|".join(re.escape(n) for n in namen if n) + r") "
                        r"(?:\w+ )?(up\w*|into the air|away|out)\b", en) if any(namen) else None:
        if weg[2] in ("away", "out"):
            return dict(a, figur=weg[1], abwesend=True)
        return dict(a, figur=weg[1], merkmal="position", zustand=weg[1] + " hangs high above the ground", ortwechsel=True)
    if typ == "arrival" or steckbrief.gast_name(dict(a, gast=True), namen):
        a["gast"] = not figur
    if figur and (typ == "exit" or WEG.search(en)):
        a.update(figur=figur, abwesend=True)
    elif danach and typ in ("swap", "arrival", "rescue") and len(danach) <= 110:
        wer = next((n for n in namen if n and re.match(re.escape(n) + r"(?!\w)", danach)), "")
        if wer and not re.search(r"\b(?:no|not|never|absent|without|missing)\b", danach, re.I):
            a.update(figur=wer, merkmal="swap" if typ == "swap" else "position", zustand=danach, ortwechsel=typ != "swap")
    if typ == "swap":
        regieliste.vorschlag(a)
    if not en:
        a["offen"] = ["en"]
    return a


def _uebergaben(paare, namen, obj):
    """'Bernd reicht ihm den Becher' + 'Dino nimmt ihn mit beiden Ärmchen' ist eine Bewegung.
    Rückgabe: Paare ohne die doppelte Annahme und {Index: Angaben zur Übergabe}."""
    aus, geben = [], {}
    k = 0
    while k < len(paare):
        teil, wer = paare[k]
        aus.append(paare[k])
        if wer and _typ(teil, "") == "transfer":
            andere = [n for n in namen if n and n != wer]
            ziel = next((n for n in andere if re.search(r"(?<!\w)" + re.escape(drehbuch.kurzname(n)) + r"(?!\w)", teil, re.I)),
                        andere[0] if len(andere) == 1 else "")
            treffer = [o for o in obj.values() if o.genannt(teil)] or (list(obj.values()) if len(obj) == 1 else [])
            if ziel and len(treffer) == 1:
                angaben = dict(vorgang="pass", von=wer, zu=ziel, objekt=treffer[0].de)
                if k + 1 < len(paare) and paare[k + 1][1] == ziel and re.search(
                        r"\b(?:nimmt|übernimmt|greift|takes|accepts)\b", paare[k + 1][0], re.I):
                    aus[-1] = (teil + ". " + paare[k + 1][0], wer)
                    k += 1
                geben[len(aus) - 1] = angaben
        k += 1
    return aus, geben


def _platz(client, teil):
    """'Joker steht oben auf einem Metallsteg' vollständig ins Englische."""
    import eingaben_en
    en = eingaben_en.phrase(client, "stand", teil)
    wort = teil.split()[0]
    return wort + en[len(wort):] if en[:len(wort)].casefold() == wort.casefold() else en


def _ersatzteile(liste):
    """Jeder Clip wird einzeln gerendert. Der Tausch nennt deshalb das Ersatzteil und zeigt beide Schritte."""
    teil, getauscht = {}, {}
    for a in liste:
        en = a.get("en") or ""
        # "with the middle finger" beschreibt nur, dass es ihn gibt. Sichtbar ist er erst ausgestreckt.
        en = re.sub(r"\bwith (?:the|a|its|his|her) middle finger\b", "with a raised middle finger", en)
        en = re.sub(r"\bpoints (his|her|their|its) middle finger (?:at|to|toward) ", r"holds up \1 middle finger toward ", en)
        if m := re.search(r"\b(?:pulls|takes|draws|digs|fishes|finds|gets|brings) (?:out )?(?:a|an|the) (?:single )?"
                          r"((?:[\w-]+,? ){0,5}?(hand|arm|leg|head|wig)\b(?: with (?:a|an|the|its) [\w -]+)?)", en):
            teil[a.get("figur") or en.split()[0], m[2]] = re.sub(r" (?:from|out|in|and|of)\b.*", "", m[1]).strip()
        m = re.fullmatch(r"([\w-]+(?: [A-Z][\w-]+)*) (?:swaps|exchanges|replaces|changes) (his|her|their|its) (?:\w+ )?(hand|arm|leg|head|wig)", en)
        if m and a.get("merkmal") == m[3]:
            ding = next((d for (f, t), d in reversed(teil.items()) if t == m[3] and (f == m[1] or m[1].startswith(f))), "replacement " + m[3])
            en = f"{m[1]} pulls off {m[2]} own {m[3]} and clicks the {ding} into its place"
            getauscht[m[1].casefold()] = (ding, m[2])
            a["zustand"] = f"{m[1]} wears the {ding}"
        elif m := re.fullmatch(r"([\w-]+(?: [A-Z][\w-]+)*) holds up (?:his|her|their|its) middle finger toward (.+)", en):
            ding, pron = getauscht.get(m[1].casefold(), ("", ""))
            if "middle finger" in ding:   # Das Ersatzteil nennen, sonst zeigt H3 die alte Hand oder ein Requisit vom Bild
                en = f"{m[1]} holds up the {ding} toward {m[2]}, {pron} other hand is empty"
        a["en"] = en


def kennung(text, namen):
    return hashlib.sha1(("2\n" + text + "\n" + "|".join(n for n in namen if n)).encode()).hexdigest()[:12]


def _nachbessern(teil, wer, en):
    """Was Ollama beim Übersetzen gern verliert (Zufall_Begegnung, 28.12.2026)."""
    import requisiten
    if m := re.fullmatch(r"\S+(?: \S+)?? dreht sich (langsam )?(?:wieder )?um", teil.strip(" ."), re.I):
        return f"{wer} {'slowly ' if m[1] else ''}turns around" if wer else en
    if wer and re.fullmatch(r"\S+(?: \S+)?? winkt (?:nur )?ab", teil.strip(" ."), re.I):
        return f"{wer} makes a dismissive wave with one hand"
    if re.search(r"\breißt\b.*\bAugen auf\b", teil, re.I):
        en = re.sub(r"\b(opens (?:his|her|their|its) eyes)$", r"\1 wide", en)
    # „Auf der Theke sprüht …“: Der Platz darf nicht verloren gehen.
    if (m := re.match(r"Auf (?:der|dem) (\w+) ", teil)) and (platz := requisiten.ORTE.get(m[1].lower())) and en and not re.search(
            r"\b(?:on|at|from|behind)\b", en) and ". " not in en:
        en += f" on the {platz}"
    return en


def planen(client, p, fortschritt=None):
    """(Liste, nicht übernommene Teilsätze). Unveränderte Szenen behalten ihre Zeilen samt Korrekturen."""
    import requisiten
    prompt_sprache.projekt_begriffe(p)
    szenen = handlung.struktur(p)
    namen = p.get("namen") or [b.get("label", "") for b in p.get("bilder", []) if b.get("rolle") == "character"]
    reden = [drehbuch._rede_norm(d["text"]) for s in szenen for d in s["dialoge"]]
    if not any(namen):   # Besetzung folgt im Easy-Modus erst einen Schritt später
        namen = list(dict.fromkeys(d["name"] for s in szenen for d in s["dialoge"]))
    obj = requisiten.inventar(p)
    feste = {o.de: o.en for o in obj.values() if o.en}
    alt = {}
    if not p.get("neu"):
        for a in p.get("beats") or []:
            if isinstance(a, dict) and a.get("quelle"):
                alt.setdefault(a["quelle"], []).append(a)
    liste, ruhend = [], []
    for nr, s in enumerate(szenen, 1):
        if fortschritt:
            fortschritt(nr, len(szenen))
        text, quelle = s["text"], kennung(s["text"], namen)
        if not text.strip():
            continue
        if all(a.get("en") for a in alt.get(quelle, [{}])):
            for a in alt.pop(quelle):
                liste.append(dict(a, szene=nr, nach=min(a.get("nach", 0), len(s["dialoge"]))))
            continue
        paare = mit_subjekt(teilsaetze(UEBERSCHRIFT.sub("", text), namen), namen)
        ruhend += [t for t, _ in paare if _nur_ort(t, namen) and not KAMERA.search(t)]
        paare, geben = _uebergaben([x for x in paare if not _nur_ort(x[0], namen)], namen, obj)
        if not paare:
            continue
        fertig = {}
        for i, (teil, wer) in enumerate(paare, 1):
            if sitz := hinsetzen(teil, wer, namen):
                fertig[i] = sitz
            elif fahrt := kamerafahrt(teil):
                fertig[i] = ([fahrt], "action", "")
            elif gast_steht(teil, namen):
                fertig[i] = ([_platz(client, teil)], "action", "")
        rest = [i for i in range(1, len(paare) + 1) if i not in fertig]
        if rest:
            neu = _szene(client, text, [paare[i - 1][0] for i in rest], namen, reden, [paare[i - 1][1] for i in rest],
                         {de: en for de, en in feste.items() if obj and any(o.de == de and o.genannt(text) for o in obj.values())})
            fertig.update({rest[k - 1]: v for k, v in neu.items()})
        bekannt = set()
        for i, (teil, _) in enumerate(paare):
            saetze, typ, danach = fertig.get(i + 1, ([], _typ(teil, ""), ""))
            saetze, danach = [prompt_sprache.begriffe(text, x) for x in saetze], prompt_sprache.begriffe(text, danach)
            en = _nachbessern(teil, paare[i][1], gemeinsam(". ".join(saetze), namen))
            # Ohne "ihr/sein" im Drehbuch rät das Modell das Geschlecht. Dann gilt das Pronomen aus der Besetzung.
            pron = (p.get("pronomen") or {}).get(paare[i][1])
            if pron in ("his", "her", "their") and not re.search(r"\b(?:sein|ihr|his|her|their)\w{0,2}\b", teil, re.I):
                en = re.sub(r"\b(?:his|her|their|its)\b(?= )", pron, en, count=1)
            # Ohne Körperteil zeigt H3 oft auf das Gegenüber (Testvideo 22.12.2026).
            en = re.sub(r"\b(points\b[^.]*?) at (him|her|it)self\b",
                        lambda m: m[1] + " at " + {"him": "his", "her": "her", "it": "its"}[m[2]] + " own chest", en)
            # 'a figure' ist ab der zweiten Nennung dieselbe Figur.
            if m := re.match(r"(?:A|An) ([\w -]+?) (?=\w+s\b)", en):
                if m[1] in bekannt:
                    en = "The " + en.split(" ", 1)[1]
                bekannt.add(m[1])
            a = _zeile(nr, teil, en, typ, danach, namen)
            if i in geben and en:
                a.update(geben[i])
                paar = geben[i]
                if feste.get(paar["objekt"]):
                    a["en"] = f"{paar['von']} hands the {feste[paar['objekt']]} to {paar['zu']}"
                    arme = re.search(r"\bbeiden (Ärmchen|Armen|Händen)\b|\bboth (?:tiny )?(arms|hands)\b", teil, re.I)
                    if arme:
                        wort = (arme[1] or arme[2]).casefold()
                        a["en"] += ", who takes it with both " + {"ärmchen": "tiny arms", "armen": "arms", "händen": "hands"}.get(wort, wort)
            if not a.get("zustand") and not a.get("abwesend") and (platz := neuer_platz(a["en"], paare[i][1])):
                a.update(figur=paare[i][1], merkmal="position", zustand=platz, ortwechsel=True)
            if kamerafahrt(teil):
                a.update(zeit="teil", kamera=True)
            elif gast_steht(teil, namen):
                a.update(zeit="teil")
            a["quelle"] = quelle
            liste.append(a)
    _ersatzteile(liste)
    versuch = ""
    for i, a in enumerate(liste, 1):
        a["id"], a["voraus"] = f"B{i}", []
        typ = str(a.get("typ", "")).casefold()
        if typ in ("versuch", "attempt"):
            versuch = a["id"]
        elif typ in ("scheitern", "failure") and versuch:
            a["voraus"] = [versuch]
    return liste, ruhend


def gehalten(name, p):
    """Test Z9: Jemand hält den Gegenstand oder drückt ihn an sich. „never moves“ wäre dann falsch."""
    kern = name.strip().split()[-1:]
    if not kern:
        return False
    rx = re.compile(r"\b(?:hält|drückt|umklammert|holds?|holding|press(?:es|ing)|clutch(?:es|ing)|carrying)\b[^.,;]{0,40}?(?<!\w)(?:"
                    + re.escape(name.strip()) + "|" + re.escape(kern[0]) + r")(?!\w)", re.I)
    return any(rx.search(t) for t in [*(a.get("en") or "" for a in p.get("beats") or []), *teilsaetze(p.get("szenen") or "")])


def bewegt(name, p):
    """True, wenn das Drehbuch den Gegenstand bewegt. Dann ist er kein fester Gegenstand."""
    kern = name.strip().split()[-1:] if name.strip() else []
    if not kern or not p.get("szenen"):
        return False
    wort = re.compile(r"(?<!\w)(?:" + re.escape(name.strip()) + "|" + re.escape(kern[0]) + r")(?!\w)", re.I)
    if gehalten(name, p):
        return True
    if any(wort.search(a.get("en") or "") and BEWEGT.search(a.get("en") or "") for a in p.get("beats") or []):
        return True
    return any(wort.search(t) and BEWEGT.search(t) for t in teilsaetze(p["szenen"]))
