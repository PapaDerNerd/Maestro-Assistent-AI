"""Prompt-Check vor der Freigabe (seit 1.2.0).

Sucht im fertigen H3-Prompt nach Stellen, die bei bisherigen Renders zu Fehlern gefuehrt haben.
Jede Warnung: {"stufe": "rot"|"gelb", "text": deutsch, "fund": Kurzangabe, "stellen": [exakte Textstellen im Prompt]}.
Rot = sehr wahrscheinlich ein Fehler, gelb = Risiko.
"""
from __future__ import annotations

import re

SPRECHTEMPO = 2.8

def _verneinte_anordnung(regel, treffer):
    return regel == "nebeneinander" and re.search(
        r"\b(?:never|not|no|avoid|without|don't)\s+(?:(?:stand|sit|standing|sitting|positioned|placed|directly)\s+){0,2}$",
        treffer.string[:treffer.start()], re.I)


REGELN = [
    # (regel, stufe, nur_hochformat, muster, erklaerung)
    ("nebeneinander", "gelb", True, r"\b(next to (him|her|each other|them)|side[\s-]+by[\s-]+side|beside each other|shoulder to shoulder|"
                   r"lined up|in a (row|line)|row of|panoram\w*|wide (establishing )?shot|tracks? (sideways|laterally)|"
                   r"lateral\w*|pans? (across|along))\b",
     "Personen nebeneinander / breite Szene im Hochformat – H3 kippt dann oft das ganze Bild. Besser: voreinander in der Tiefe oder über die Schulter."),
    ("stimmen", "gelb", False, r"\b(murmur\w*|chatter\w*|voices|crowd noise|background conversation\w*|whisper\w*)\b",
     "Stimmen/Gemurmel außerhalb eines Dialogs – H3 erfindet dafür unverständliches Gerede oder zusätzliche Personen."),
    ("lippen", "gelb", False, r"\b(lips? (form|move|part)\w*|mouths? (form|move)\w*|mouths? the words|silently says)\b",
     "Lippenbewegung ohne Dialogzeile – führt oft zu Gemurmel."),
    ("schrift", "gelb", False, r"\b(text (appears|reads|says)|sign (reads|says)|caption|subtitle|lettering|title appears|written on|"
                    r"words? appears?|logo)\b",
     "Schrift im Bild – H3 erzeugt Buchstabensalat. Besser Titelkarte oder „✎ Text einblenden“."),
    ("kamera", "gelb", False, r"\b(camera (rolls?|tilts? (sideways|to the side)|rotates?|spins?|flips?|turns? (upside|sideways))|dutch angle|"
                    r"360|upside[- ]down|rotat\w* (the )?(frame|image|view)|zooms? in on (her|his|the) hands?)\b",
     "Gedrehte/gekippte Kamera – im Hochformat besonders riskant."),
    ("person", "gelb", False, r"\b(a|another|the|two|three) (woman|man|girl|boy|guy|lady|stranger|bartender|waitress|waiter|guest|"
                    r"person|people|crowd|friend)s?\b",
     "Unbenannte Person im Bild – H3 erzeugt eine zusätzliche Figur. Gewollt? Sonst die Figur mit Namen nennen."),
]

DEUTSCH = re.compile(r"\b(der|die|das|den|dem|des|und|ist|nicht|mit|sich|ihre?|seine?|wird|eine[mnrs]?|ein|auf|zu|im|sie|er|von|aus|bei)\b", re.I)


def _ohne_dialog(prompt: str) -> str:
    return re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S)


def namen_entdoppeln(prompt: str, figuren: list[str] | None) -> tuple[str, int]:
    """Mehrfach angehaengte Namensteile zusammenfassen: 'Chris Santa ohne Brille Santa ohne Brille' -> 'Chris Santa ohne Brille'.
    (Folge eines Fehlers bis v1.16.2: die Namenskorrektur hielt den Anfang eines mehrteiligen Namens fuer abgeschnitten.)"""
    anzahl = 0
    for n in figuren or []:
        teile = (n or "").split(None, 1)
        if len(teile) < 2:
            continue
        erstes, rest = teile
        muster = re.compile(rf"\b{re.escape(erstes)}(?:\s+{re.escape(rest)}){{2,}}(?![\w'’-])", re.I)
        prompt, k = muster.subn(n, prompt or "")
        anzahl += k
    return prompt, anzahl


def _voller_name_ab(text: str, pos: int, namen: list[str]) -> bool:
    """Steht an dieser Stelle ein vollstaendiger (auch mehrteiliger) Figurenname?"""
    return any(re.match(rf"{re.escape(n)}(?![\w'’-])", text[pos:], re.I) for n in namen)


def namen_stellen(prompt: str, figuren: list[str] | None) -> list[tuple[str, str]]:
    """Abgeschnittene/verstuemmelte Figurennamen finden, z. B. 'MrMc' statt 'MrMcRap'. -> [(fund, richtiger_name)]"""
    funde = []
    namen = [n for n in (figuren or []) if n and len(n) >= 4]
    sauber = re.sub(r"<d>.*?</d>", " ", prompt or "", flags=re.S)
    for m in re.finditer(r"\b[A-Z][\w'’-]{2,}\b", sauber):
        wort = m.group(0)
        if any(wort.lower() == n.lower() for n in namen) or _voller_name_ab(sauber, m.start(), namen):
            continue
        for n in namen:
            # echter Anfang des Namens (mind. 3 Zeichen, mind. 2 fehlen) oder Name ohne letzte Buchstaben
            if len(wort) <= len(n) - 2 and n.lower().startswith(wort.lower()) and len(wort) >= 3 \
                    and not any(wort.lower() == x.lower() for x in namen):
                funde.append((wort, n))
                break
    return funde


def namen_reparieren(prompt: str, figuren: list[str] | None) -> tuple[str, list[dict]]:
    aenderungen = []
    prompt, k = namen_entdoppeln(prompt, figuren)
    if k:
        aenderungen.append({"regel": "name", "alt": "doppelte Namensteile", "neu": f"{k}× zusammengefasst"})
    for alt, neu in dict(namen_stellen(prompt, figuren)).items():
        rest = neu[len(alt):] if neu.lower().startswith(alt.lower()) else ""
        schutz_rest = rf"(?!{re.escape(rest)})" if rest.strip() else ""
        prompt = re.sub(rf"\b{re.escape(alt)}\b(?![\w'’-]){schutz_rest}", neu, prompt)
        aenderungen.append({"regel": "name", "alt": alt, "neu": neu})
    return prompt, aenderungen


