"""Listet deutsche Texte in den String-Literalen des Skripts von static/index.html (seit v1.21).
Template-Literale werden mit {} an den ${...}-Stellen ausgegeben; verschachtelte Literale einzeln."""
from __future__ import annotations
import re, sys
from pathlib import Path

DEUTSCH = re.compile(r"[äöüßÄÖÜ„“]|\b(der|die|das|und|nicht|bitte|Bitte|ist|wird|noch|kein|keine|mit|für|oder|auf|ein|eine|Fehler|läuft|fertig|gespeichert|Speichern|prüfen|Bild|Bilder|zuerst|wählen|Neu|Alle|alle|Weiter|Zurück|Datei|Ordner|Minuten|Hinweis|Achtung|Abschnitt|Abschnitte|Zeit|Länge|Titel|Szene|Stimme|Figur|Ort|Fassung|Nachdreh|Laden|Ansehen|anhören|gerendert|Auftrag|Antwort|kopiert|Kopieren|Schritt|wartet|Vorschau|Löschen|löschen|öffnen|geöffnet|Projekt|gewählt|Sekunden|Sek)\b")
AUS = []

def code(js, i, ende_zeichen=None):
    n = len(js)
    tiefe = 0
    while i < n:
        c = js[i]
        if js.startswith("//", i):
            j = js.find("\n", i); i = n if j < 0 else j; continue
        if js.startswith("/*", i):
            j = js.find("*/", i + 2); i = n if j < 0 else j + 2; continue
        if c in "'\"":
            i = einfach(js, i); continue
        if c == "`":
            i = vorlage(js, i); continue
        if ende_zeichen and c == "{":
            tiefe += 1
        elif ende_zeichen and c == "}":
            if tiefe == 0:
                return i + 1
            tiefe -= 1
        i += 1
    return i

def einfach(js, i):
    q, j = js[i], i + 1
    while j < len(js) and js[j] != q:
        if js[j] == "\\": j += 1
        if js[j] == "\n": break
        j += 1
    AUS.append((js.count("\n", 0, i), js[i + 1:j]))
    return j + 1

def vorlage(js, i):
    j, teile, akt = i + 1, [], ""
    while j < len(js) and js[j] != "`":
        if js[j] == "\\":
            akt += js[j:j + 2]; j += 2; continue
        if js.startswith("${", j):
            akt += "{}"
            j = code(js, j + 2, "}")
            continue
        akt += js[j]; j += 1
    AUS.append((js.count("\n", 0, i), akt))
    return j + 1

if __name__ == "__main__":
    t = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf-8")
    start = t.index("<script>", t.index('versionen.js')) + 8
    js = t[start:t.index("</script>", start)]
    basis = t.count("\n", 0, start) + 1
    code(js, 0)
    von, bis = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 10**9)
    for z, lit in AUS:
        z += basis
        if von <= z <= bis and DEUTSCH.search(re.sub(r"<[^>]+>|\{\}", " ", lit)):
            print(f"{z}\t{lit}")
