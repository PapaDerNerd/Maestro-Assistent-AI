"""Regie-Konzept: Gesamtidee fuer das Video, bevor die einzelnen Shot-Prompts entstehen."""
from __future__ import annotations

import json
import re

import drehbuch
import planer
import suno

KONZEPT_SCHEMA = {
    "type": "object",
    "properties": {
        "grundidee": {"type": "string"},
        "story_bogen": {"type": "string"},
        "look": {"type": "string"},
        "orte": {"type": "array", "maxItems": 5, "items": {"type": "string"}},
        "figuren": {"type": "array", "maxItems": 8, "items": {"type": "object", "properties": {
            "name": {"type": "string"}, "beschreibung": {"type": "string"}}, "required": ["name", "beschreibung"]}},
        "motive": {"type": "array", "maxItems": 14, "items": {"type": "string"}},
        "shots": {"type": "array", "items": {"type": "object", "properties": {
            "nr": {"type": "integer"}, "idee": {"type": "string"}}, "required": ["nr", "idee"]}},
    },
    "required": ["grundidee", "story_bogen", "look", "orte", "figuren", "motive", "shots"],
}

SYSTEM_MUSIK = """Du bist ein erfahrener Musikvideo-Regisseur. Entwickle ein Regie-Konzept fuer ein KI-Musikvideo.
Ein gutes Musikvideo hat eine klare Grundidee, einen Spannungsbogen ueber den Song, wenige feste Orte,
einen einheitlichen Look und wiederkehrende Motive: Der Refrain bekommt jedes Mal ein wiedererkennbares
Bildmotiv, Strophen erzaehlen die Geschichte weiter, Instrumentalstellen zeigen Atmosphaere oder Performance.
Halte dich an die gesungenen Zeilen je Shot, wenn sie angegeben sind. Kein Text im Bild.
Bei vorgegebenen Szenen haben diese Vorrang vor abweichenden Story-Ideen. Keine neue Pointe,
kein zusaetzliches Ende. Positionen und Aussehen beibehalten. Jedes Requisit existiert einmal.
Greifen nach einem Gegenstand ist keine Uebergabe. Nur eine sichtbare Uebergabe wechselt den Besitzer.
Jede Figur hat nur zwei Haende: Wer ein Instrument spielt, haelt nichts anderes. Glas oder Mikrofon stehen dann ab.
Jedes Requisit bekommt in motive ein festes Aussehen mit Form und Material und einen festen Platz.
Nur Orte verwenden, fuer die es ein Ortsbild oder einen Wunsch im Briefing gibt. Jede Shot-Idee ist anders.
Singen mit Mikrofon, Trinken und Spielen auf verschiedene Shots verteilen und das Ablegen zeigen.
Figuren sind nur Personen oder Wesen; Orte und Motive als kurze Stichworte. Der Hoehepunkt kommt am Schluss.
Bei Hochformat (9:16): Bildideen fuer ein hohes Bild – wenige aufrechte Figuren, Tiefe statt breiter Reihen.
Schreibe auf Deutsch, knapp und bildhaft. Fuer JEDEN Shot genau eine Idee (1-2 Saetze)."""

SYSTEM_FILM = """Du bist ein erfahrener Kurzfilm-Regisseur. Entwickle ein Regie-Konzept fuer einen KI-Kurzfilm.
Klarer Anfang, Mitte und Ende; wenige feste Orte; einheitlicher Look; Figuren bleiben im Aussehen gleich.
Verteile die Szenen des Nutzers sinnvoll auf die Shots. Dialoge stehen fest (vom Nutzer) und werden automatisch
eingesetzt: plane die Shot-Idee so, dass der Sprecher gut zu sehen ist; erfinde keine Dialoge.
Figuren sind nur Personen oder Wesen; Orte als kurze Stichworte.
In motive nur ausdrücklich genannte Requisiten. Je Objekt eine Zeile "Gegenstand = a single fixed English name: Anfangsposition → nächste Position → Endposition".
Nur sichtbare Bewegungen, keine Körpermerkmale. Nach etwas greifen ist keine Übernahme.
Bei Hochformat (9:16): Bildideen fuer ein hohes Bild – wenige aufrechte Figuren, Tiefe statt breiter Reihen.
Schreibe auf Deutsch, knapp und bildhaft. Fuer JEDEN Shot genau eine Idee (1-2 Saetze)."""


