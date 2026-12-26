"""Festes Aussehen für einen Gegenstand in allen Clips.

Anlass: In „Skal to the Gods“ (26.12.2026) hieß das Requisit nur „the drinking horn“. H3 malte ab Clip 7 einen Kelch.
Im älteren Video stand „curved ox drinking horn with a silver rim“, dort blieb es ein Horn. „Holder“ auf dem Fass wurde zu einem
zweiten Kelch, deshalb fallen Halter für kleine Gegenstände hier weg."""
from __future__ import annotations

import re

import nachdreh
import steckbrief

ENGLISCH = re.compile(r"=\s*(?:a |an |the |one )?(?:single )?([A-Za-z][A-Za-z' -]*[A-Za-z])", re.I)


def namen(projekt: dict) -> list[dict]:
    """Gegenstände aus dem Konzept, die wirklich in den Prompts stehen: [{name, clips}]."""
    aus = []
    for m in ((projekt.get("konzept") or {}).get("motive") or []):
        t = ENGLISCH.search(str(m))
        if not t:
            continue
        name = " ".join(t.group(1).split()).lower()
        clips = [i + 1 for i in range(len(projekt.get("prompts") or [])) if _muster(name).search(_prompt(projekt, i))]
        if clips and name not in [a["name"] for a in aus]:
            aus.append({"name": name, "clips": clips})
    return aus


def _prompt(projekt: dict, i: int) -> str:
    vorher = nachdreh.letzte_fassung(projekt, i)
    p = (projekt.get("prompts") or [])[i]
    return (vorher or {}).get("prompt") or (p.get("video_prompt", "") if isinstance(p, dict) else "")


def _muster(name: str) -> re.Pattern:
    return re.compile(r"\b" + r"\s+".join(map(re.escape, name.split())) + r"\b", re.I)


def ohne_halter(text: str, name: str) -> str:
    n = r"\s+".join(map(re.escape, name.split()))
    text = re.sub(r"; the empty (?:\w+ )?holder stands on (the [^;.,]+?)( screen (?:left|right))?(?=[;.])", r"; the top of \1\2 is bare", text, flags=re.I)
    text = re.sub(rf"(the {n}) rests in its (?:\w+ )?holder on (the )", r"\1 lies on top of \2", text, flags=re.I)
    text = re.sub(rf"(the {n},? which still) rests in its (?:\w+ )?holder on (the )", r"\1 lies on top of \2", text, flags=re.I)
    return text


def ersetzen(text: str, name: str, aussehen: str) -> str:
    """Überall dieselbe volle Bezeichnung und einmal der Satz, dass es genau einen gibt."""
    text = ohne_halter(text, name)
    if _muster(aussehen).search(text):   # schon einmal angewendet
        return text
    text = _muster(name).sub(lambda _: aussehen, text)
    satz = f"Exactly one {aussehen} exists in the whole scene. "
    kopf = re.match(r"\s*\[Shot 1\](?: At 00:00\.000,)?\s*", text)
    start = kopf.end() if kopf else 0
    for marke in (steckbrief.MARKE, steckbrief.MARKE_ORT, steckbrief.MARKE_NEBEN, steckbrief.MARKE_DINGE):
        i = text.find(marke, start)
        if i >= 0:
            e = text.find(". ", i)
            start = max(start, e + 2 if e >= 0 else start)
    return text[:start] + satz + text[start:]


def anwenden(projekt: dict, name: str, aussehen: str) -> list[int]:
    """Neue Prompts für alle Clips mit diesem Gegenstand bereitlegen. Rendert nichts. Rückgabe: Clip-Nummern."""
    name = " ".join(str(name or "").split()).strip(" .").lower()
    aussehen = re.sub(r"^(?:(?:a|an|the|one)\s+)?(?:single\s+)?", "", " ".join(str(aussehen or "").split()).strip(" ."), flags=re.I)
    if not name or not aussehen or aussehen.lower() == name:
        raise ValueError("Bitte Gegenstand wählen und sein Aussehen beschreiben, zum Beispiel „gebogenes Ochsenhorn mit Silberrand“.")
    if re.search(r"[.;\[\]]", aussehen):
        raise ValueError("Bitte das Aussehen in einem kurzen Satzteil ohne Punkt beschreiben.")
    clips, bereit = [], projekt.setdefault("buehne_neu", {})
    for i in range(len(projekt.get("prompts") or [])):
        vorlage = nachdreh.vorlage(projekt, i)
        alt = vorlage.get("prompt") or _prompt(projekt, i)
        if not (_muster(name).search(alt) or _muster(aussehen).search(alt)):
            continue
        eintrag = {"prompt": ersetzen(alt, name, aussehen), "fertig": True,
                   "problem": f"The {name} must look like a {aussehen} in every shot."}
        ziel = projekt["nachdreh_vorlagen"] if str(i) in (projekt.get("nachdreh_vorlagen") or {}) else bereit
        ziel[str(i)] = eintrag
        clips.append(i + 1)
    if not clips:
        raise ValueError("Dieser Gegenstand kommt in keinem Prompt vor.")
    return clips
