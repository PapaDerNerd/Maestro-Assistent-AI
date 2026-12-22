"""Kurze Angaben aus der Oberfläche dürfen deutsch sein. Englisch wird erst für den Prompt daraus."""
import re

import prompt_sprache
import sprache
from ollama_client import OllamaFehler

BASIS = ("You are a German to English translator. Translate every German word of the phrase into English, literally and "
         "completely. Add nothing. If the phrase is already English, repeat it. ")
ART = dict(
    equipment="The phrase names worn or carried items.",
    position='The phrase says where someone is, e.g. "hinter der Theke" is "behind the counter". Use only: behind, in front of, '
             'at, beside, on, by, in, to the left of, to the right of, followed by "the" and the object.')
# Einzelne Ortsnamen hält qwen3:8b für Eigennamen. Im ganzen Satz übersetzt es sie zuverlässig.
ORT = "Translate the German sentence into English. Translate every compound noun by meaning."
FORM = dict(type="object", properties=dict(english_translation=dict(type="string")), required=["english_translation"],
            additionalProperties=False)
POSITION = re.compile(r"(?:behind|in front of|at|beside|on|by|in|to the left of|to the right of) the [A-Za-z][A-Za-z0-9 -]*")
BILD = {"im vordergrund": "in the foreground", "im hintergrund": "in the background", "im mittelgrund": "in the middle ground",
        "links": "on the left side of the frame", "rechts": "on the right side of the frame"}
_CACHE = {}


def deutsch(text):
    return bool(prompt_sprache.deutsch(text) or re.search("[äöüß]", text, re.I))


def phrase(client, art, text):
    """Englische Fassung. Bereits englische Positionen kosten keinen Aufruf."""
    text = " ".join(str(text or "").split()).strip(" .")
    if not text or (art == "position" and POSITION.fullmatch(text) and not prompt_sprache.deutsch(text)):
        return text
    if art == "position" and text.casefold() in BILD:
        return BILD[text.casefold()]
    if art == "place":
        import dialogplan
        if text.startswith("inside the "):
            return text
        for de, en, alias, _ in dialogplan.ELEMENTE:
            if text.casefold() in (x.casefold() for x in (de, en, *alias.split("|")) if x):
                return en
    key = (art, text)
    if key not in _CACHE:
        try:
            if art == "place":
                r = client.json_chat(ORT, f"Der Drehort ist: {text}.", FORM, temperatur=0, max_ausgabe=160)
            else:
                r = client.json_chat(BASIS + ART[art], "Phrase: " + text, FORM, temperatur=0, max_ausgabe=160)
        except OllamaFehler:
            # Ohne Ollama nur anhalten, wenn der Text erkennbar deutsch ist.
            if deutsch(text):
                raise
            return text
        en = " ".join(str(r.get("english_translation") or "").split()).strip(" .\"'") if isinstance(r, dict) else ""
        en = re.sub(r"\bGlühwein\b", "mulled wine", en, flags=re.I)
        if art == "place":
            en = re.sub(r"^The (?:\w+ )?(?:location|place|set) is:?\s*", "", en, flags=re.I)
            en = re.sub(r"^(?:a|an|the) ", "", en, flags=re.I)
        if en[:1].isupper() and en.split()[0] not in text.split():
            en = en[0].lower() + en[1:]
        if deutsch(en) and not deutsch(text):
            en = text
        if not en or len(en) > 160 or deutsch(en) or (art == "position" and not POSITION.fullmatch(en)):
            raise ValueError(f"Could not translate “{text}”. Please describe it differently." if sprache.englisch()
                             else f"„{text}“ ließ sich nicht übersetzen. Bitte anders beschreiben.")
        _CACHE[key] = en
    return _CACHE[key]


def besetzung(client, bilder):
    for b in bilder or []:
        if b.get("ausruestung"):
            b["ausruestung"] = phrase(client, "equipment", b["ausruestung"])


def motive(client, zeilen):
    """'Laterne = a single ' oder ein deutscher Name bekommt automatisch die englische Bezeichnung."""
    import dialogplan
    aus = []
    for z in zeilen:
        de, trenner, en = z.partition(" = a single") if isinstance(z, str) else (z, "", "")
        if trenner and de.strip() and not dialogplan.englisch(en.strip()):
            neu = phrase(client, "equipment", en.strip() or de.strip())
            neu = re.sub(r"^(?:(?:a|an|the|one) )?(?:single )?", "", neu, flags=re.I)
            if dialogplan.englisch(neu):
                z = f"{de.strip()} = a single {neu}"
        aus.append(z)
    return aus


def konzept(client, k):
    if isinstance(k.get("motive"), list):
        k["motive"] = motive(client, k["motive"])
    if k.get("ortsbezug"):
        k["ortsbezug"] = phrase(client, "place", k["ortsbezug"])
    if isinstance(k.get("positionen"), list):
        k["positionen"] = [phrase(client, "position", x) if isinstance(x, str) else x for x in k["positionen"]]


def ortsplan(client, d):
    """Deutsche Einträge aus Schritt 4 vor der Planung übersetzen, Bilder und Reihenfolge bleiben."""
    import kulisse
    try:
        kulisse.pruefen(d)
        if not prompt_sprache.deutsch(". ".join(w for l in kulisse.textdaten(d).values() for e in l for w in e.values() if w)):
            return
    except ValueError:
        if not all(e[x] for k, l in kulisse.textdaten(d).items() for e in l for x in kulisse.FELDER[k][:2]):
            raise
    r = kulisse.vorschlag(dict(d, aktion="translate"), None, lambda: client, None)
    for k in kulisse.FELDER:
        for alt, neu in zip(d.get(k) or [], r[k]):
            alt.update(neu)
