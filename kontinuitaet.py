"""Shotweise Prüfung der Regie. Unklare Bewegungen brauchen eine Sichtprüfung."""
import re

import drehbuch
import planer
import sprache
import steckbrief

FEHLER = "Requisitenkonflikt. Bitte die roten Hinweise prüfen und den Plan erneut prüfen lassen."

# Kanonischer englischer Name, deutscher Anzeigename und belegende Begriffe.
DINGE = {
    "cup": ("Becher", r"cup|becher|glühweinbecher"),
    "mug": ("Tasse", r"mug|tasse"),
    "glass": ("Glas", r"glass|wineglass|goblet|glas|weinglas|glühweinglas"),
    "bottle": ("Flasche", r"bottle|flasche"),
    "phone": ("Handy", r"phone|smartphone|handy|telefon"),
    "book": ("Buch", r"book|buch"),
    "bag": ("Tasche", r"bag|tasche"),
    "microphone": ("Mikrofon", r"microphone|mikrofon"),
    "guitar": ("Gitarre", r"guitar|gitarre"),
    "gift": ("Geschenk", r"gift|geschenk"),
    "bench": ("Bank", r"bench|bank|sitzbank|holzbank"),
    "chair": ("Stuhl", r"chair|stuhl"),
    "stool": ("Hocker", r"stool|hocker|barhocker"),
    "sofa": ("Sofa", r"sofa|couch"),
    "table": ("Tisch", r"table|tisch|couchtisch"),
    "key": ("Schlüssel", r"key|schlüssel"),
    "plate": ("Teller", r"plate|teller"),
    "umbrella": ("Schirm", r"umbrella|regenschirm"),
    "lantern": ("Laterne", r"lantern|laterne"),
    "suitcase": ("Koffer", r"suitcase|koffer"),
    "bouquet": ("Blumenstrauß", r"bouquet|blumenstrauß"),
    "candle": ("Kerze", r"candle|kerze"),
    "teapot": ("Teekanne", r"teapot|teekanne"),
    "sword": ("Schwert", r"sword|schwert"),
    "ball": ("Ball", r"ball"),
}
TRAGBAR = tuple(k for k in DINGE if k not in ("bench","chair","stool","sofa","table"))
ALIAS = {w:k for k, (_, muster) in DINGE.items() for w in muster.split("|")}
GLAS = re.compile(r"\b(?:glass|wineglass|goblet)\b(?!\s+(?:door|window|pane|wall|roof|surface|panel|counter|bottle|table|frame|shards?))", re.I)
KAMERA = re.compile(r"\b(?:the\s+)?camera\s+(?:(?:slowly|gently|slightly|smoothly)\s+)?(?:pans?|zooms?|tracks?|dollies|tilts?|pushes|pulls|moves|orbits|slides|travels)\b", re.I)
MARKEN = re.compile(r"\[Shot\s+(\d+)\](?:\s+At\s+\d+:\d+\.\d+,)?", re.I)
REDE = re.compile(r"<d>.*?</d>", re.S | re.I)
FINAL = re.compile(r"\b(?:Final state|Endzustand|Endstatus|Endposition)\s*:\s*([^.!?\n\[]+)", re.I)
WECHSEL = re.compile(r"\b(?:takes?|receives?|accepts?|hands|passes|gives?|releases?|places?|sets?|picks?|grabs?|puts?|lifts?|transfers?)\s+(?:it|the|a|his|her|over|up|back|down|off|this|that)\b", re.I)


def wort(k):
    return re.compile(r"\b(?:" + DINGE[k][1] + r")\b", re.I) if k != "glass" else GLAS


def belege(p):
    brief = (p.get("briefing") or "").split("Kameravorschläge\n")[0].split("Camera suggestions\n")[0]
    import baukasten
    settings = baukasten.daten(p)
    teile = [p.get("szenen"), brief]
    for w in [settings.get("defaults", {}), *settings.get("overrides", {}).values()]:
        teile.extend((w.get("positions"), w.get("camera")))
    teile += [b.get(k) for b in p.get("bilder") or [] for k in ("label","beschreibung","steckbrief")]
    teile += [g.get("name") for g in p.get("gegenstaende") or []]
    return " ".join(str(t or "") for t in teile)


def quelle(p):
    return " ".join(s["text"] for s in drehbuch.zerlegen(p.get("szenen") or "", planer.namen(p)))