def pruefen(prompt: str, dauer: float = 10.0, format_: str = "", figuren: list[str] | None = None,
            steckbriefe: dict[str, str] | None = None, mikro_wahl: dict[str, str] | None = None,
            kein_mikro: bool = False, nebenfiguren: dict[str, str] | None = None,
            ortsplan: list[dict] | None = None, look: str = "", showlicht: tuple = ()) -> list[dict]:
    import steckbrief as sb
    import sprache
    import stil
    import planer
    prompt = planer.prueftext(prompt)
    warnungen: list[dict] = []
    funde = list(dict.fromkeys(f.lower() for f in stil.widersprueche(prompt, look)))   # v1.33.0
    if funde:
        warnungen.append({"regel": "stil", "stufe": "gelb", "fund": funde[0], "stellen": funde, "korrigierbar": True,
                          "text": f"Passt nicht zum gewählten Bild-Look „{stil.LOOKS[look][2 if sprache.englisch() else 1]}“: „{', '.join(funde)}“ – "
                                  "H3 mischt dann zwei Looks. 🔧 streicht die Angabe."})
    if showlicht and showlicht[0]:   # Test V; Test Z5: nur ausgeschlossene Arten, Behaltenes nicht erneut melden
        import licht
        lichter = licht.funde(prompt, *showlicht)
        if lichter:
            warnungen.append({"regel": "showlicht", "stufe": "gelb", "fund": lichter[0], "stellen": lichter, "einzeln": True,
                              "korrigierbar": bool(licht.streichen(prompt, figuren or [], *showlicht, alles=True)[1]),
                              "text": f"Disco- oder Neonlicht im Prompt („{', '.join(lichter)}“). Gewollt? Dann einfach so lassen. "
                                      "Sonst die Stelle ändern oder mit 🔧 den Satz streichen."})
    for teil, ding, soll in sb.seiten_konflikte(prompt, ortsplan or [])[:1]:   # v1.30.0
        warnungen.append({"regel": "seite_plan", "stufe": "rot", "fund": teil[:60], "stellen": [teil[:60]], "korrigierbar": False,
                          "text": f"Widerspruch zum Ortsplan: „{ding}“ steht laut Plan {'links' if soll == 'left' else 'rechts'} – "
                                  "H3 sieht das Ortsbild und den Text und stellt es mal hierhin, mal dorthin (Einer geht noch: "
                                  "Karussell in 10 Clips auf der falschen Seite). Beim Prüfen gleicht der Assistent die Seite an."})
    verwechslung = sb.requisit_verwechslung(prompt, nebenfiguren or {})
    if verwechslung:
        warnungen.append({"regel": "requisit_gleich", "stufe": "gelb", "fund": verwechslung, "stellen": [verwechslung],
                          "korrigierbar": False,
                          "text": f"Nebenfiguren halten ein ähnliches Requisit wie die Hauptfigur („{verwechslung}“) – H3 vertauscht "
                                  "sie dann leicht. Deutlich anders beschreiben (andere Farbe/Form, z. B. „plain brown ceramic mugs“)."})
    prompt_roh = prompt
    gruppe = sb.gruppe_ohne_aussehen(prompt, nebenfiguren or {})
    if gruppe:
        warnungen.append({"regel": "nebenfigur", "stufe": "gelb", "fund": gruppe, "stellen": [gruppe],
                          "korrigierbar": bool(personen_ersetzen(prompt, nebenfiguren or {})[1]),
                          "text": f"„{gruppe}“ ohne festes Aussehen – H3 gibt solchen Personen gern das Outfit der Hauptfigur "
                                  "(Doppelgänger). Besser die Gruppe beim Namen nennen (z. B. „Party Friends“) und unter "
                                  "„Nebenfiguren“ ihr Aussehen festlegen."})
    totale = sb.scharfe_totale(prompt, nebenfiguren or {})
    if totale:
        warnungen.append({"regel": "gruppe_scharf", "stufe": "gelb", "fund": totale[:60], "stellen": [totale[:60]],
                          "korrigierbar": False,
                          "text": "Totale mit einer Gruppe, die scharf zu sehen ist – kleine Gesichter im Hintergrund werden "
                                  "bei H3 meist matschig, auch nach dem Hochskalieren. Besser „the guests stay softly out of "
                                  "focus in the background“ ergänzen oder eine Halbtotale mit höchstens zwei scharfen Gästen."})
    for k in sb.mikro_konflikte(prompt, mikro_wahl or {}, kein_mikro):
        if k["art"] == "kein":
            warnungen.append({"regel": "mikro", "stufe": "gelb", "fund": k["stelle"], "stellen": [k["stelle"]],
                              "text": "Laut Einstellung „kein Mikro“ – der Prompt erwähnt trotzdem ein Mikrofon. H3 baut es "
                                      "dann ein; die Stelle besser streichen."})
        else:
            warnungen.append({"regel": "mikro", "stufe": "gelb", "fund": k["stelle"], "stellen": [k["stelle"]],
                              "text": "Laut Einstellung behält jede Figur ihr eigenes Mikro – hier wird es weitergegeben oder "
                                      "abgelegt. Das führt leicht zu doppelten Mikros."})
    geraet = sb.ausrichtung_fehlt(prompt)
    if geraet:
        warnungen.append({"regel": "ausrichtung", "stufe": "gelb", "fund": geraet, "stellen": [geraet],
                          "text": f"„{geraet}“ ohne Ausrichtung – H3 stellt es dann evtl. verkehrt herum hin. Besser z. B. "
                                  "„keys facing MrMcRap2, who stands behind it; the camera sees its back panel“."})
    for k in sb.konflikte(prompt, steckbriefe or {}):
        warnungen.append({"regel": "outfit", "stufe": "gelb", "fund": k["stelle"], "stellen": [k["stelle"]],
                          "korrigierbar": False,
                          "text": f"{k['name']} hat einen Steckbrief, der Prompt beschreibt aber zusätzlich Kleidung/Haare "
                                  f"(„{k['stelle']}“). Widerspricht das dem Steckbrief, rendert H3 evtl. ein anderes Outfit – "
                                  "die Stelle besser streichen."})
    prompt = sb._alten_satz_weg(prompt)   # eingefuegten Steckbrief-Satz nicht mit den uebrigen Regeln pruefen
    namen_funde = namen_stellen(prompt, figuren)
    if namen_funde:
        warnungen.append({"regel": "name", "stufe": "rot", "fund": namen_funde[0][0],
                          "stellen": sorted({f for f, _ in namen_funde}),
                          "text": "Figurenname abgeschnitten oder falsch geschrieben ("
                                  + ", ".join(f"„{f}“ statt „{n}“" for f, n in namen_funde[:3])
                                  + ") – Maestro kann die Figur dann nicht ihrem Referenzbild zuordnen."})
    text = _ohne_dialog(prompt)
    hochformat = format_ in ("9:16", "3:4", "4:5", "2:3")
    # Format-Saetze des Assistenten selbst nicht anmeckern
    text_pruef = sb.eigene_weg(text)   # v1.35.0: gemeinsame Liste mit steckbrief
    for regel, stufe, nur_hoch, muster, erkl in REGELN:
        if nur_hoch and not hochformat:
            continue
        # Markierte Sprecheranweisung ist kein Hintergrundgeräusch.
        basis = re.sub(r"\(S\d+\)\s+whispers\b", "", text_pruef, flags=re.I) if regel == "stimmen" else text_pruef
        treffer = [t.group(0) for t in re.finditer(muster, basis, re.I) if not _verneinte_anordnung(regel, t)]
        if treffer:
            fund = treffer[0]
            if "Unbenannte Person" in erkl and figuren and any(re.search(rf"\b{re.escape(f)}\b", text_pruef) for f in figuren) \
                    and fund.lower().split()[-1] in ("guest", "guests", "people", "crowd"):
                erkl = "Gäste/Menschen im Hintergrund erwähnt – sie können in den Vordergrund rutschen. Gewollt?"
            w = {"regel": regel, "stufe": stufe, "text": erkl, "fund": fund, "stellen": sorted(set(treffer))}
            if regel == "person":   # v1.35.0: Gruppenwoerter lassen sich ersetzen, Einzelpersonen nicht
                w["korrigierbar"] = bool(personen_ersetzen(prompt, nebenfiguren or {})[1])
            warnungen.append(w)
    # Lachen/Kichern in der Geraeuschkulisse (dort ohne Person -> H3 erfindet eine)
    klang = text_pruef.split("Soundscape:", 1)[1] if "Soundscape:" in text_pruef else ""
    treffer = [t.group(0) for t in re.finditer(r"\b(laugh\w*|giggl\w*|chuckl\w*|talking|cheer(?:s|ing|ed)?|sing(?:s|ing|er|ers)?)\b", klang, re.I)]
    if treffer:
        warnungen.append({"regel": "lachen", "stufe": "gelb", "fund": treffer[0], "stellen": sorted(set(treffer)),
                          "text": "Lachen/Stimmen in der Geräuschkulisse – H3 erfindet dafür Gerede oder eine zusätzliche Person."})
    # Fremde Zeitangaben ("At 7.0s") - Maestro bricht den Render damit ab
    import planer as _pl
    ohne_marken = _pl.EIGENE_MARKE.sub(" ", _ohne_dialog(prompt))
    treffer = [t.group(0).strip(" ,") for t in _pl.FREMDE_ZEIT.finditer(ohne_marken)] + re.findall(r"\[Shot \d+\](?! At \d{2}:\d{2}\.\d{3},)(?=\s)", ohne_marken)
    marken = _pl.taktmarken(prompt)
    if any(m[0].startswith("At ") for m in marken):
        vorher = -1
        for i,m in enumerate(marken):
            zeit = re.search(r"At (\d+):(\d+\.\d+)",m[0])
            sek = int(zeit[1])*60 + float(zeit[2]) if zeit else 0
            if (not i and not m[0].startswith("[Shot 1]")) or sek <= vorher or (dauer and sek >= dauer):
                warnungen.append(dict(regel="zeit", stufe="rot", fund=m[0], stellen=[m[0]],
                    text="Dialogzeiten müssen innerhalb des Clips liegen und in aufsteigender Reihenfolge auf Shot 1 folgen."))
                break
            vorher = sek
    if treffer:
        warnungen.append({"regel": "zeit", "stufe": "rot", "fund": treffer[0], "stellen": sorted(set(treffer)),
                          "text": "Zeitangabe im Text (z. B. „At 7.0s“) – Maestro bricht den Render damit ab. Wird beim Prüfen automatisch entfernt."})
    # Deutsch in der Bildbeschreibung
    woerter = re.findall(r"[A-Za-zÄÖÜäöüß]+", text_pruef)
    if len(woerter) >= 8 and len(DEUTSCH.findall(text_pruef)) / len(woerter) > 0.08:
        deutsche = sorted({t.group(0) for t in re.finditer(r"\b\w*[äöüßÄÖÜ]\w*\b|\b(der|die|das|den|dem|des|und|ist|nicht|mit|sich|ihre?|seine?|wird|eine[mnrs]?|ein|auf|zu|im|sie|er|von|aus|bei)\b",
                                                         text_pruef, re.I)})
        warnungen.append({"regel": "deutsch", "stufe": "rot", "fund": " ".join(woerter[:6]) + " …", "stellen": deutsche[:40],
                          "text": "Bildbeschreibung ist (teilweise) deutsch – H3 spricht dann Regieanweisungen mit. Bitte englisch."})
    # Woertliche Rede ausserhalb von <d>
    treffer = [t.group(0) for t in re.finditer(r"[\"„“»][^\"“”«]{6,}[\"“”«]", text_pruef)]
    if treffer:
        warnungen.append({"regel": "zitat", "stufe": "gelb", "fund": treffer[0][:60], "stellen": treffer,
                          "text": "Text in Anführungszeichen außerhalb eines Dialogs – wird evtl. gesprochen oder als Schrift gezeigt."})
    # Zu viel Dialog fuer die Cliplaenge
    worte = sum(len(re.findall(r"[\w'’-]+", d)) for d in re.findall(r"<d>\s*(?:\[[^\]]*\])?(.*?)</d>", prompt or "", re.S))
    if worte and worte / SPRECHTEMPO > dauer * 0.85:
        warnungen.append({"regel": "dialog_lang", "stufe": "rot", "fund": f"{worte} Wörter", "stellen": re.findall(r"<d>.*?</d>", prompt or "", re.S),
                          "text": f"Zu viel Dialog: {worte} Wörter brauchen ca. {worte / SPRECHTEMPO:.0f} s, der Clip hat {dauer:.0f} s."})
    # Zu viele Shots / Handlungen
    shots = len(re.findall(r"\[Shot \d+\]", prompt or ""))
    if shots > max(1, round(dauer / 3)):
        warnungen.append({"regel": "shots", "stufe": "gelb", "fund": f"{shots} Shots", "stellen": sorted(set(re.findall(r"\[Shot \d+\]", prompt or ""))),
                          "text": f"{shots} Shots in {dauer:.0f} s – wirkt gehetzt, Handlungen gehen verloren (Faustregel: ein Shot pro 3–4 s)."})
    anzahl = saetze_zaehlen(text_pruef)
    if anzahl > saetze_grenze(dauer):
        warnungen.append({"regel": "saetze", "stufe": "gelb", "fund": f"{anzahl} Sätze",
                          "text": "Sehr viele Handlungen für die Cliplänge – H3 setzt dann nur einen Teil um. 🔧 streicht doppelte "
                                  "Sätze und lässt Ollama den Rest auf höchstens zwei Handlungsmomente kürzen."})
    # Widerspruechliches Endbild: Gegenstand gleichzeitig in der Hand und abgelegt
    # gleicher Gegenstand gleichzeitig gehalten und abgelegt (Final-state-Saetze ausgenommen)
    ohne_final = re.sub(r"Final state:[^\[]*", " ", text_pruef)
    halten = re.search(r"\b(holds?|holding)\b[^.]{0,60}?\b(candy canes?|glass|bottle|phone|smartphone|cup|mug|book|gift|remote)\b", ohne_final, re.I)
    liegen = None
    if halten:
        ding = halten.group(2).rstrip("s")
        liegen = re.search(rf"\b{re.escape(ding)}s?\b[^.]{{0,40}}\b(lies?|lying|rest(s|ing)?|sits?) (on|as|in)\b[^.]*", ohne_final, re.I)
    if halten and liegen:
        warnungen.append({"regel": "widerspruch", "stufe": "gelb", "fund": "hält … / liegt …", "stellen": [halten.group(0), liegen.group(0)],
                          "text": "Möglicher Widerspruch: ein Gegenstand wird gehalten und liegt gleichzeitig ab. Ein klares Endbild wählen."})
    # Fehlervorbeugung aus gerenderten Videos (seit 1.24.0)
    warnungen += vorbeugung(prompt_roh, figuren)
    # Haltungssprung trotz Uebergabe (seit 1.23.0)
    sprung = haltung_sprung(prompt_roh)
    if sprung:
        warnungen.append({"regel": "haltung", "stufe": "gelb", "fund": sprung, "stellen": [sprung], "korrigierbar": False,
                          "text": "Der vorige Clip endet im Sitzen/Knien/Liegen, Shot 1 zeigt die Figur aber gleich stehend oder gehend – H3 springt dann. Erst aufstehen lassen (z. B. „rise from the table“) oder sitzend beginnen."})
    # Gegenstand in der Hand + Händchenhalten ohne klare Hand (seit 1.21.8)
    hand = hand_konflikt(text_pruef)
    if hand:
        warnungen.append({"regel": "haende", "stufe": "rot" if hand["art"] == "gleich" else "gelb", "fund": hand["fund"],
                          "stellen": [hand["fund"]], "korrigierbar": False,
                          "text": "Gegenstand und fremde Hand in derselben Hand – H3 lässt den Gegenstand dann schweben oder Hände verschmelzen. Den Gegenstand in die Außenhand legen."
                          if hand["art"] == "gleich" else
                          "Gegenstand in der Hand und gleichzeitig Händchenhalten, aber ohne Angabe, welche Hand die andere Figur hält – H3 nimmt oft dieselbe Hand. Besser z. B. „rose in her right hand (outer hand); her left hand holds Viktor's right hand“ und sagen, wer links im Bild steht."})
    import haende   # v2.4.0: beide Hände am Instrument, Ding an zwei Orten
    if voll := haende.warnung(prompt_roh, figuren):
        warnungen.append(voll)
    # "the couple" / "both of them" statt Namen (seit 1.21.7)
    paar = [t.group(0) for t in re.finditer(PAAR, text_pruef, re.I)]
    if paar:
        zwei = paar_namen(text_pruef, paar_kandidaten(figuren, nebenfiguren))
        warnungen.append({"regel": "paar", "stufe": "gelb", "fund": paar[0], "stellen": sorted(set(paar)),
                          "korrigierbar": bool(zwei),
                          "text": f"„the couple“ o. Ä. statt Namen – H3 erzeugt dafür evtl. ein zusätzliches Paar. 🔧 setzt „{zwei[0]} and {zwei[1]}“ ein."
                          if zwei else "„the couple“ o. Ä. statt Namen – H3 erzeugt dafür evtl. ein zusätzliches Paar. Bitte die Figuren mit Namen nennen."})
    for w in warnungen:
        w["korrigierbar"] = w.get("regel") in AUTO | {"showlicht"} and w.get("korrigierbar", True)
    return warnungen


