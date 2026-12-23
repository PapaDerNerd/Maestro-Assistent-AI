"""Listet deutsche Texte in den Python-Dateien, die in der Oberflaeche landen koennen (seit v1.21.2).
f-Strings werden mit {} an den Platzhaltern ausgegeben. Docstrings und Kommentare werden uebersprungen."""
from __future__ import annotations
import ast, re, sys
from pathlib import Path

DEUTSCH = re.compile(r"[äöüßÄÖÜ„“]|\b(der|die|das|und|nicht|bitte|Bitte|ist|wird|noch|kein|keine|mit|für|fuer|oder|auf|ein|eine|zuerst|läuft|laeuft|fertig|gespeichert|Fehler|Projekt|Clip|Clips|Bild|Datei|Ordner|Minuten|Sekunden|Hinweis|Abschnitt|Szene|Nachdreh|Auftrag|gerendert|wartet|Plan|erstellt|Std|Min|ca\.|aus|von|neu|Schnitt|Video|Song|hat|haben|sind|wurde|wurden|werden|kann|konnte|jetzt|nur|auch|schon|dann|wenn|nach|vor|bei|zum|zur|im|vom|den|dem|des|sich|einen|einem|einer|verstanden|erkannt|gefunden|gestartet|geladen|bereit|fehlt|keinen|alle|ohne|unter|über|zwischen)\b")
AUSLASSEN = {"tests", "werkzeuge", "whisper-env", "cuda-libs"}

def texte(datei: Path):
    baum = ast.parse(datei.read_text(encoding="utf-8"))
    doc = set()
    for k in ast.walk(baum):
        if isinstance(k, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and k.body \
                and isinstance(k.body[0], ast.Expr) and isinstance(getattr(k.body[0], "value", None), ast.Constant):
            doc.add(id(k.body[0].value))
    innen = set()
    for k in ast.walk(baum):
        if isinstance(k, ast.JoinedStr):
            for w in k.values:
                innen.add(id(w))
    for k in ast.walk(baum):
        if isinstance(k, ast.Constant) and isinstance(k.value, str) and id(k) not in doc and id(k) not in innen:
            yield k.lineno, k.value
        elif isinstance(k, ast.JoinedStr):
            s = "".join(w.value if isinstance(w, ast.Constant) else "{}" for w in k.values)
            yield k.lineno, s

# Dateien/Texte, die nicht in der Oberflaeche landen (KI-Anweisungen, Programmstart, Code-Werte)
NICHT_UI_DATEIEN = {"bildgruppen.py", "konzept.py", "briefing.py", "drehbuch.py", "sprache.py", "claude_bruecke.py", "app.py", "umgebung.py", "kurzregie.py", "eingaben_en.py",
                    "zufall.py"}   # Drehbuchtexte stehen dort in beiden Sprachen
NICHT_UI_TEXTE = {"nur", "einer", "neu", "laeuft", "aus", "fertig", "kein", "keine", "mit", "von", "gespeichert", ".neu", "--kein-browser",
                  "[aus]", "Clip", "Projekt", "zeitüberschreitung", "der KI", "„{}“", '"„“ ', '"„“”*', "Szene {}", "Clip {}"}


def ui_texte(basis: Path) -> list[tuple[str, int, str]]:
    """Deutsche Texte aus den Python-Dateien, die als Meldung/Fehler/Tabelle in der Oberflaeche landen koennen.
    Platzhalter: {} (f-Strings) bzw. \\1 (Regex-Ersetzungen in deutsch.py) -> {}."""
    aus, gesehen = [], set()
    for d in sorted(basis.glob("*.py")):
        if d.name in NICHT_UI_DATEIEN:
            continue
        for z, s in texte(d):
            if not DEUTSCH.search(s) or len(s.strip()) < 2 or s in NICHT_UI_TEXTE:
                continue
            if "\\b" in s or "[^" in s or s.startswith(("Video:.*", "concat=", "[äöüß]", "(,?", "[A-Za-z")):
                continue
            if d.name in ("nachdreh.py", "steckbrief.py") and s.startswith(("Hallo", "\n\n===")):
                continue
            s = re.sub(r"\\[1-9]", "{}", s)
            if s not in gesehen:
                gesehen.add(s)
                aus.append((d.name, z, s))
    return aus


if __name__ == "__main__":
    basis = Path(__file__).resolve().parent.parent
    dateien = [Path(a) for a in sys.argv[1:]] or sorted(p for p in basis.glob("*.py"))
    for d in dateien:
        for z, s in texte(d):
            if DEUTSCH.search(s) and not s.startswith(("SELECT", "http")) and len(s.strip()) > 1:
                print(f"{d.name}:{z}\t{s!r}")