def einzelbecher(p):
    t = quelle(p)
    return (re.search(r"\b(?:einzig\w*|einzel\w*|single|only)\s+(?:\w+\s+){0,4}(?:glühweinbecher|becher|cup)\b", t, re.I)
            and not re.search(r"\b(?:glas|weinglas|glühweinglas|glass|mug|tasse|wineglass|goblet)\b", t, re.I))


def normalisieren(p, text):
    """Nur bei der Erzeugung und eindeutiger Vorlage. Rede und Glas als Material auslassen."""
    if not einzelbecher(p) or re.search(r"\b(?:Glas|glass|wineglass|goblet)\b",belege(p),re.I):
        return text
    teile = re.split(r"(<d>.*?</d>)", text, flags=re.S | re.I)
    for i in range(0,len(teile),2):
        teile[i] = GLAS.sub("cup", teile[i])
    return "".join(teile)


def rollen(p):
    namen = planer.namen(p) + list(steckbrief.nebenfiguren(p))
    for ds in (p.get("dialog_plan") or {}).values():
        namen.extend(d["name"] for d in ds)
    return list(dict.fromkeys(n for n in namen if n))


def verlauf(p, nr):
    """Nur explizite Griffe mit Besitzwechsel. 'Greift nach' lässt den Besitzer unverändert."""
    szenen = drehbuch.zerlegen(p.get("szenen") or "", rollen(p))
    namen = rollen(p)
    alle = " ".join(s["text"] for s in szenen)
    objekte = [k for k in TRAGBAR if wort(k).search(alle)]
    if not namen or not objekte:
        return []
    muster = r"\b(" + "|".join(re.escape(n) for n in sorted(namen,key=len,reverse=True)) + r")\b"
    if not str(nr).isdigit():
        return []
    stand, folge = {}, []
    for sz in szenen:
        s = sz["text"]
        # Bei mehreren Dialogen derselben Szene ist der genaue Zeitpunkt nicht belegt.
        if len(sz["dialoge"]) > 1:
            folge.extend({} for _ in sz["dialoge"])
            stand.clear()
            continue
        for m in re.finditer(muster + r"\s+(?:steht [^.!?]{0,60}?\b|steht und |stands [^.!?]{0,60}?\b)?"
                             r"(hebt|hält|übernimmt|nimmt|erhält|lifts|holds|takes|receives|accepts|picks up)\b([^.!?;]*)",s,re.I):
            rest = re.split(r"\b(?:und|and|aber|but)\b|,",m[3],maxsplit=1,flags=re.I)[0]
            if re.match(r"\s+(?:nicht|no\b|keine?\b|nothing\b|a look\b)",rest,re.I):
                continue
            for k in objekte:
                if wort(k).search(rest) or (len(objekte)==1 and re.match(r"\s+(?:ihn|sie|es|it)\b",rest,re.I)):
                    stand[k] = m[1]
        for k in list(stand):
            if re.search(r"\b(?:stellt|legt|places|puts|sets|gibt|reicht|hands|passes|gives)\b[^.!?]{0,60}\b(?:" +
                         DINGE[k][1] + r"|ihn|sie|es|it)\b",s,re.I):
                # Die letzte eindeutige Übernahme in derselben Szene hat Vorrang.
                nach = re.split(r"\b(?:stellt|legt|places|puts|sets|gibt|reicht|hands|passes|gives)\b",s,flags=re.I)[-1]
                if not re.search(muster + r"\s+(?:nimmt|übernimmt|erhält|takes|receives|accepts)\b",nach,re.I):
                    stand.pop(k)
        for k in list(stand):
            if wort(k).search(s) and re.search(r"\b(?:lässt|wirft|drops|leaves|throws|releases|legt|stellt)\b",s,re.I):
                stand.pop(k)
        folge.extend([dict(stand)] * len(sz["dialoge"]))
    dialoge = p.get("dialog_plan") or {}
    start = sum(len(ds) for i,ds in dialoge.items() if int(i)<int(nr))
    original = [(d["name"],d["text"]) for sz in szenen for d in sz["dialoge"]]
    geordnet = [(d.get("name"),d.get("text")) for i in sorted(dialoge,key=int) for d in dialoge[i]]
    if original != geordnet:
        return []
    return folge[start:start+len(dialoge.get(str(nr),[]))]