def _mehrzahl(verb: str) -> str:
    """'embraces' -> 'embrace', 'is' -> 'are' (nach 'Raven and Tom' statt 'the couple')."""
    v = verb.lower()
    fest = {"is": "are", "has": "have", "was": "were", "does": "do", "goes": "go"}
    if v in fest:
        neu = fest[v]
    elif re.search(r"(ss|sh|ch|x|z)es$", v):
        neu = verb[:-2]
    elif re.search(r"[^aeiou]ies$", v):
        neu = verb[:-3] + "y"
    elif v.endswith("s") and not v.endswith("ss") and len(v) > 3:
        neu = verb[:-1]
    else:
        return verb
    return neu
# --- Fehlervorbeugung (v1.24.0): Muster aus dem Video "My Wife, My Life, My Destiny" (10.12.2026) ---------------
SPUR = re.compile(r"\b(?:earth|mud|clay|dirt|blood|paint|ash|soot|sand|grime)\b[^.;]{0,60}?\b(?:soles?|boots?|shoes?|feet|hands?|fingers?)\b"
                  r"|\b(?:soles?|boots?|shoes?|feet|hands?|fingers?)\b[^.;]{0,40}?\b(?:earth|mud|clay|dirt|blood|paint|ash|soot|grime)\b", re.I)
SPUR_OK = re.compile(r"stays? clean|floor (?:is|remains|stays) clean|no (?:trail|tracks|footprints)", re.I)
SPIEGEL = re.compile(r"\b(?:reflection|reflections|reflected|reflecting|in the mirror|in the glass|mirror image)\b", re.I)
# v1.35.0: nur echte Spiegelflaechen – "his eyes reflecting the warm light" ist kein Spiegelbild
SPIEGEL_FLAECHE = re.compile(r"\b(?:mirror|glass|window|pane|puddle|water|lake|pond|surface|shop window|chrome|ice)\b", re.I)
SPIEGEL_LICHT = re.compile(r"\b(?:eyes?|lenses|glasses|visor|armou?r|metal|scales)\b[^.;]{0,25}\breflect\w*\s+(?:the\s+)?(?:warm\s+|soft\s+|golden\s+|cold\s+)?(?:light|glow|lights|candlelight|neon)\b", re.I)
SPIEGEL_OK = re.compile(r"\bno reflect|without reflect|only (?:dim )?(?:candle)?light", re.I)
SITZEN = re.compile(r"\b(?:sit|sits|sitting|seated|sit down|sits down|sat)\b", re.I)
SITZ_OK = re.compile(r"same bench|same side|across|opposite|next to each other on|on (?:a|the) (?:single )?(?:bench|sofa|couch|bed)|alone", re.I)
MOEBEL = r"(?:table|desk|bed|sofa|couch|bench|counter|bar|altar|piano)"
GEHEN = re.compile(rf"\b(?:walks?|walking|leads?|leading|steps?|stepping|runs?|running|moves?|crosses|strides?|rises?|rising)\b"
                   rf"[^.;]{{0,70}}?\b(?:past|from|out of|away from|behind|over|across)\s+(?:the\s+|a\s+|her\s+|his\s+)?(?:\w+\s+){{0,2}}{MOEBEL}\b", re.I)
ABLEGEN = re.compile(r"\b(?:lays?|laying|places?|placing|puts?|putting|sets?|setting|drops?|dropping)\s+(?:down\s+)?(?:the|a|an|her|his|their|it)\b"
                     r"(?!\s+(?:own\s+)?(?:(?:left|right|other|free)\s+)?(?:hands?|head|forehead|arms?|cheek|fingers?|palm|chin|shoulders?)\b)[^.;]{0,80}?\b(?:on|onto|down)\b", re.I)
TISCH_SITZ = re.compile(r"\b(?:sit|sits|sitting|seated|sit down|sits down)\b[^.;]{0,90}?\btable\b|\btable\b[^.;]{0,60}?\b(?:sit|sits|sitting|seated)\b", re.I)
AUF_TISCH = re.compile(r"\b(?:sits?|sitting|seated)\s+(?:up\s+)?on (?:top of )?(?:the|a) (?:[\w-]+ ){0,5}table\b", re.I)   # Test Z8: sitzt auf dem Tisch
STEHT_DA = r"\s+(?:(?:is|are|still|already)\s+)*(?:stands?|standing)\b"
TISCH_OK = re.compile(r"behind the table edge|never (?:passing |pass |going |go )?through the table|knees (?:are )?under the table", re.I)
TISCH_SATZ = "; knees under the tabletop, bodies fully behind the table edge, never passing through the table."
SEITE = re.compile(r"\b(?:on|to|at) the (left|right)\b(?!\s+(?:end|edge|corner|half|hand|arm|shoulder)\b)"
                   r"(?!\s+side of the (?!frame|shot|image|picture))(?: side)?(?: of the (?:frame|shot|image|picture))?"
                   r"|\b(?:frame|screen) (left|right)\b"
                   r"|\bon (?:her|his) (left|right)\b(?!\s+(?:hand|arm|shoulder|cheek|leg|foot|ear|wrist|knee|hip|side of the))", re.I)
SEITENWECHSEL = re.compile(r"\b(?:cross(?:es|ing)? (?:over|to the other side|the frame)|switch(?:es)? sides|swap(?:s|ping)? sides|to the other side)\b", re.I)
BEWEGUNG = re.compile(r"\b(?:walks?|walking|enters?|entering|crosses|crossing|moves?|moving|runs?|running|strides?|approaches|comes? closer)\b", re.I)
UMARMUNG = re.compile(r"\b(?:embrace[sd]?|embracing|hugs?|hugging|wraps? (?:his|her|their) arms|hold(?:s|ing)? each other|in each other's arms)\b", re.I)


def _saetze(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]


PERSON_VERNEINT = re.compile(r"\b(?:not|no|never|nor)\s+(?:a\s+|an\s+|any\s+)?(?:real\s+|living\s+|actual\s+)?"
                             r"(?:person|people|human|humans|man|woman|men|women)\b", re.I)
ANORDNUNG_VERNEINT = re.compile(r"\b(?:never|not|no)\s+(?:standing\s+|lined up\s+)?in a (?:line|row)\b|"
                                r"\b(?:not|never|without|do not|don't)\s+look(?:ing|s)?\s+(?:at|into) the camera\b", re.I)
TISCH_FORM = re.compile(r"\b(?:round|square|rectangular|oval|long|narrow|circular|trestle)\b[^.;,]{0,30}\btable\b", re.I)
FIGUR_GESICHT = re.compile(r"\b(?:face|cheeks?|eyes|skin|beard)\b", re.I)
FIGUR_ORTSFEST = re.compile(r"\b(?:statue|figure|sculpture|snowman|mannequin)\b", re.I)
FIGUR_LEBENSECHT = re.compile(r"\b(?:life-size|life-sized|full-size|human-size)\b[^.;]{0,50}?\b(?:figure|statue|mannequin|doll|"
                              r"scarecrow|santa claus|santa|snowman|soldier|angel)\b|\b(?:mannequin|wax figure|scarecrow)\b", re.I)
FIGUR_MATERIAL = re.compile(r"\b(?:carved|wooden base|round base|on a base|pedestal|wood grain|plaster|stone|bronze|"
                            r"porcelain|papier|cardboard|cut-out|faded paint|chipped paint)\b", re.I)
SEITE_RELATIV_DING = re.compile(r"\b(?:figure|statue|table|stall|counter|tree|lamp|lantern|mug|cup|door|doorway|window|"
                                r"fireplace|car|bar|sofa|couch|bench|piano|mirror)\b[^.;,]{0,40}?\b(?:on|to) (?:his|her) (?:right|left)\b", re.I)


