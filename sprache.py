"""Sprache des Assistenten (seit v1.20.0).

Einstellung "sprache": "auto" (nach der Windows-Anzeigesprache), "de" oder "en".
Im Englisch-Modus schreibt die KI alles, was der Nutzer liest (Konzept, Shot-Ideen, Titel, Zusammenfassungen,
Erklaerungen), auf Englisch. Die Prompts fuer Maestro sind ohnehin immer englisch. Die Sprache des Liedtexts und
der Dialoge bleibt davon unabhaengig.

Die Anweisungen an Ollama und an die externe KI bleiben in einer Fassung; fuer Englisch werden nur die Stellen
ersetzt, die die Antwortsprache festlegen (ANTWORT_EN). Dialog-Sprachangaben wie "<d>[German]" bleiben unberuehrt.
"""
from __future__ import annotations

import locale
import os

_ERKANNT: str | None = None


def _system_sprache() -> str:
    """'de' wenn Windows (bzw. das System) auf Deutsch eingestellt ist, sonst 'en'."""
    global _ERKANNT
    if _ERKANNT:
        return _ERKANNT
    code = ""
    if os.name == "nt":
        try:
            import ctypes
            langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            code = "de" if (langid & 0x3FF) == 0x07 else "en"
        except Exception:
            code = ""
    if not code:
        for wert in (os.environ.get("LANG"), os.environ.get("LC_ALL"), (locale.getlocale() or [None])[0]):
            if wert:
                code = "de" if str(wert).lower().startswith(("de", "german")) else "en"
                break
    _ERKANNT = code or "de"
    return _ERKANNT


def aktiv(einstellung: str | None = None) -> str:
    """Wirksame Sprache: 'de' oder 'en'."""
    if einstellung is None:
        try:
            from zustand import CONFIG
            einstellung = CONFIG.get("sprache", "auto")
        except Exception:
            einstellung = "auto"
    einstellung = str(einstellung or "auto").lower()
    if einstellung in ("de", "en"):
        return einstellung
    return _system_sprache()


def englisch() -> bool:
    return aktiv() == "en"


# Stellen in den KI-Anweisungen, die die Antwortsprache festlegen -> englische Fassung
ANTWORT_EN = [
    ("Schreibe auf Deutsch", "Schreibe auf Englisch (English)"),
    ("BRIEFING (Deutsch)", "BRIEFING (Englisch / English)"),
    ("Sätze, Deutsch", "Sätze, Englisch"),
    ("Ein Satz, Deutsch, konkret", "Ein Satz, Englisch (English), konkret"),
    ("short German title", "short English title"),
    ("short German summary", "short English summary"),
    ("label (German, 2-5 words)", "label (English, 2-5 words)"),
    ("one or two German sentences", "one or two English sentences"),
    ("Kurz auf Deutsch, was geändert wurde.", "Briefly in English what was changed."),
    ("list in German, briefly", "list in English, briefly"),
    ('"label", "idee" und "prompt_de" auf Deutsch', '"label", "idee" und "prompt_de" auf Englisch (English)'),
    ("auf **DEUTSCH**", "auf **ENGLISCH (English)**"),
    ("kurze deutsche Zusammenfassung", "short English summary"),
    ("kurzer deutscher Titel", "short English title"),
    ("deutsche Idee in einem Satz", "idea in one English sentence"),
    ("ein kurzer deutscher Satz", "ein kurzer englischer Satz (English)"),
    ("IDEA FOR THIS SHOT (German, translate the idea into the prompt)", "IDEA FOR THIS SHOT (use this idea in the prompt)"),
    ("PROBLEM (from the user, German)", "PROBLEM (from the user)"),
]


def fuer_ki(text: str) -> str:
    """KI-Anweisung an die eingestellte Sprache anpassen (im Deutsch-Modus unveraendert)."""
    if not text or not englisch():
        return text
    for alt, neu in ANTWORT_EN:
        text = text.replace(alt, neu)
    return text


KOPF_EN = ("[Note from the user: the tool “Maestro Assistent AI” writes the following instructions in German. "
           "Please follow them exactly, but write every free-text field of your answer in English (keep the JSON keys "
           "as given). Prompts for the video model are English anyway.]\n\n")


def auftrag_text(text: str) -> str:
    """Auftrag an eine externe KI (Claude/Gemini): im Englisch-Modus Antwortsprache umstellen und einen englischen
    Hinweis voranstellen. Die Anweisungen selbst bleiben deutsch – sie sind fein abgestimmt (v1.21.2)."""
    if not text or not englisch():
        return text
    return KOPF_EN + fuer_ki(text)


def ki_text(funktion):
    """Decorator fuer Funktionen, die einen Auftragstext fuer eine externe KI bauen (str oder {"auftrag": str})."""
    import functools

    @functools.wraps(funktion)
    def huelle(*args, **kwargs):
        erg = funktion(*args, **kwargs)
        if isinstance(erg, str):
            return auftrag_text(erg)
        if isinstance(erg, dict) and isinstance(erg.get("auftrag"), str):
            return {**erg, "auftrag": auftrag_text(erg["auftrag"])}
        return erg
    return huelle