def vorgabe(p, nr):
    zeilen = ["Use only scripted furniture and props. No added seats or changes of posture. "
              "Keep the camera steady. At most one short camera move per clip unless requested. "
              "Show every handoff visibly. End every shot with all positions and one owner per prop."]
    if einzelbecher(p):
        zeilen.append("Use 'cup' consistently for the single cup. Establish its starting place before it is lifted.")
    for i, stand in enumerate(verlauf(p,nr),1):
        for k,n in stand.items():
            zeilen.append(f"Shot {i} must end with {n} holding the {k}. No other person holds it.")
    return "\n".join(zeilen)


def zerlegen(text):
    text = re.split(r"\bSoundscape\s*:", REDE.sub("",text or ""),flags=re.I)[0]
    teile = MARKEN.split(text)
    return [(int(teile[i]),teile[i+1]) for i in range(1,len(teile),2)] or [(1,text)]


def besitz(k, text, namen):
    """Beide englischen Formen, 'Tom holds the cup' und 'cup in Tom’s hands'."""
    aus = set()
    if not wort(k).search(text):
        return aus
    for name in namen:
        n = r"\b"+re.escape(name)+r"\b"
        for m in wort(k).finditer(text):
            vor, nach = text[:m.start()], text[m.end():]
            zuletzt = [(t.start(),a) for a in namen for t in re.finditer(r"\b"+re.escape(a)+r"\b",vor,re.I)]
            if zuletzt and max(zuletzt)[1] == name:
                teil = vor[max(zuletzt)[0]:]
                if (re.search(r"\b(?:holds?|holding|grips?|gripping|carries|carrying|has|clutches)\s+(?:(?!and\b)\w+\s+){0,6}$",teil,re.I)
                        and not re.search(r"\b(?:not|never|no longer|without|doesn't|no)\b",teil,re.I)):
                    aus.add(name)
            if re.match(r"\s+(?:is\s+)?in\s+"+n+r"['’]s\s+(?:\w+\s+){0,3}(?:hands?|arms?|paws?)\b",nach,re.I):
                aus.add(name)
    return aus