KONTAKT_UNBENANNT = re.compile(r"\b(?:(?:puts?|wraps?|has|with|throws?|drapes?|slings?) (?:his|her|their|an|one) (?:left |right )?arms? around|"
                               r"arms? around|arm in arm with|links? arms with|hugs?|embraces?|holds? hands with|takes? the hand of|"
                               r"dances? with|kisses?|leans? (?:on|against))\s+(?:the shoulders of\s+|the waist of\s+)?"
                               r"(?:one|a|an|another|some|one of the)\s+(?:[\w-]+\s+){0,3}?(?:friends?|guests?|woman|man|person|stranger|"
                               r"girl|guy|lady|member|dancer|partygoer|reveller|onlooker|\w*[A-Z][a-z]+ Friends?)\b")
LAGE_UNGENAU = re.compile(r"\b(?:at its (?:corner|side|edge)|at the corner|in the corner|nearby|close by|next to it|beside it|somewhere)\b", re.I)
DING_FEST = "Fixed objects (identical in every clip):"
DING_VOLL = re.compile(r"\b(?:a|the) single (?:[\w-]+,? ){0,6}?(statue|figure|sculpture|snowman|mannequin|scarecrow)\b", re.I)


def ding_doppelt(prompt: str) -> str:
    """v1.29.0: Statue/Figur im selben Shot zweimal vorgestellt ('the Santa statue' im Startzustand + 'a single … statue')."""
    import steckbrief as sb
    if DING_FEST in (prompt or ""):
        return ""
    i = (prompt or "").find(sb.MARKE_START)
    start = prompt[i:prompt.find(". ", i) + 1] if i >= 0 else ""
    shot1 = re.split(r"\[Shot 2\]", sb._alten_satz_weg(prompt or ""))[0]
    for m in DING_VOLL.finditer(shot1):
        wort = m.group(1).lower()
        if re.search(rf"\b{wort}\b", start, re.I) or len(re.findall(rf"\b(?:a|the) single (?:[\w-]+,? ){{0,6}}?{wort}\b", shot1, re.I)) > 1:
            return m.group(0)[:60]
    return ""


def vorbeugung(prompt: str, figuren: list[str] | None = None) -> list[dict]:
    """Typische H3-Fehler, die sich im Prompt ankuendigen (Lehmspur, Spiegel-Doppelgaenger, durch Moebel gehen …)."""
    import steckbrief as sb
    w = []
    text = sb._alten_satz_weg(prompt or "")
    namen = [n for n in (figuren or []) if n]
    for s in _saetze(text):
        m = SPUR.search(s)
        if m and not SPUR_OK.search(s):
            w.append({"regel": "spur", "stufe": "gelb", "fund": m.group(0)[:60], "korrigierbar": True,
                      "text": "Kleine Spur (Lehm, Schmutz, Blut …) ohne Begrenzung – H3 malt daraus gern eine ganze Spur auf den Boden. 🔧 ergänzt „the floor itself stays clean“."})
            break
    for s in _saetze(text):
        sp = SPIEGEL.search(s)
        if sp and not SPIEGEL_OK.search(s) and not SPIEGEL_LICHT.search(s) \
                and (sp.group(0).lower() not in ("reflecting", "reflected") or SPIEGEL_FLAECHE.search(s)) \
                and (any(sb._kommt_vor(n, s) for n in namen) or re.search(r"\b(they|their|her|his|both)\b", s, re.I)):
            w.append({"regel": "spiegel", "stufe": "gelb", "fund": SPIEGEL.search(s).group(0), "korrigierbar": False,
                      "text": "Spiegelbild mit Figuren – H3 verdoppelt dabei gern eine Figur oder lässt die andere weg. Besser: „The mirror shows only dim candlelight, no reflected figures.“"})
            break
    for s in ([] if SITZ_OK.search(prompt or "") else _saetze(text)):
        if SITZEN.search(s) and not SITZ_OK.search(s) and (sum(sb._kommt_vor(n, s) and not re.search(r"\b" + re.escape(n) + STEHT_DA, s, re.I) for n in namen) >= 2 or re.search(r"\b(both|together|side by side|they)\b", s, re.I)):
            w.append({"regel": "sitzen", "stufe": "gelb", "fund": SITZEN.search(s).group(0), "korrigierbar": False,
                      "text": "Mehrere Figuren sitzen, aber wo genau? H3 setzt sie dann mal gegenüber, mal nebeneinander. Genauer: „next to each other on the same bench, same side of the table, Raven on the left“ oder „across the table from each other“."})
            break
    for s in _saetze(text):
        m = GEHEN.search(s)
        if m and not re.search(r"\b(around|along|beside|away from|back to his seat|back to her seat)\b", s, re.I):
            w.append({"regel": "moebel", "stufe": "gelb", "fund": m.group(0)[:60], "korrigierbar": False,
                      "text": "Weg zu oder an einem Möbelstück ohne „around“ – H3 lässt Figuren dann gern durch Tisch oder Bett laufen. Besser: „walk around the table end, never through it“."})
            break
    for s in _saetze(text):
        m = ABLEGEN.search(s)
        if m and not re.search(r"\buntil\b", s, re.I):
            w.append({"regel": "ablegen", "stufe": "gelb", "fund": m.group(0)[:60], "korrigierbar": False,
                      "text": "Gegenstand wird abgelegt – ohne „until it touches …“ schwebt er bei H3 gern kurz in der Luft. Besser: „her hand holds it until it touches the floor, then she lets go“."})
            break
    if HAND_PROP.search(text) and not re.search(r"the whole time|hands are empty|empty-handed", text, re.I):
        for s in _saetze(text):
            if UMARMUNG.search(s) and not re.search(r"(?:out of|from|ends?|breaks?|leaves?) (?:the|their) (?:embrace|hug)", s, re.I):
                w.append({"regel": "umarmung", "stufe": "gelb", "fund": UMARMUNG.search(s).group(0), "korrigierbar": False,
                          "text": "Umarmung, während eine Figur etwas hält – H3 lässt den Gegenstand dabei gern die Hand wechseln. Ergänzen: „… stays in Raven's right hand the whole time; Tom's hands are empty.“"})
                break
    if not TISCH_OK.search(prompt or ""):   # v1.26.0: Figur sitzt im Tisch
        for s in _saetze(text):
            m = TISCH_SITZ.search(s)
            if m and not AUF_TISCH.search(s):
                w.append({"regel": "tisch", "stufe": "gelb", "fund": m.group(0)[:60], "korrigierbar": True,
                          "text": "Figuren sitzen am Tisch ohne Angabe, wo ihr Körper endet – H3 lässt Beine oder Oberkörper dann gern durch die Tischplatte gehen. 🔧 ergänzt „knees under the tabletop, bodies fully behind the table edge, never passing through the table“."})
                break
    sw = seiten_sprung(prompt, namen)   # v1.26.0: links/rechts zwischen den Clips
    if sw:
        w.append({"regel": "seite", "stufe": "gelb", "fund": sw, "korrigierbar": False,
                  "text": f"{sw} steht laut vorigem Clip auf der anderen Bildseite – H3 springt dann. Gleiche Seite behalten oder das Hinübergehen zeigen („walks across to the left side of the frame“)."})
    elif seiten_fehlen(prompt, namen):
        w.append({"regel": "seite", "stufe": "gelb", "fund": "links/rechts", "korrigierbar": False,
                  "text": "Mehrere Figuren und Bewegung, aber nirgends steht, wer links und wer rechts im Bild ist – H3 vertauscht dann gern die Seiten zwischen Clips. Z. B. „Viktor on the left side of the frame, Raven on the right“, auch im „Final state“."})
    m = PERSON_VERNEINT.search(text)   # v1.27.6: "not a person" ruft eine Person erst herbei
    if m:
        w.append({"regel": "verneint", "stufe": "gelb", "fund": m.group(0), "korrigierbar": False,
                  "text": "Verneinte Person („not a person“, „no people“ …) – H3 liest oft nur das Hauptwort und setzt eine zusätzliche Figur ins Bild. Positiv beschreiben, was zu sehen ist (z. B. „clearly a painted wooden decoration“)."})
    m = ANORDNUNG_VERNEINT.search(text)   # v1.28.0: "never in a line" -> Reihe, "not looking at the camera" -> Blick in die Kamera
    if m:
        w.append({"regel": "verneint", "stufe": "gelb", "fund": m.group(0), "korrigierbar": False,
                  "text": "Verneinte Anordnung („never in a line“, „not looking at the camera“) – H3 setzt dann genau das ins Bild. Positiv beschreiben: „spread out in small clusters at different depths, chatting with each other, turned partly away from the camera“."})
    if re.search(r"(?<!from )(?<!rests on )\bthe (?:[\w-]+ ){0,3}table\b", text, re.I) and not TISCH_FORM.search(prompt or "") \
            and not re.search(r"\bround high wooden table\b", prompt or "", re.I):   # v1.28.0
        w.append({"regel": "form", "stufe": "gelb", "fund": "table", "korrigierbar": False,
                  "text": "Tisch ohne Form (rund, eckig, lang …) – H3 wechselt die Form dann zwischen den Clips (runder Stehtisch ↔ langer Tisch). Form fest nennen, in jedem Clip gleich."})
    szene = re.search(r"Scene \(identical in every clip\):[^.]*\.", prompt or "")
    if szene and re.search(r"\b\w+ tables\b", szene.group(0)) and "Fixed furniture" not in (prompt or "") and re.search(r"\b(?:the|a) single [\w -]{0,30}table\b|\bthe (?:[\w-]+ ){0,2}table\b", text, re.I):
        w.append({"regel": "mehrzahl", "stufe": "gelb", "fund": re.search(r"\b\w+ tables\b", szene.group(0)).group(0), "korrigierbar": False,
                  "text": "Die Ortsbeschreibung nennt mehrere Tische, die Handlung aber einen bestimmten – H3 wechselt dann zwischen verschiedenen Tischen. Im Ort-Steckbrief die Einzahl verwenden („one round high standing table“)."})
    m = FIGUR_LEBENSECHT.search(text)   # v1.27.6: lebensgrosse Figur wird zum Menschen und verdoppelt sich
    if m and not FIGUR_MATERIAL.search(text):
        w.append({"regel": "figur_echt", "stufe": "gelb", "fund": m.group(0)[:60], "korrigierbar": False,
                  "text": "Lebensgroße Figur ohne Material/Sockel – H3 macht daraus leicht einen echten Menschen und verdoppelt ihn (zweiter Weihnachtsmann). Material nennen: „carved wooden statue on a round wooden base, visible wood grain“."})
    if FIGUR_LEBENSECHT.search(text) and FIGUR_MATERIAL.search(text) and not FIGUR_GESICHT.search(text):   # v1.28.0
        w.append({"regel": "figur_aussehen", "stufe": "gelb", "fund": FIGUR_LEBENSECHT.search(text).group(0)[:60], "korrigierbar": False,
                  "text": "Figur/Statue ohne Gesicht und Farben – H3 erfindet sie in jedem Clip neu (mal helles, mal dunkles Gesicht). Gesicht, Bart, Farben und Hände festlegen und in jedem Clip wortgleich lassen."})
    if FIGUR_ORTSFEST.search(text) and not re.search(r"side of the frame|\bframe (?:left|right)\b|\bscreen (?:left|right)\b", prompt or "", re.I):
        w.append({"regel": "lage", "stufe": "gelb", "fund": FIGUR_ORTSFEST.search(text).group(0), "korrigierbar": False,
                  "text": "Ortsfeste Figur/Statue ohne Bildseite – bewegt sich die Kamera, rutscht sie im Bild herum (Einer geht noch: links an der Bude, dann zwischen den Gästen). Zusätzlich „on the left side of the frame“ o. Ä. nennen."})
    m = SEITE_RELATIV_DING.search(text)   # v1.27.6: "the Santa figure on his right" war seine linke Seite
    if m:
        w.append({"regel": "seite_relativ", "stufe": "gelb", "fund": m.group(0)[-60:], "korrigierbar": False,
                  "text": "„on his/her right/left“ ist aus Sicht der Figur – schaut sie zur Kamera, ist das die andere Bildseite. Für Gegenstände besser „on the right side of the frame“."})
    for s in _saetze(text):   # v1.29.0: Arm in Arm mit "one Market Friend" -> im naechsten Clip eine andere Person
        m = KONTAKT_UNBENANNT.search(s)
        if m:
            im_ende = any(KONTAKT_UNBENANNT.search(z) for z in re.findall(r"(?:Final state|Opening state \(continues from the previous clip\)):[^.]*", prompt or ""))
            w.append({"regel": "partner", "stufe": "rot" if im_ende else "gelb", "fund": m.group(0)[:60], "korrigierbar": False,
                      "text": "Berührung mit einer Person ohne Namen („one Market Friend“, „a guest“) – H3 rendert jeden Clip allein und erfindet "
                              "im nächsten Clip eine andere Person (Einer geht noch: Arm in Arm, Clip 7 mit jemand anderem). "
                              "Der Person einen Namen und ein festes Aussehen geben (Seite 2 „Nebenfiguren“, z. B. „Jonas = man in a navy parka …“) "
                              "und überall diesen Namen verwenden – oder die Berührung im selben Clip wieder lösen."})
            break
    if FIGUR_ORTSFEST.search(text) and DING_FEST not in (prompt or ""):   # v1.29.0: "at its corner" ohne Bildseite
        for s in _saetze(text):
            m = LAGE_UNGENAU.search(s)
            if m and FIGUR_ORTSFEST.search(s) and not re.search(r"\b(?:left|right)\b", s[max(0, m.start() - 80):m.end() + 40], re.I):
                w.append({"regel": "lage_ungenau", "stufe": "gelb", "fund": m.group(0).strip()[:60], "korrigierbar": False,
                          "text": "Ungenaue Lage („at its corner“, „nearby“) – welche Ecke, welche Seite? H3 stellt die Figur dann in jedem Clip woanders hin "
                                  "(Einer geht noch: Weihnachtsmann mal links, mal rechts der Bude). Genau und immer gleich: „at the stall's right front corner“ – "
                                  "am sichersten als fester Gegenstand auf Seite 2."})
                break
    doppelt = ding_doppelt(prompt)
    if doppelt:
        w.append({"regel": "ding_doppelt", "stufe": "gelb", "fund": doppelt, "korrigierbar": False,
                  "text": f"„{doppelt}“ wird im selben Shot zweimal vorgestellt (z. B. im Startzustand und noch einmal mit voller Beschreibung) – "
                          "H3 setzt ihn dann doppelt ins Bild (Einer geht noch, Clip 5: zwei Weihnachtsmänner). Einmal beschreiben, danach nur „the …“ – "
                          "oder als festen Gegenstand auf Seite 2 anlegen, dann kürzt der Assistent automatisch."})
    for fl in fluss(prompt):   # v1.27.0: Ausschnitt- und Bewegungs-Sprung zwischen Clips
        w.append(fl)
    m = re.search(r"Opening state \(continues from the previous clip\):\s*([^.]*)\.", prompt or "")
    if m:
        rest = re.split(r"\[Shot 2\]", (prompt or "")[m.end():])[0]
        fehlt = [n for n in namen if sb._kommt_vor(n, m.group(1)) and not sb._kommt_vor(n, rest)]
        if fehlt:
            w.append({"regel": "figur_fehlt", "stufe": "gelb", "fund": fehlt[0], "korrigierbar": False,
                      "text": f"{', '.join(fehlt)} ist laut vorigem Clip noch da, kommt in Shot 1 aber nicht vor – H3 lässt die Figur dann weg. In Shot 1 sagen, wo sie ist (auch im Hintergrund)."})
    return w


