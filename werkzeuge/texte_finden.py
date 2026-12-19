"""Findet die uebersetzbaren Texte in static/index.html (seit v1.21).

Gleiche Regeln wie die Laufzeit-Uebersetzung in static/sprache.js:
- Ein Element, dessen Inhalt nur aus Text und Auszeichnungen (b, i, em, strong, br, code, a, span, small, u, kbd, sup)
  besteht und kein Kind mit id hat, ist EINE Einheit; Schluessel = Inhalt mit Tags ohne Attribute, Leerraum
  zusammengefasst.
- Sonst zaehlt jeder einzelne Textknoten.
- Dazu die Attribute placeholder, title, aria-label.
Aufruf: python werkzeuge/texte_finden.py [von_zeile bis_zeile]
"""
from __future__ import annotations

import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

INLINE = {"b", "i", "em", "strong", "br", "code", "a", "span", "small", "u", "kbd", "sup"}
VOID = {"br", "img", "input", "meta", "link", "hr", "source", "wbr"}
ATTRS = ("placeholder", "title", "aria-label")


def leer(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def hat_text(t: str) -> bool:
    return bool(re.search(r"[A-Za-zÄÖÜäöüß]", t))


class Knoten:
    def __init__(self, tag, attrs, zeile):
        self.tag, self.attrs, self.kinder, self.zeile = tag, dict(attrs), [], zeile


class Baum(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.wurzel = Knoten("root", {}, 0)
        self.stapel = [self.wurzel]

    def handle_starttag(self, tag, attrs):
        k = Knoten(tag, attrs, self.getpos()[0])
        self.stapel[-1].kinder.append(k)
        if tag not in VOID:
            self.stapel.append(k)

    def handle_startendtag(self, tag, attrs):
        self.stapel[-1].kinder.append(Knoten(tag, attrs, self.getpos()[0]))

    def handle_endtag(self, tag):
        for i in range(len(self.stapel) - 1, 0, -1):
            if self.stapel[i].tag == tag:
                del self.stapel[i:]
                return

    def handle_data(self, data):
        self.stapel[-1].kinder.append(data)


def einheit(k: Knoten) -> bool:
    def ok(n):
        if isinstance(n, str):
            return True
        if n.tag not in INLINE or "id" in n.attrs:
            return False
        return all(ok(c) for c in n.kinder)
    return any(not isinstance(c, str) for c in k.kinder) and all(ok(c) for c in k.kinder)


def kanon(k) -> str:
    if isinstance(k, str):
        return k
    innen = "".join(kanon(c) for c in k.kinder)
    return f"<{k.tag}>" if k.tag in VOID else f"<{k.tag}>{innen}</{k.tag}>"


def texte(k: Knoten, aus: list, von: int, bis: int):
    if k.tag in ("script", "style"):
        return
    if von <= k.zeile <= bis:
        for a in ATTRS:
            if hat_text(k.attrs.get(a) or ""):
                aus.append((k.zeile, leer(k.attrs[a])))
    if k.tag != "root" and einheit(k):
        s = leer("".join(kanon(c) for c in k.kinder))
        if hat_text(re.sub(r"<[^>]+>", "", s)) and von <= k.zeile <= bis:
            aus.append((k.zeile, s))
        return
    for c in k.kinder:
        if isinstance(c, str):
            if hat_text(c) and von <= k.zeile <= bis:
                aus.append((k.zeile, leer(c)))
        else:
            texte(c, aus, von, bis)


def finden(datei: Path, von=0, bis=10**9) -> list[tuple[int, str]]:
    b = Baum()
    b.feed(datei.read_text(encoding="utf-8"))
    aus = []
    texte(b.wurzel, aus, von, bis)
    return aus


if __name__ == "__main__":
    d = Path(__file__).resolve().parent.parent / "static" / "index.html"
    von, bis = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 10**9)
    gesehen = set()
    for z, t in finden(d, von, bis):
        if t not in gesehen:
            gesehen.add(t)
            print(f"{z}\t{t}")