def bericht(p, nr, text, vorher="", de=""):
    en = sprache.englisch()
    namen, basis = rollen(p), belege(p)
    soll = verlauf(p,nr) if nr else []
    alt = steckbrief.letzter_endzustand(vorher)
    zeilen, warn = [], []
    def hinweis(i, fund, deutsch, englisch, rot=False, fix=False):
        warn.append(dict(regel="kontinuitaet", stufe="rot" if rot else "gelb", fund=fund,
                         text=f"Shot {i} · "+(englisch if en else deutsch), korrigierbar=fix,
                         stellen=[fund] if fund else []))
    uebersetzt = dict(zerlegen(de)) if de else {}
    bewegungen = 0
    becher = einzelbecher(p)
    shots = zerlegen(text)
    if len(soll)!=len(shots):
        soll = []
    for j,(i, roh) in enumerate(shots):
        teil = steckbrief._alten_satz_weg(roh)
        m = FINAL.search(teil)
        ende = m[1].strip() if m else ""
        aktion = teil[:m.start()] if m else teil
        deutsch = FINAL.search(uebersetzt.get(i,""))
        erwartet = soll[j] if j<len(soll) else {}
        if not ende and MARKEN.search(text):
            hinweis(i,"","Endzustand fehlt.","Missing final state.")
        if re.search(r"Fixed look [^.]*\bempty hands\b",roh,re.I):
            hinweis(i,"empty hands","Leere Hände aus dem festen Steckbrief entfernen.",
                    "Remove empty hands from the fixed appearance.")
        if becher and GLAS.search(teil) and not re.search(r"\b(?:Glas|glass|wineglass|goblet)\b",basis,re.I):
            hinweis(i,GLAS.search(teil)[0],"Im Drehbuch gibt es nur einen Becher. Bitte „cup“ verwenden.",
                    "The script specifies a single cup. Check the prop name.",True)
        if p.get("szenen"):
            for k in ("bench","chair","stool","table","sofa","bottle","phone","guitar","book","bag","gift","lantern","plate"):
                if wort(k).search(teil) and not wort(k).search(basis):
                    hinweis(i,wort(k).search(teil)[0],DINGE[k][0]+" ohne Beleg in Drehbuch oder Referenzen.",
                            k.capitalize()+" not mentioned in the script or references.")
        bewegungen += len(KAMERA.findall(aktion))
        if bewegungen>1 and KAMERA.search(aktion) and not kamera_geplant(p):
            hinweis(i,KAMERA.search(aktion)[0],"Mehrere Kamerafahrten. Ruhigere Einstellung prüfen.",
                    "Multiple camera moves. Consider a steadier shot.",fix=kamera_beruhigen(p,text)!=text)
        for k in TRAGBAR:
            if not wort(k).search(ende+" "+alt) and k not in erwartet:
                continue
            vorherige, jetzt = besitz(k,alt,namen), besitz(k,ende,namen)
            anfang = besitz(k,WECHSEL.split(aktion,1)[0],namen)
            ding = k if en else DINGE[k][0]
            if vorherige and anfang and vorherige.isdisjoint(anfang):
                hinweis(i,k,ding+" zu Beginn bei einer anderen Figur als im vorigen Endzustand.",
                        ding+" starts with a different holder than at the previous ending.")
            if len(jetzt)>1:
                hinweis(i,k,ding+" mehreren Figuren zugeordnet. Übergabe prüfen.",
                        ding+" has multiple holders. Check the handoff.")
            elif k in erwartet and jetzt and erwartet[k].casefold() not in {n.casefold() for n in jetzt}:
                hinweis(i,k,f"{ding} laut Drehbuch bei {erwartet[k]}, im Endzustand bei {next(iter(jetzt))}.",
                        f"Script assigns the {ding} to {erwartet[k]}, final state to {next(iter(jetzt))}.",True)
            elif k in erwartet and ende and not jetzt:
                hinweis(i,k,f"{ding} bei {erwartet[k]} im Endzustand prüfen.",
                        f"Check that {erwartet[k]} holds the {ding} in the final state.")
            if vorherige and jetzt and vorherige.isdisjoint(jetzt) and not WECHSEL.search(aktion):
                hinweis(i,k,ding+" wechselt ohne erkennbare Übergabe die Hände.",
                        ding+" changes hands without a visible handoff.")
            for n in jetzt:
                if re.search(r"\b"+re.escape(n)+r"\b(?:\s+has|,)?\s+(?:both\s+)?(?:empty hands|hands (?:are )?empty)\b",ende,re.I):
                    hinweis(i,k,n+" hält etwas und hat zugleich leere Hände.",n+" holds a prop and has empty hands.",True)
        kurz = [DINGE[k][0]+" → "+", ".join(sorted(halter)) for k in TRAGBAR
                if (halter := besitz(k,ende,namen))]
        zeilen.append(dict(nr=i, ende=ende, de=deutsch[1].strip() if deutsch else "", kurz=" · ".join(kurz),
                            soll=", ".join(k+" → "+n for k,n in erwartet.items()),
                            soll_de=", ".join(DINGE[k][0]+" → "+n for k,n in erwartet.items())))
        alt = ende
    return dict(zustaende=zeilen, hinweise=warn)


def kamera_geplant(p):
    if re.search(r"\b(?:slow (?:pan|zoom|pullback)|tracking shot)\b", belege(p), re.I):
        return True
    return KAMERA.search(belege(p)) or re.search(r"\b(?:Kamerafahrt|Zoom|Schwenk|Rückfahrt|Kameraschwenk)\w*",belege(p),re.I)


def kamera_beruhigen(p, text):
    """Überzählige reine Kamerasätze kürzen. Kombinierte Handlungssätze nur markieren."""
    import pruefung
    if kamera_geplant(p):
        return text
    if not text or "⟦" in text or not KAMERA.search(text):
        return text
    frei, fest = pruefung._schuetzen(text)
    anzahl = 0

    def ersetzen(m):
        nonlocal anzahl
        anzahl += 1
        davor = frei[:m.start()].rstrip()
        if davor and not davor.endswith((".", "!", "?", "⟧")):
            return m[0]
        if anzahl == 1 or re.search(r"\b(?:as|while|and|when|who|during|then|holding|showing|revealing|keeping|with)\b",m[0],re.I):
            return m[0]
        return ""
    kurz = re.sub(r"(?<!\w)(?:"+KAMERA.pattern+r")[^⟦.!?<>]{0,95}\.\s*", ersetzen, frei, flags=re.I)
    return pruefung._zurueck_s(kurz,fest)


def pruefe_freigabe(projekt, nur=None):
    from mcp_client import MaestroFehler
    vorher = ""
    for i,clip in enumerate(projekt.get("prompts") or [],1):
        text = clip.get("video_prompt","")
        if nur is None or nur==i:
            if any(w["stufe"]=="rot" for w in bericht(projekt,i,text,vorher)["hinweise"]):
                raise MaestroFehler(FEHLER)
        vorher = text