BEWEGT_ENDE = re.compile(r"\b(?:walking|dancing|running|striding|stumbling|wandering|spinning|twirling|swaying|turning|stepping|"
                         r"climbing|riding|driving|falling|jumping|mid-stride|in motion|on the move)\b", re.I)
BEWEGT_START = re.compile(r"\b(?:walks?|walking|dances?|dancing|runs?|running|strides?|striding|keeps?|continues?|still|"
                          r"mid-stride|sways?|swaying|turns?|turning|steps?|stepping|spins?|twirls?|stumbles?|moves?|moving)\b", re.I)
SCHNITT_GEWOLLT = re.compile(r"\[Shot 1\]\s*(?:Cut\b|Hard cut\b|New scene\b|Time jump\b)|\bCut to\b", re.I)


def fluss(prompt: str) -> list[dict]:
    """v1.27.0: Fliesst der Clip aus dem vorigen? Ausschnitt-Sprung (>= 2 Stufen) und abgerissene Bewegung (gelb)."""
    import steckbrief as sb
    start, shot1 = _start_und_shot1(prompt)
    if start is None or SCHNITT_GEWOLLT.search(prompt or "") or re.match(
            r"\s*(?:Upright vertical portrait shot\.\s*)?(?:Hard )?cut:", shot1, re.I):   # hinter den festen Sätzen
        return []
    aus = []
    m = re.search(re.escape(sb.MARKE_AUSSCHNITT) + r" ([\w -]+?)\s*$", start)
    erster = sb.AUSSCHNITT.search(shot1[:250])
    if m and erster:
        a, b = m.group(1).lower(), erster.group(1).lower()
        sa, sb_ = sb.AUSSCHNITT_STUFE.get(a), sb.AUSSCHNITT_STUFE.get(b)
        if sa is not None and sb_ is not None and abs(sa - sb_) >= 2:
            aus.append({"regel": "fluss", "stufe": "gelb", "fund": f"{a} → {b}", "korrigierbar": False,
                        "text": f"Bildausschnitt springt von „{a}“ (Ende voriger Clip) auf „{b}“ – wirkt wie ein Schnitt. "
                                "Fließend: mit demselben Ausschnitt beginnen und dann ziehen („starts as a close-up, then pulls back …“). "
                                "Gewollter Schnitt (z. B. neuer Liedabschnitt): Shot 1 mit „Cut:“ beginnen."})
    ende_text = re.sub(re.escape(sb.MARKE_AUSSCHNITT) + r".*$", "", start)
    if BEWEGT_ENDE.search(ende_text) and not BEWEGT_START.search(shot1[:300]):
        aus.append({"regel": "fluss", "stufe": "gelb", "fund": BEWEGT_ENDE.search(ende_text).group(0), "korrigierbar": False,
                    "text": "Der vorige Clip endet mitten in einer Bewegung, dieser beginnt im Stand – die Bewegung reißt ab. "
                            "Fließend: „… still walking, continues …“; sonst den vorigen Clip mit Ankommen/Stehenbleiben enden lassen."})
    return aus


def seiten(text: str, namen: list[str]) -> dict:
    """{Name: 'left'|'right'} aus Angaben wie 'Viktor on the left side of the frame' (v1.26.0)."""
    erg = {}
    for teil in re.split(r"[.;]|,\s+(?=[A-Z])|\s+and\s+(?=[A-Z])", text or ""):
        stellen = sorted((mm.start(), n) for n in namen if n for mm in re.finditer(rf"\b{re.escape(n)}\b", teil))
        if not stellen:
            continue
        for s in SEITE.finditer(teil):
            vorher = [(p, n) for p, n in stellen if p < s.start()]
            zwischen = teil[(vorher[-1][0] if vorher else 0):s.start()]
            if re.search(r"\b(?:wall|mirror|fireplace|door(?:way)?|window|arch|table|candelabra|bed|sofa)s?\b[^,;]{0,20}?"
                         r"\b(?:hangs?|is|are|sits?|lies?|burns?|stands?)\s*$", zwischen, re.I):
                continue   # 'the mirror hangs on the right' gehoert nicht zur Figur
            if s.group(3) and len(zwischen) > 12 + max((len(n) for p, n in vorher[-1:]), default=0):
                continue   # 'his left arm around a friend on his left' beschreibt den Freund, nicht die Figur
            vorher = [n for p, n in vorher]
            name = vorher[-1] if vorher else stellen[0][1]
            erg[name] = (s.group(1) or s.group(2) or s.group(3)).lower()
    return erg


def _start_und_shot1(prompt: str):
    m = re.search(r"Opening state \(continues from the previous clip\):\s*([^.]*)\.", prompt or "")
    if not m:
        return None, ""
    rest = (prompt or "")[m.end():]
    return m.group(1), re.split(r"\[Shot 2\]", rest)[0]


def seiten_sprung(prompt: str, namen: list[str]) -> str:
    """Uebergabe sagt 'X links', Shot 1 stellt X rechts hin (ohne sichtbaren Seitenwechsel). Rueckgabe: Name."""
    start, shot1 = _start_und_shot1(prompt)
    if start is None or SEITENWECHSEL.search(shot1):
        return ""
    vorher, jetzt = seiten(start, namen), seiten(shot1, namen)
    for n, s in jetzt.items():
        if vorher.get(n) and vorher[n] != s:
            return n
    return ""