def shot_infos(projekt: dict, fenster: list[dict]) -> list[dict]:
    """Was ueber jeden Shot bekannt ist: Zeit, Abschnitt, gesungene Zeilen, Szene."""
    ausrichtung = (projekt.get("ausrichtung") or {}).get("zeilen")
    szenen = planer.szenen_liste(projekt.get("szenen", ""), planer.namen(projekt)) if projekt.get("art") == "kurzfilm" else []
    dialog_plan = projekt.get("dialog_plan") or {}
    infos = []
    for f in fenster:
        s, e = float(f.get("start_seconds") or 0), float(f.get("end_seconds") or 0)
        lied = suno.fuer_fenster(ausrichtung, s, e)
        nummern, szene = planer.szenen_fuer_shot(szenen, f["index"], len(fenster), projekt.get("szenen_plan")) if szenen else ("", "")
        infos.append({
            "nr": f["index"], "zeit": f"{s:.1f}-{e:.1f} s",
            "maestro_abschnitt": f.get("section_label") or "", "energie": f.get("energy") or "",
            "suno_abschnitt": ", ".join(lied["abschnitte"]), "zeilen": lied["zeilen"],
            "zeilen_geschaetzt": lied.get("geschaetzt", False),
            "szene_nr": nummern, "szene": szene,
            "dialoge": [drehbuch.zeilentext(d) for d in dialog_plan.get(str(f["index"])) or []],
        })
    return infos


def _figuren(projekt: dict) -> str:
    import bausteine
    return "\n".join(filter(None, (planer.figuren_text(projekt) or "keine Referenzbilder", bausteine.plan_text(projekt))))


def schwaechen(k: dict, projekt: dict) -> list[str]:
    """Woran ein schwaches Konzept zu erkennen ist (Musikvideo). Anlass: „Skal to the Gods“ mit qwen3:8b am 26.12.2026."""
    if projekt.get("art") == "kurzfilm" or not k:
        return []
    aus, gruppen = [], {}
    for s in k.get("shots") or []:
        kern = re.sub(r"\W+", " ", str(s.get("idee") or "").lower()).strip()
        if kern:
            gruppen.setdefault(kern, []).append(s.get("nr"))
    for nummern in gruppen.values():
        if len(nummern) > 1:
            aus.append(f"Dieselbe Idee in Clip {', '.join(map(str, nummern))}.")
    leer = [s.get("nr") for s in k.get("shots") or [] if not str(s.get("idee") or "").strip()]
    if leer:
        aus.append(f"Keine Idee für Clip {', '.join(map(str, leer))}.")
    bilder = sum(b.get("rolle") == "scene" for b in projekt.get("bilder") or [])
    if bilder and len(k.get("orte") or []) > bilder:
        aus.append(f"{len(k['orte'])} Orte im Konzept, aber nur {bilder} Ortsbild{'er' if bilder > 1 else ''}. H3 erfindet die übrigen.")
    hand = [s.get("nr") for s in k.get("shots") or [] if re.search(r"\b(?:hält|schwenkt|holds?)\b", str(s.get("idee")), re.I)
            and re.search(r"\bHände sind frei|\bfreie[nr]? Hände|\bhands (?:are )?free", str(s.get("idee")), re.I)]
    if hand:
        aus.append(f"Hält etwas und hat zugleich freie Hände: Clip {', '.join(map(str, hand))}.")
    return aus


def ohne_aussehen(k: dict) -> list[str]:
    """Bewegte Requisiten, die nur beim Namen genannt sind („a single drinking horn“)."""
    aus = []
    for m in (k or {}).get("motive") or []:
        t = re.search(r"=\s*(?:a |an |one )?single ([A-Za-z -]+?)\s*:(.*)", str(m), re.I)
        if t and len(t.group(1).split()) <= 2 and re.search("→|->", t.group(2)):
            aus.append(str(m).partition("=")[0].strip())
    return aus


