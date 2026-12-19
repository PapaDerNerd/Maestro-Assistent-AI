"""Baut static/sprache/en_seite.js aus werkzeuge/uebersetzung_seite.tsv (seit v1.21) und
static/sprache/en_server.js aus werkzeuge/uebersetzung_server.tsv (seit v1.21.2).
Aufruf: python werkzeuge/en_bauen.py   (danach pruefen die Tests, ob jeder Text uebersetzt ist)

Server-Texte: {} sind Platzhalter (der Reihe nach; {2} im Englischen = zweiter). Texte, die mit Leerzeichen, ')' ,
',' oder '.' beginnen, sind Schluss-Stuecke; Texte, die mit Leerzeichen, ': ', '(' oder Zeilenumbruch enden,
sind Anfangs-Stuecke eines laengeren Textes. Daraus werden Muster fuer static/sprache.js."""
from __future__ import annotations
import json
import re
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent
QUELLE = BASIS / "werkzeuge" / "uebersetzung_seite.tsv"
ZIEL = BASIS / "static" / "sprache" / "en_seite.js"
QUELLE_SERVER = BASIS / "werkzeuge" / "uebersetzung_server.tsv"
ZIEL_SERVER = BASIS / "static" / "sprache" / "en_server.js"


def laden() -> dict:
    d = {}
    for z in QUELLE.read_text(encoding="utf-8").splitlines():
        if not z.strip() or z.startswith("#") or "\t" not in z:
            continue
        de, en = z.split("\t", 1)
        d[de] = de if en == "=" else en.replace("\\n", "\n")
    return d


def server_laden() -> list[tuple[str, str]]:
    aus = []
    for z in QUELLE_SERVER.read_text(encoding="utf-8").splitlines():
        if not z.strip() or z.startswith("#") or "\t" not in z:
            continue
        de, en = z.split("\t", 1)
        if en.strip() == "-":
            continue
        aus.append((de.replace("\\n", "\n"), en.replace("\\n", "\n")))
    return aus


def _muster(de: str, en: str):
    """-> ("text", de, en) fuer feste Texte oder ("muster", regex, ersetzung)."""
    anfang = de.startswith((" ", ")", ",", ".")) and not de.startswith("...")
    ende = de.endswith((" ", "(", "\n")) or de.endswith(": ")
    if anfang:
        de, en = "{}" + de, "{}" + en
    if ende:
        de, en = de.rstrip(" \n") + "{}", en.rstrip(" \n") + (" {}" if not en.rstrip(" \n").endswith("(") else "{}")
    if "{}" not in de:
        return ("text", de, en)
    teile = de.split("{}")
    rx = ""
    for i, t in enumerate(teile):
        rx += re.escape(t)
        if i < len(teile) - 1:
            letzte = i == len(teile) - 2 and teile[-1] == ""
            rx += r"\s*(.*)" if (ende and letzte) else ("(.*)" if letzte else ("(.*?)" if (anfang and i == 0) else "(.+?)"))
    zaehler = [0]

    def ersetze(m):
        if m.group(1):
            return "$" + m.group(1)
        zaehler[0] += 1
        return "$" + str(zaehler[0])
    return ("muster", rx.replace("\\ ", " "), re.sub(r"\{(\d?)\}", ersetze, en))


def server_bauen() -> int:
    feste, muster = {}, []
    for de, en in server_laden():
        art, a, b = _muster(de, en)
        if art == "text":
            feste[a] = b
        else:
            muster.append([a, b])
    # laengere Muster zuerst, damit allgemeine (z. B. "{} Min") nicht vorher greifen
    muster.sort(key=lambda m: -len(re.sub(r"\(\.[*+]\??\)", "", m[0])))
    ZIEL_SERVER.write_text("// Automatisch erzeugt aus werkzeuge/uebersetzung_server.tsv (werkzeuge/en_bauen.py) – nicht von Hand ändern.\n"
                           "window.SPR_EN = Object.assign(window.SPR_EN || {}, " + json.dumps(feste, ensure_ascii=False, indent=0) + ");\n"
                           "window.SPR_MUSTER = (window.SPR_MUSTER || []).concat(" + json.dumps(muster, ensure_ascii=False, indent=0) + ");\n",
                           encoding="utf-8")
    return len(feste) + len(muster)


def bauen() -> int:
    d = laden()
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text("// Automatisch erzeugt aus werkzeuge/uebersetzung_seite.tsv (werkzeuge/en_bauen.py) – nicht von Hand ändern.\n"
                    "window.SPR_EN = Object.assign(window.SPR_EN || {}, " + json.dumps(d, ensure_ascii=False, indent=0) + ");\n",
                    encoding="utf-8")
    return len(d)


if __name__ == "__main__":
    print(bauen(), "Eintraege Seite,", server_bauen(), "Eintraege Server")