def seiten_fehlen(prompt: str, namen: list[str]) -> bool:
    """Zwei+ Figuren aus der Uebergabe, Shot 1 mit Bewegung, aber nirgends links/rechts."""
    import steckbrief as sb
    start, shot1 = _start_und_shot1(prompt)
    if start is None or sum(1 for n in namen if n and sb._kommt_vor(n, start)) < 2:
        return False
    bewegung = re.sub(r"\bmoves? (?:his|her|their) mouth\b", "", _ohne_dialog(shot1), flags=re.I)
    return bool(BEWEGUNG.search(bewegung)) and not SEITE.search(start + " " + shot1)


UNTEN = re.compile(r"\b(?:seated|sitting|sits|sit|kneel(?:s|ing)?|knelt|lying|lies|lie down|crouch(?:es|ing)?)\b", re.I)
OBEN = re.compile(r"\b(?:stands?|standing|walks?|walking|runs?|running|dances?|dancing|strides?|steps? (?:forward|out|toward))\b", re.I)
AUFSTEHEN = re.compile(r"\b(?:rises?|rising|stands? up|standing up|gets? up|getting up|climbs? to (?:her|his|their) feet)\b", re.I)


def haltung_sprung(prompt: str) -> str:
    """Uebergabe sagt 'sitzt/kniet/liegt', Shot 1 laesst die Figur aber stehen/gehen, ohne Aufstehen. Rueckgabe: Fundstelle."""
    m = re.search(r"Opening state \(continues from the previous clip\):\s*([^.]*)\.", prompt or "")
    if not m or not UNTEN.search(m.group(1)):
        return ""
    rest = (prompt or "")[m.end():]
    shot1 = re.split(r"Final state:|\[Shot 2\]", rest)[0]
    import steckbrief as sb
    # Test Z8: Steht nur die andere Figur, springt niemand auf.
    tut = r"\b([A-ZÄÖÜ][\w-]*)\s+(?:(?:is|still|already)\s+)*(?:%s)"
    unten = set(re.findall(tut % r"seated|sitting|sits|kneels|kneeling|lying|lies|crouches", m.group(1)))
    andere = set(re.findall(tut % r"stands|standing", m.group(1))) - unten
    if unten and andere:
        shot1 = " ".join(s for s in re.split(r"(?<=[.!?])\s+", shot1)
                         if any(sb._kommt_vor(n, s) for n in unten) or not any(sb._kommt_vor(n, s) for n in andere))
    oben = OBEN.search(shot1)
    if oben and not AUFSTEHEN.search(shot1[:oben.start() + 40]) and not UNTEN.search(shot1[:oben.start()]):
        return oben.group(0)
    return ""


HAND_PROP = re.compile(r"\b(?:holds?|holding|carries|carrying)\b[^.;]{0,60}?\b(?:in|with) (?:her|his|their) (left|right) hand\b"
                       r"|\b(?:rose|glass|bottle|phone|smartphone|cup|mug|candle|book|flower|torch|sword|letter|ring)\b[^.;]{0,15}\bin (?:her|his) (left|right) hand\b", re.I)
HAND_HALTEN = re.compile(r"\bhand in hand\b|\bhands? (?:joined|clasped|interlocked)\b|\bholding hands\b|\bjoin(?:s|ing)? hands\b"
                         r"|\bholds? (?:\w+'s|his|her) (?:left |right )?hand\b|\btakes? (?:\w+'s|his|her) (?:left |right )?hand\b", re.I)
HAND_KLAR = re.compile(r"\b(left|right) hand (?:holds|in|grips|clasps) (?:\w+'s|his|her) (?:left|right) hand\b"
                       r"|\bholds? (?:\w+'s|his|her) (?:left |right )?hand with (?:her|his) (left|right)\b"
                       r"|\boffers? (?:her|his) (left|right) hand\b", re.I)


def hand_konflikt(text: str) -> dict | None:
    """Gegenstand in der Hand + Händchenhalten: fehlt die Angabe der Hand (gelb) oder ist es dieselbe Hand (rot)?"""
    t = re.sub(r"Final state:", " ", text or "")
    prop = HAND_PROP.search(t)
    halten = HAND_HALTEN.search(t)
    if not prop or not halten:
        return None
    # Gegenstand vorher abgelegt ("lays the rose on the floor ... joining hands again") -> kein Konflikt
    halten_danach = [m for m in HAND_HALTEN.finditer(t) if m.start() > prop.end()]
    abgelegt = re.search(r"\b(?:lays?|laying|puts?|putting|places?|placing|drops?|dropping|sets? down|tosses?|throws?)\b",
                         t[prop.end():], re.I)
    if abgelegt and not [m for m in HAND_HALTEN.finditer(t) if m.start() < prop.end() + abgelegt.start()]:
        return None
    halten = ([m for m in HAND_HALTEN.finditer(t) if m.start() < prop.end() + (abgelegt.start() if abgelegt else len(t))]
              or halten_danach or [halten])[0]
    seite_prop = (prop.group(1) or prop.group(2) or "").lower()
    klar = [(m.group(1) or m.group(2) or m.group(3) or "").lower() for m in HAND_KLAR.finditer(t)]
    if not klar:
        return {"art": "unklar", "fund": halten.group(0)}
    if seite_prop in klar:
        return {"art": "gleich", "fund": prop.group(0)[:60]}
    return None


PAAR = (r"\b(?:the|a|this|our|young) (?:\w+ ){0,2}?(?:couple|pair|lovers|newlyweds|duo)\b(?! of\b)(?:'s)?"
        r"|\bthe two of them\b|\bboth of them\b|\bthe two\b(?!\s+(?:of\b|\w+s\b|\w+'s\b|men\b|women\b|people\b|children\b|feet\b|teeth\b))")


def paar_namen(text: str, figuren: list[str] | None) -> tuple[str, str] | None:
    """Die zwei gemeinten Figuren: die beiden, die im Clip vorkommen – sonst die beiden einzigen Hauptfiguren."""
    figuren = [f for f in (figuren or []) if f]
    im_text = sorted((m.start(), f) for f in figuren
                     for m in [re.search(rf"\b{re.escape(f)}\b", text or "")] if m)
    namen = [f for _, f in im_text]
    if len(namen) == 2:
        return namen[0], namen[1]
    if len(figuren) == 2 and len(namen) < 2:
        return (namen[0], [f for f in figuren if f != namen[0]][0]) if namen else (figuren[0], figuren[1])
    return None


def paar_kandidaten(figuren: list[str] | None, nebenfiguren: dict | None) -> list[str]:
    """v1.35.0: Hauptfiguren plus Nebenfiguren, die Einzelpersonen sind (z. B. der Verkäufer)."""
    import steckbrief as sb
    return list(figuren or []) + [n for n, t in (nebenfiguren or {}).items() if n and not sb.ist_gruppe(n, t)]


# Wiederholte Ortsbindungen gehören zu jedem Shot, auch nach der Auto-Korrektur.
STANDORT_REGEL = (
    r"\bThe very first frame already shows [^.!?<>\[\]]{1,130} together at their assigned positions in the scene, already in motion\."
    r"|\bKeep the opening camera angle and framing through the same window\."
    r"|\bSeen from outside, [^.!?<>\[\]]{1,300} outside\."
    r"|\bFrom outside, the same fixed [^.!?<>\[\]]{1,300} outside\."
    r"|\bThe [^.!?<>\[\]]{1,180} stays fixed between [^.!?<>\[\]]{1,100} and stays visible in every shot\."
    r"|\bStagger the characters in depth at their assigned positions, never side by side\."
    r"|\b[\w'-]+(?: [\w'-]+){0,2} (?:stands|sits|is) (?:inside|behind|in front of|beside|on|at|by|to the (?:left|right) of) the "
    r"[\w' -]{1,120}(?:, (?:behind|in front of|beside|on|at|by) its [\w' -]{1,100})?\."
)


def saetze_zaehlen(text: str) -> int:
    text = re.sub(STANDORT_REGEL, " ", text or "", flags=re.I)
    # Die Sprecherzuordnung fügt keinen Handlungsmoment hinzu.
    text = re.sub(r"Only [^.!?<>]+ moves (?:his|her|their) mouth for this line\. All listeners keep their mouths closed\.", " ", text or "")
    return len([s for s in re.split(r"(?<=[.!?])\s+", re.sub(r"Final state:[^\[]*", " ", text or "")) if len(s.split()) > 3])


def saetze_grenze(dauer: float) -> float:
    return dauer * 1.2 + 4


# --- v1.35.0: Personen ohne Namen ersetzen, doppelte Saetze streichen, mit KI kuerzen ----------------------
GRUPPEN_WORT = (r"(?:(?:busy|bustling|festive|holiday|cheerful|happy|other|many|several)\s+)?"
                r"(?:crowds?|people|guests|onlookers|bystanders|passers-by|visitors|shoppers|partygoers|spectators)")
# Liedzeile in Anführungszeichen; Apostrophe im Wort (fire's) beenden sie nicht
GESUNGEN = re.compile(r"(?<![\w'])'(?=\w)(?:[^'\[\]\u27e6]|(?<=\w)'(?=\w))*'(?!\w)|\"[^\"\[\]\u27e6]*\"|[“‘][^”’\[\]\u27e6]*(?:’(?=\w)[^”’\[\]\u27e6]*)*[”’]")
UMGEBUNG = "the softly out-of-focus surroundings"


def _schuetzen(text: str, mit_final: bool = True) -> tuple[str, list[str]]:
    """Eingefuegte feste Saetze, eigene Format-Saetze, Shot-Marken und Endzustaende durch ⟦S0⟧ … ersetzen."""
    import steckbrief as sb
    stuecke: list[str] = []

    def merken(m):
        stuecke.append(m.group(0))
        return f"\u27e6S{len(stuecke) - 1}\u27e7"
    marken = [re.escape(m) for m in (sb.MARKE, sb.MARKE_ORT, sb.MARKE_NEBEN, sb.MARKE_STIMMEN, sb.MARKE_DINGE, sb.MARKE_MOEBEL, sb.MARKE_GESANG,
                                     "Opening state (continues from the previous clip):")]
    import stil as _stil
    marken.append(re.escape(_stil.MARKE_STIL))
    import planer
    import requisiten
    muster = [re.escape(requisiten.FESTE_KAMERA) + r"[^.!?]{0,100}\.",
              r"The camera holds a steady [^.!?]{0,100}\.",
              r"\b[^.!?<>\[\]]{1,80}\b(?:lifts|hands|takes|places|holds) the single [^.!?<>\[\]]{1,230}\.", planer.OHNE_SCHNITT, STANDORT_REGEL, r"Only [^.!?]* moves (?:their|his|her) mouth for this line\. All listeners keep their mouths closed\.",
              r"(?:[\w'-]+(?: [\w'-]+){0,3} \(S\d+\)\s+(?:says|exclaims|whispers)[^.]*?,\s*)?(?:<d>[\s\S]*?</d>|⟦D\d+⟧)",
              r"Soundscape:[\s\S]*$", r"\[Shot \d+\](?: At \d{2}:\d{2}\.\d{3},)?", r"(?:" + "|".join(marken) + r")[^.]*\.", sb.EIGENE_SAETZE.pattern]
    if mit_final:
        muster.append(r"Final state:[^.\[]*\.?")
    text = re.sub("|".join(f"(?:{m})" for m in muster), merken, text or "", flags=re.I)
    return text, stuecke