def erstellen(ollama, projekt: dict, infos: list[dict], maengel: list[str] = ()) -> dict:
    film = projekt.get("art") == "kurzfilm"
    sz = projekt.get("suno") or {}
    teile = [f"PROJEKT: {projekt.get('name', '')} ({'Kurzfilm' if film else 'Musikvideo'}, Format {projekt.get('format', '16:9')})",
             f"BRIEFING / STORY:\n{projekt.get('briefing') or '-'}",
             f"FIGUREN / REFERENZBILDER: {_figuren(projekt)}"]
    if sz.get("style"):
        teile.append(f"MUSIKSTIL (Suno-Style, als Hinweis fuer Look und Schnitttempo): {sz['style']}")
    if film:
        szenen = planer.szenen_liste(projekt.get("szenen", ""), planer.namen(projekt))
        teile.append("SZENEN DES NUTZERS:\n" + ("\n".join(f"{i}. {t}" for i, t in enumerate(szenen, 1)) or "- keine, selbst erfinden"))
    elif not projekt.get("ausrichtung") and sz.get("zeilen"):
        teile.append("LIEDTEXT (ohne Zeitmarken):\n" + "\n".join(
            f"[{z['abschnitt']}] {z['text']}" for z in sz["zeilen"])[:3000])
    zeilen = []
    for i in infos:
        teil = f"Shot {i['nr']} ({i['zeit']})"
        if i["suno_abschnitt"] or i["maestro_abschnitt"]:
            teil += f" Abschnitt: {i['suno_abschnitt'] or i['maestro_abschnitt']}"
        if i["energie"]:
            teil += f", Energie: {i['energie']}"
        if i["zeilen"]:
            teil += (" | gesungen (Zeit geschaetzt): " if i.get("zeilen_geschaetzt") else " | gesungen: ") + " / ".join(i["zeilen"])
        if i["szene"]:
            teil += f" | Szene {i['szene_nr']}: {i['szene']}"
        if i.get("dialoge"):
            teil += " | Dialog (steht fest, wird automatisch eingesetzt): " + " / ".join(i["dialoge"])
        zeilen.append(teil)
    if not film:
        teile.append("Entwickle aus Liedtext, Abschnitt und vorhandener Energie einen sichtbaren Spannungsbogen. "
                     "Pro Shot eine konkrete Bewegung und eine passende Kameraführung. Bei wiederkehrendem Refrain "
                     "das Motiv sichtbar weiterentwickeln. Ruhige Passagen dürfen Pausen enthalten. "
                     "Keine Beats oder Audioereignisse erfinden. Vorgaben des Nutzers haben Vorrang.")
    teile.append("SHOTS (Reihenfolge und Laenge legt Maestro fest):\n" + "\n".join(zeilen))
    teile.append(f"Gib fuer alle {len(infos)} Shots je eine Idee zurueck (nr 1 bis {len(infos)}).")
    if maengel:
        teile.append("DER ERSTE ENTWURF HATTE DIESE FEHLER. Vermeide sie:\n- " + "\n- ".join(maengel))
    ergebnis = ollama.json_chat(SYSTEM_FILM if film else SYSTEM_MUSIK, "\n\n".join(teile), KONZEPT_SCHEMA,
                                temperatur=0.8, max_ausgabe=4096)
    return requisiten(bereinigen(ergebnis, len(infos)), projekt)