def _zurueck_s(text: str, stuecke: list[str]) -> str:
    return re.sub("\u27e6S(\\d+)\u27e7", lambda m: stuecke[int(m.group(1))], text)


def personen_ersetzen(prompt: str, nebenfiguren: dict | None) -> tuple[str, list[dict]]:
    """Gruppenwoerter (crowd, people, guests …) durch die einzige Gruppen-Nebenfigur ersetzen – ohne Gruppe nur
    "through the crowds" u. Ae. durch eine unscharfe Umgebung ohne Personen. Verneinungen bleiben."""
    import steckbrief as sb
    ohne_dialog, dialoge = _teile(prompt)
    text, stuecke = _schuetzen(ohne_dialog)

    def zitat(m):   # Test V: gesungene Zeilen bleiben wortgleich („a wild and roaring crowd“, Skal Clip 6)
        stuecke.append(m.group(0))
        return f"\u27e6S{len(stuecke) - 1}\u27e7"
    text = GESUNGEN.sub(zitat, text)
    gruppen = [n for n, t in (nebenfiguren or {}).items() if n and sb.ist_gruppe(n, t)]
    aenderungen: list[dict] = []

    def verneint(t: str, pos: int) -> bool:
        return bool(re.search(r"\b(?:no|without|any|never|nor|not)\s+(?:other\s+|more\s+)?$", t[max(0, pos - 25):pos], re.I))
    if len(gruppen) == 1:
        name = gruppen[0]

        def ersetzen(m):
            if verneint(m.string, m.start()) or re.search(rf"(?<!\w){re.escape(name)}$", m.string[:m.end()], re.I):   # „Stage Guests“ ist schon der Name
                return m.group(0)
            aenderungen.append({"regel": "person", "alt": m.group(0).strip(), "neu": name})
            return name
        text = re.sub(rf"\b(?:the\s+|a\s+|some\s+)?{GRUPPEN_WORT}\b", ersetzen, text, flags=re.I)
    else:
        def umgebung(m):
            aenderungen.append({"regel": "person", "alt": m.group(0).strip(), "neu": f"{m.group(1)} {UMGEBUNG}"})
            return f"{m.group(1)} {UMGEBUNG}"
        text = re.sub(rf"\b(through|past|among|between|amid|amidst|into|across)\s+(?:the\s+|a\s+)?{GRUPPEN_WORT}\b",
                      umgebung, text, flags=re.I)
    return _zurueck(_zurueck_s(text, stuecke), dialoge), aenderungen


def _norm(satz: str) -> str:
    # der vorige Clip ist evtl. schon korrigiert ("the crowds" -> Umgebung): beides gilt als gleich
    satz = re.sub(rf"\b(?:the\s+|a\s+|some\s+)?{GRUPPEN_WORT}\b|{re.escape(UMGEBUNG)}", " X ", satz or "", flags=re.I)
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", satz.lower())).strip()


def doppelte_weg(prompt: str, vorher: str = "") -> tuple[str, list[dict]]:
    """Saetze streichen, die im selben Clip doppelt stehen oder (ab 8 Woertern) wortgleich aus dem vorigen Clip kommen.
    Shot-Marken, feste Saetze, Endzustaende, Geraeuschkulisse und Dialoge bleiben."""
    import bausteine
    if bausteine.TAKE in (prompt or ""):
        vorher = ""   # Test P: Jeder Clip stellt die Band neu auf. Ohne Platz und Instrument malt H3 Figuren doppelt.
    text, stuecke = _schuetzen(prompt)
    alt = {_norm(s) for s in re.split(r"(?<=[.!?])\s+", _schuetzen(vorher or "")[0]) if len(s.split()) >= 8}
    gesehen: set[str] = set()
    aenderungen: list[dict] = []
    teile = re.findall(r"[^.!?]*[.!?]+\s*|[^.!?]+$", text)
    neu = []
    for t in teile:
        n = _norm(re.sub("\u27e6[A-Z]\\d+\u27e7", " ", t))
        frei = "\u27e6" not in t and not re.match(r"\s*(?:Soundscape|No dialogue|No spoken)", t, re.I)
        if frei and n and (n in gesehen or (n in alt and len(t.split()) >= 8)):
            aenderungen.append({"regel": "saetze", "alt": t.strip()[:70] + ("…" if len(t.strip()) > 70 else ""), "neu": ""})
            continue
        gesehen.add(n)
        neu.append(t)
    return _zurueck_s("".join(neu), stuecke), aenderungen


def ki_kuerzen(prompt: str, dauer: float, kuerzer, figuren=()) -> tuple[str, str]:
    """Mit der KI auf hoechstens zwei Handlungsmomente kuerzen. Rueckgabe (neuer Prompt, Fehlertext)."""
    # Nur die freien Abschnitte gehen an das Modell. Die festen Teile bleiben lokal.
    if "⟦" in prompt:
        return prompt, "Die KI hat feste Teile verändert – Kürzung verworfen. Bitte selbst kürzen."
    text, stuecke = _schuetzen(prompt)
    teile = re.split(r"(⟦S\d+⟧)", text)
    for i in range(0,len(teile),2):
        alt = teile[i].strip()
        if len(alt.split()) < 12:
            continue
        try:
            neu = (kuerzer(alt, dauer) or "").strip()
        except Exception as e:
            return prompt, f"Kürzen mit Ollama nicht möglich ({e})."
        if not neu or len(neu) >= len(alt):
            continue
        if re.search(r"[⟦⟧<>]|\[Shot\b|Final state:|Fixed look|Soundscape:|\(S\d+\)", neu, re.I):
            return prompt, "Die KI hat feste Teile verändert – Kürzung verworfen. Bitte selbst kürzen."
        # Keine Figur, Requisite oder sichtbare Übergabe beim Straffen verlieren.
        import kontinuitaet as ko
        namen = set(re.findall(r"\b[A-Z][a-z]+(?= (?:does|stands|sits|smiles|takes|holds|moves|turns|walks|looks|lifts|reaches|hands|waves|gives)\b)", alt))
        if any(n and n in neu and n not in alt for n in figuren):
            continue
        namen.update(n for n in figuren if n and n in alt)
        if any(not re.search(r"\b"+re.escape(n)+r"\b",neu) for n in namen):
            continue
        if any(bool(ko.wort(k).search(alt)) != bool(ko.wort(k).search(neu)) for k in ko.DINGE):
            continue
        if ko.WECHSEL.search(alt) and not ko.WECHSEL.search(neu):
            continue
        teile[i] = teile[i].replace(alt,neu)
    ergebnis = _zurueck_s("".join(teile), stuecke)
    if saetze_zaehlen(sb_eigene(ergebnis)) >= saetze_zaehlen(sb_eigene(prompt)):
        return prompt, "Die KI hat den Text nicht kürzer gemacht – bitte selbst kürzen."
    return ergebnis, ""


def sb_eigene(text: str) -> str:
    import steckbrief as sb
    return sb.eigene_weg(sb._alten_satz_weg(re.sub(r"<d>.*?</d>", " ", text or "", flags=re.S)))


# ------------------------------------------------------------ Automatische Korrektur (seit 1.5.0)
AUTO = {"haende_voll", "person", "nebenfigur", "saetze", "stil", "spur", "tisch", "paar", "name", "zeit", "nebeneinander", "stimmen", "lachen", "lippen", "schrift", "kamera", "zitat", "deutsch"}
ERSETZEN_NEBEN = [
    (r"\bnext to (him|her)\b", r"facing \1 at a slight angle, one step closer to the camera"),
    (r"\b(next to each other|side[\s-]+by[\s-]+side|beside each other|shoulder to shoulder|next to them)\b",
     "facing each other at different depths, one nearer the camera (over-the-shoulder framing)"),
    (r"\b(lined up|in a (row|line))\b", "one behind the other in depth"),
    (r"\brow of\b", "group of"),
    (r"\bwide (establishing )?shot\b", "medium shot"),
    (r"\bpanoram\w*( view| shot)?\b", "upright medium view"),
    (r"\btracks? (sideways|laterally)\b", "slowly pushes in"),
    (r"\b(lateral(ly)? (tracking|movement|pan|dolly)|lateral\w*)\b", "slow push-in"),
    (r"\bpans? (across|along)\b", "slowly pushes in toward"),
]
ERSETZEN_KAMERA = [
    (r"\bcamera (rolls?|tilts? (sideways|to the side)|rotates?|spins?|flips?|turns? (upside|sideways)\w*)( (slowly|quickly|gently|180|90)( degrees)?)*", "camera stays level"),
    (r"\bdutch angle\b", "level eye-level angle"),
    (r"\b(upside[- ]down|360(-degree)?)\b", "steady"),
    (r"\brotat\w* (the )?(frame|image|view)\b", "keeps the frame level"),
    (r"\bzooms? in on (her|his|the) hands?\b", "gently pushes in on the characters"),
]


def _teile(prompt: str):
    """Prompt in Kopf (Shots), Geraeuschkulisse und Rest trennen; Dialoge werden geschuetzt."""
    dialoge = []

    def merken(m):
        dialoge.append(m.group(0))
        return f"\u27e6D{len(dialoge) - 1}\u27e7"
    return re.sub(r"<d>.*?</d>", merken, prompt or "", flags=re.S), dialoge


def _zurueck(text: str, dialoge: list) -> str:
    return re.sub("\u27e6D(\\d+)\u27e7", lambda m: dialoge[int(m.group(1))], text)


def _satz_entfernen(text: str, muster: str) -> tuple[str, list]:
    """Den Satzteil (bis Komma/Punkt) mit dem Treffer entfernen."""
    weg = []

    def raus(m):
        weg.append(m.group(0).strip(" ,."))
        return m.group(1) if m.group(1) else ""
    neu = re.sub(r"([.,;:]|^)[^.,;:\u27e6]*?(" + muster + r")[^.,;:\u27e6]*(?=[.,;])", raus, text, flags=re.I | re.M)
    return neu, weg


def _aufraeumen(t: str) -> str:
    t = re.sub(r"\s+([,.;])", r"\1", t)
    t = re.sub(r"([,;])\s*([.,;])", r"\2", t)
    t = re.sub(r"\.\s*\.", ".", t)
    t = re.sub(r":\s*\.", ":", t)
    t = re.sub(r"Soundscape:\s*(?=[A-Z][a-z]+ |$)", "", t) if re.search(r"Soundscape:\s*\.", t) else t
    return re.sub(r"\s{2,}", " ", t).strip()


def korrigieren(prompt: str, regeln: list[str] | None = None, uebersetzer=None, figuren: list[str] | None = None,
                look: str = "", nebenfiguren: dict | None = None, dauer: float = 10.0, vorher: str = "",
                kuerzer=None) -> dict:
    """Automatisch behebbare Stellen aendern. Rueckgabe {prompt, aenderungen:[{regel, alt, neu}], offen:[text]}."""
    import planer
    if planer.prueftext(prompt) != prompt:
        return dict(prompt=prompt, aenderungen=[], offen=[])
    original = prompt
    regeln = set(regeln or AUTO)
    aenderungen = []
    if "saetze" in regeln:   # v1.35.0: erst doppelte Saetze, die KI kuerzt spaeter (nach den anderen Regeln)
        prompt, aen = doppelte_weg(prompt, vorher)
        aenderungen += aen
    if regeln & {"person", "nebenfigur"}:   # v1.35.0
        prompt, aen = personen_ersetzen(prompt, nebenfiguren)
        aenderungen += aen
    paar_figuren = paar_kandidaten(figuren, nebenfiguren)
    if "stil" in regeln and look:   # v1.33.0: dem Bild-Look widersprechende Woerter streichen
        import stil
        prompt, funde = stil.bereinigen(prompt, look)
        aenderungen += [{"regel": "stil", "alt": f, "neu": "–"} for f in funde]
    if "name" in regeln and figuren:
        prompt, aen = namen_reparieren(prompt, figuren)
        aenderungen += aen
    text, dialoge = _teile(prompt)
    if "spur" in regeln:   # v1.24.0
        def _spur(m):
            satz = m.group(0)
            if SPUR.search(satz) and not SPUR_OK.search(satz):
                aenderungen.append({"regel": "spur", "alt": satz.strip()[:60], "neu": "… the floor itself stays clean."})
                return re.sub(r"\.\s*$", "", satz.rstrip()) + "; the floor itself stays clean." + (" " if satz.endswith(" ") else "")
            return satz
        text = re.sub(r"[^.!?]*[.!?]\s*", _spur, text, count=0)
    if "tisch" in regeln and not TISCH_OK.search(text):   # v1.26.0
        erledigt = []
        def _tisch(m):
            satz = m.group(0)
            if not erledigt and TISCH_SITZ.search(satz) and not AUF_TISCH.search(satz):
                erledigt.append(1)
                aenderungen.append({"regel": "tisch", "alt": satz.strip()[:60], "neu": "… never passing through the table."})
                return re.sub(r"[.;]\s*$", "", satz.rstrip()) + TISCH_SATZ + (" " if satz.endswith(" ") else "")
            return satz
        text = re.sub(r"[^.!?]*[.!?]\s*", _tisch, text, count=0)
    if "paar" in regeln:
        zwei = paar_namen(_zurueck(text, dialoge), paar_figuren)
        if zwei:
            beide = f"{zwei[0]} and {zwei[1]}"
            for m in list(re.finditer(PAAR, text, re.I)):
                aenderungen.append({"regel": "paar", "alt": m.group(0),
                                    "neu": beide + ("'s" if m.group(0).endswith("'s") else "")})
            def tauschen(m):
                wort, luecke, verb = m.group(1), m.group(2) or "", m.group(3) or ""
                einzahl = re.search(r"\b(couple|pair|duo)\b", wort, re.I)
                return (beide + ("'s" if wort.endswith("'s") else "") + luecke
                        + (_mehrzahl(verb) if einzahl and verb and not wort.endswith("'s") else verb))
            paar_muster = rf"({PAAR})(\s+(?:\w+ly\s+)?)?(\w+)?"
            text = re.sub(paar_muster, tauschen, text, flags=re.I)
            # Die eindeutige Paarauflösung ist auch in der Positionsbeschreibung zulässig.
            basis, rede = _teile(original)
            original = _zurueck(re.sub(paar_muster, tauschen, basis, flags=re.I), rede)

    def ersetzen(liste, regel):
        nonlocal text
        for muster, neu in liste:
            def tauschen(m):
                if _verneinte_anordnung(regel, m):
                    return m.group(0)
                wert = m.expand(neu)
                aenderungen.append({"regel": regel, "alt": m.group(0), "neu": wert})
                return wert
            text = re.sub(muster, tauschen, text, flags=re.I)

    if "zeit" in regeln:
        import planer as _pl
        vorher = _zurueck(text, dialoge)
        nachher = _pl.prompt_zeiten_saeubern(vorher)
        if nachher != vorher:
            for t in _pl.FREMDE_ZEIT.finditer(_pl.EIGENE_MARKE.sub(" ", re.sub(r"<d>.*?</d>", " ", vorher, flags=re.S))):
                aenderungen.append({"regel": "zeit", "alt": t.group(0).strip(" ,"), "neu": ""})
            text, dialoge = _teile(nachher)
    if "nebeneinander" in regeln:
        ersetzen(ERSETZEN_NEBEN, "nebeneinander")
    if "kamera" in regeln:
        ersetzen(ERSETZEN_KAMERA, "kamera")
    if "lachen" in regeln and "Soundscape:" in text:
        kopf, klang = text.split("Soundscape:", 1)
        ende = re.search(r"(?<=\.)\s+(?=[A-Z])", klang)
        rest = klang[ende.start():] if ende else ""
        klang = klang[:ende.start()] if ende else klang
        teile = [t for t in re.split(r",\s*|\s+and\s+", klang.strip().rstrip("."))]
        bleib = [t for t in teile if not re.search(r"\b(laugh\w*|giggl\w*|chuckl\w*|talking|cheer(?:s|ing|ed)?|sing(?:s|ing|er|ers)?|voices?|chatter\w*|murmur\w*)\b", t, re.I)]
        for t in teile:
            if t not in bleib:
                aenderungen.append({"regel": "lachen", "alt": t.strip(), "neu": ""})
        klang = (", ".join(x.strip() for x in bleib if x.strip()) + ".") if bleib else ""
        if teile != bleib:
            text = kopf + (("Soundscape: " + klang) if klang else "") + rest
    for regel, muster in (("stimmen", r"murmur\w*|chatter\w*|voices|crowd noise|background conversation\w*|whisper\w*"),
                          ("lippen", r"lips? (?:form|move|part)\w*|mouths? (?:form|move)\w*|mouths? the words|silently says"),
                          ("schrift", r"text (?:appears|reads|says)|sign (?:reads|says)|caption|subtitle|lettering|title appears|written on|words? appears?|logo")):
        if regel in regeln:
            frei,fest = _schuetzen(text,mit_final=False) if regel in ("schrift", "stimmen") else (text,[])
            frei, weg = _satz_entfernen(frei, muster)
            text = _zurueck_s(frei,fest) if fest else frei
            aenderungen += [{"regel": regel, "alt": w, "neu": ""} for w in weg]
    if "zitat" in regeln:
        for m in list(re.finditer(r"[\"„“»][^\"“”«]{6,}[\"“”«]", text)):
            aenderungen.append({"regel": "zitat", "alt": m.group(0), "neu": ""})
        text = re.sub(r",?\s*(?:says|asks|whispers|replies)?,?\s*[\"„“»][^\"“”«]{6,}[\"“”«]", "", text)
    offen = []
    if "deutsch" in regeln and uebersetzer:
        roh = _zurueck(text, dialoge)
        if any(w.get("regel") == "deutsch" for w in pruefen(roh)):
            try:
                neu = uebersetzer(text)
                if neu and neu.count("\u27e6") == text.count("\u27e6"):
                    aenderungen.append({"regel": "deutsch", "alt": "Beschreibung (deutsch)", "neu": "ins Englische übersetzt"})
                    text = neu
                else:
                    offen.append("Übersetzung fehlgeschlagen – bitte die Beschreibung auf Englisch umschreiben.")
            except Exception as e:  # Ollama nicht erreichbar o. ae.
                offen.append(f"Übersetzung nicht möglich ({e}). Bitte die Beschreibung auf Englisch umschreiben.")
    elif "deutsch" in regeln and not uebersetzer and any(w.get("regel") == "deutsch" for w in pruefen(_zurueck(text, dialoge))):
        offen.append("Deutsche Beschreibung: zum Übersetzen wird Ollama gebraucht – oder selbst auf Englisch umschreiben.")
    neu = _aufraeumen(_zurueck(text, dialoge))
    if "saetze" in regeln and saetze_zaehlen(sb_eigene(neu)) > saetze_grenze(dauer):
        if kuerzer:
            gekuerzt, fehler = ki_kuerzen(neu, dauer, kuerzer, figuren or ())
            if fehler:
                offen.append(fehler)
            else:
                aenderungen.append({"regel": "saetze", "alt": f"{saetze_zaehlen(sb_eigene(neu))} Sätze",
                                    "neu": f"{saetze_zaehlen(sb_eigene(gekuerzt))} Sätze (mit Ollama gekürzt)"})
                neu = _aufraeumen(gekuerzt)
        else:
            offen.append("Immer noch sehr viele Sätze – zum Kürzen wird Ollama gebraucht, oder selbst kürzen.")
    # Letzte Sicherung auch für regelbasierte Korrekturen und die Übersetzung.
    import planer
    schutz = planer.OHNE_SCHNITT + r"|\[Shot\s+\d+\](?: At \d+:\d+\.\d+,)?|(?:[\w'-]+ \(S\d+\) (?:says|exclaims|whispers)[^.]*?,\s*)?<d>.*?</d>|Final state:[^.\[]*\.?"
    if re.findall(schutz, original, re.S|re.I) != re.findall(schutz, neu, re.S|re.I):
        return {"prompt": original, "aenderungen": [], "offen": ["Die KI hat feste Teile verändert – Kürzung verworfen. Bitte selbst kürzen."]}
    return {"prompt": neu, "aenderungen": aenderungen, "offen": offen}