def requisiten(k, projekt):
    """Filmrequisiten mit Textbeleg, explizite Verläufe haben Vorrang."""
    import re
    if projekt.get("art") != "kurzfilm":
        return k
    quelle = "\n".join(projekt.get(key) or "" for key in ("szenen", "briefing"))
    quelle = re.sub(r"(?im)^(?![^\n]*(?:→|->))[ \t]*[\w-]+:.*?$", "", quelle)
    liste = {}
    for zeile in quelle.splitlines() + k.get("motive", []):
        ding, _, verlauf = zeile.partition(":")
        ding = ding.strip()
        if not ding or len(ding.split()) > 6 or not re.search(r"→|->", verlauf):
            continue
        wort = ding.lower().split()[-1]
        if (len(wort) < 3 or wort not in quelle.lower() or re.search(
                r"\b(mit|with|arm\w*|muskeln|hands?|hände|augen|eyes|hair|haare|beine)\b", ding, re.I)):
            continue
        if re.search(r"\b(?:kein\w*|ohne|no|never|without)\s+(?:\w+ ){0,3}" + re.escape(wort), quelle, re.I):
            continue
        teile = [t.strip() for t in re.split("→|->", verlauf) if t.strip()]
        if len(teile) >= 2:
            liste.setdefault(wort, ding + ": " + " → ".join(teile))
    for zeile in k.get("motive",[]):
        links=zeile.partition(":")[0]
        if "=" in links or re.match(r"^(?:a single|one) ",links,re.I):
            liste[links]=zeile
    # Positionsverlauf aus sichtbaren Handlungen ergänzen.
    for m in re.finditer(r"\b([A-ZÄÖÜ]\w*)\s+(?:steht [^.!?\n]*?\b)?hebt\s+(?:den|die|das|eine[nm]?)\s+"
                         r"((?:[a-zäöüß-]+\s+){0,5})([A-ZÄÖÜ][\w-]+)",quelle):
        import kontinuitaet
        n=m[3].lower()
        key=kontinuitaet.ALIAS.get(n,n)
        typ=kontinuitaet.DINGE.get(key,(m[3],))[0]
        if any("=" in x and n in x.partition("=")[0].lower() for x in liste.values()):
            continue
        if key in liste or n in liste:
            continue
        start=re.search(r"\b(Theke|Tisch|Regal|Boden|Bank)\b",quelle)
        stationen=([start[0]] if start else [])+[m[1]+"s Hand"]
        for nimmt in re.finditer(r"\b([A-ZÄÖÜ]\w*) (?:übernimmt|nimmt|erhält)\b([^.!?\n]*)",quelle[m.end():]):
            if (n in nimmt[2].lower() or any(n.endswith(w) and re.search(r"\b"+re.escape(w)+r"\b",nimmt[2],re.I)
                    for w in kontinuitaet.ALIAS) or key in kontinuitaet.DINGE and kontinuitaet.wort(key).search(nimmt[2])
                    or re.match(r"\s+(?:ihn|sie|es)\b",nimmt[2])) and nimmt[1]!=m[1]:
                stationen.append(nimmt[1]+"s Hände")
        if len(stationen)>1:
            if re.search(r"\brot\w*\b",m[2]):
                typ=("rote " if m[2].startswith("einzige ") else "roter ")+typ
            liste[key]=typ+": "+" → ".join(stationen)
    import requisiten as props
    return dict(k, motive=props.motive(projekt,liste.values()))


def _figur(f) -> dict:
    """Figur als dict ({name, beschreibung}) oder Text ("Tom: frecher Typ") annehmen."""
    if isinstance(f, dict):
        return {"name": str(f.get("name") or "").strip(), "beschreibung": str(f.get("beschreibung") or "").strip()}
    teile = str(f or "").split(":", 1)
    return {"name": teile[0].strip()[:60], "beschreibung": teile[1].strip() if len(teile) > 1 else ""}


def bereinigen(k: dict, anzahl: int) -> dict:
    ideen = {}
    for s in k.get("shots") or []:
        try:
            ideen[int(s.get("nr"))] = str(s.get("idee") or "").strip()
        except (TypeError, ValueError):
            continue
    return {
        "grundidee": str(k.get("grundidee") or "").strip(),
        "story_bogen": str(k.get("story_bogen") or "").strip(),
        "look": str(k.get("look") or "").strip(),
        "orte": [str(o).strip() for o in k.get("orte") or [] if str(o).strip()],
        "figuren": [_figur(f) for f in k.get("figuren") or [] if _figur(f)["name"]],
        "motive": [str(m).strip() for m in k.get("motive") or [] if str(m).strip()],
        "shots": [{"nr": n, "idee": ideen.get(n, "")} for n in range(1, anzahl + 1)],
    }


def als_text(k: dict) -> str:
    """Kompakte Fassung fuer die Shot-Prompts."""
    if not k:
        return ""
    figuren = "; ".join(f"{f['name']}: {f['beschreibung']}" for f in k.get("figuren", []))
    return "\n".join(x for x in [
        f"Core idea: {k.get('grundidee', '')}",
        f"Story arc: {k.get('story_bogen', '')}",
        f"Look (colors, light, camera, editing): {k.get('look', '')}",
        f"Locations: {', '.join(k.get('orte', []))}" if k.get("orte") else "",
        f"Characters: {figuren}" if figuren else "",
        f"Recurring motifs / prop positions in order (move only through visible action): {', '.join(k.get('motive', []))}" if k.get("motive") else "",
    ] if x)


def shot_idee(k: dict, nr: int) -> str:
    for s in (k or {}).get("shots", []):
        if s.get("nr") == nr:
            return s.get("idee", "")
    return ""


def json_kurz(k: dict) -> str:
    return json.dumps(k, ensure_ascii=False)
