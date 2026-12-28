"""Shotweise Prüfung der Regie. Unklare Bewegungen brauchen eine Sichtprüfung."""
import re

import requisiten
import drehbuch
import planer
import sprache
import steckbrief

FEHLER = "Requisitenkonflikt. Bitte die roten Hinweise prüfen und den Plan erneut prüfen lassen."

# Kanonischer englischer Name, deutscher Anzeigename und belegende Begriffe.
DINGE = {
    "cup": ("Becher", r"cup|becher"),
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
MARKEN = re.compile(r"\[Shot\s+(\d+)\](?:\s+At\s+\d+:\d+\.\d+,)?|" + planer.OHNE_SCHNITT, re.I)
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


# Verwechslungen nur auflösen, wenn die Vorlage eindeutig ist.
VARIANTEN = {"cup": ("glass","mug"), "mug": ("glass","cup"), "glass": ("cup","mug")}


def varianten(p, obj):
    for k in obj:
        if not obj[k].en:
            continue
        for alt in VARIANTEN.get(k,()):
            if obj[k].muster.search(alt) or wort(alt).search(obj[k].en):
                continue
            if alt not in obj and not re.search(r"\b(?:"+DINGE[alt][1]+r")\b",belege(p),re.I):
                yield k, alt


def normalisieren(p, text):
    teile = re.split(r"(<d>.*?</d>)", text, flags=re.S | re.I)
    obj = requisiten.inventar(p)
    for k,alt in varianten(p,obj):
        for i in range(0,len(teile),2):
            teile[i] = wort(alt).sub(obj[k].en.split()[-1], teile[i])
    return "".join(teile)


def rollen(p):
    namen = planer.namen(p) + list(steckbrief.nebenfiguren(p))
    for ds in (p.get("dialog_plan") or {}).values():
        namen.extend(d["name"] for d in ds)
    eindeutig = {}
    for name in namen:
        if name:
            eindeutig.setdefault(name.casefold(), name)
    return list(eindeutig.values())


def verlauf(p, nr):
    return [x["nach"] for x in requisiten.ablauf(p,nr)]


def vorgabe(p, nr, extern=False):
    zeilen = ["Use only scripted furniture and props. No added seats or changes of posture. "
              "Keep the camera steady unless movement is explicitly requested. "
              "Show every handoff visibly. End every shot with all positions and one owner per prop."]
    if extern:
        zeilen = []
    obj = requisiten.inventar(p)
    for o in obj.values():
        if o.en:
            zeilen.append("One instance only: the single "+o.farbe+o.en+".")
    if not extern and requisiten.kompakt(p):
        szenen={t["nr"]:t["szene"] for t in requisiten.ablauf(p,nr,einzeln=True) if t["szene"]}
        if szenen:
            zeilen.append("SCRIPT ACTIONS BY SCENE: return aktionen on the clip, one {nr,aktion} per line. "
                          "Translate the visible action literally into short English, even for silent scenes. "
                          "No camera, dialogue, new props or new actions.")
            zeilen.extend(f"{i}: {s}" for i,s in szenen.items())
    for i, stand in enumerate(verlauf(p,nr),1):
        for k,n in stand.items():
            zeilen.append(f"Shot {i} final holder or location of {obj[k].en}: {n}.")
    return "\n".join(zeilen)


def zerlegen(text):
    text = re.split(r"\bSoundscape\s*:", REDE.sub("",text or ""),flags=re.I)[0]
    teile = MARKEN.split(text)
    fortlaufend = any(n is None for n in teile[1::2])
    return [((i+1)//2 if fortlaufend else int(teile[i]),teile[i+1]) for i in range(1,len(teile),2)] or [(1,text)]


def besitz(k, text, namen, muster=None):
    """Beide englischen Formen, 'Tom holds the cup' und 'cup in Tom’s hands'."""
    aus = set()
    muster = muster or wort(k)
    if not muster.search(text):
        return aus
    for name in namen:
        n = r"\b"+re.escape(name)+r"\b"
        for m in muster.finditer(text):
            vor, nach = text[:m.start()], text[m.end():]
            zuletzt = [(t.start(),a) for a in namen for t in re.finditer(r"\b"+re.escape(a)+r"\b",vor,re.I)]
            if zuletzt and max(zuletzt)[1] == name:
                teil = vor[max(zuletzt)[0]:]
                if re.fullmatch(n+r" (?:in front of|behind|beside|at) (?:the )?[\w -]+ holding (?:the |a )?(?:[\w-]+ ){0,8}",teil,re.I):
                    aus.add(name)
                if (re.search(r"\b(?:holds?|holding|grips?|gripping|carries|carrying|has|clutches)\s+(?:(?!and\b)[\w-]+\s+){0,12}$",teil,re.I)
                        and not re.search(r"\b(?:not|never|no longer|without|doesn't|no)\b",teil,re.I)):
                    aus.add(name)
            if re.match(r"\s+(?:is\s+)?(?:still\s+)?in\s+"+n+r"['’]s\s+(?:\w+\s+){0,3}(?:hands?|arms?|paws?)\b",nach,re.I):
                aus.add(name)
    return aus


def bericht(p, nr, text, vorher="", de=""):
    en = sprache.englisch()
    text = planer.prueftext(text)
    namen, basis = rollen(p), belege(p)
    takte = requisiten.ablauf(p,nr) if nr else []
    if takte and len(takte)!=len(zerlegen(text)):
        einzeln = requisiten.ablauf(p,nr,einzeln=True)
        abschnitte = planer.takttexte(text)
        if len(einzeln)==len(abschnitte) and all(len(REDE.findall(s))==int(bool(t["dialog"])) for t,s in zip(einzeln,abschnitte)):
            takte=einzeln
    soll = [x["nach"] for x in takte]
    for x in takte:
        for n in [*x["position"],*x["nach"].values()]:
            if not n.startswith("on ") and n not in namen:
                namen.append(n)
    alt = steckbrief.letzter_endzustand(vorher)
    zeilen, warn = [], []
    marken = planer.taktmarken(text)
    durchgehend = any(m[0].startswith("At ") for m in marken)
    einheit = ("Beat" if en else "Dialogtakt") if durchgehend else "Shot"
    def hinweis(i, fund, deutsch, englisch, rot=False, fix=False):
        warn.append(dict(regel="kontinuitaet", stufe="rot" if rot else "gelb", fund=fund,
                         text=f"{einheit} {i} · "+(englisch if en else deutsch), korrigierbar=fix,
                         stellen=[fund] if fund else []))
    if re.search(r"(?:^|[.,]\s+)(?:0+|null|undefined|n/a|none)\.(?=\s|$)",REDE.sub("",text),re.I):
        hinweis(1,"","Platzhalter statt Bewegung prüfen.","Replace the action placeholder.",True)
    import aussen
    if aussen.im_prompt(text) and any(b.get("rolle")=="scene" for b in p.get("bilder") or []) and len(p.get("fenster") or [])>1:
        hinweis(1,"","Dieser Clip spielt draußen. Bitte beim Freigeben „Nahtlos“ wählen. Sonst schickt Maestro das Ortsbild von drinnen auch hier mit.",
                "This clip takes place outside. Choose “Seamless” when approving. Otherwise Maestro also receives the indoor location image here.")
    if p.get("beats"):
        import handlung
        handlung.abdeckung(p,nr,planer.takttexte(text),hinweis)
    if p.get("dynamik"):
        import dynamik
        dynamik.pruefen(p,takte,planer.takttexte(text),hinweis)
    uebersetzt = dict(zerlegen(de)) if de else {}
    bewegungen = 0
    obj = requisiten.inventar(p)
    muster = {k:o.muster for k,o in obj.items()}
    for k in TRAGBAR:
        if not any(o.muster.fullmatch(k) for o in obj.values()):
            muster.setdefault(k,wort(k))
    anzeigen = {k:v[0] for k,v in DINGE.items()}
    anzeigen.update({k:o.de for k,o in obj.items()})
    shots = zerlegen(text)
    handlung = REDE.sub("",text)
    if len(soll)!=len(shots):
        if obj and soll:
            hinweis(1,einheit,"Anzahl der Abschnitte weicht vom Drehbuch ab.","Beat count differs from the script.",True)
        soll = []
    for j,(i, roh) in enumerate(shots):
        teil = steckbrief._alten_satz_weg(roh)
        m = FINAL.search(teil)
        ende = m[1].strip() if m else ""
        aktion = teil[:m.start()] if m else teil
        deutsch = FINAL.search(uebersetzt.get(i,""))
        erwartet = soll[j] if j<len(soll) else {}
        if j < len(takte):
            for name,position in takte[j]["position"].items():
                gegenteil = "in front of" if "behind" in position else "behind" if "in front of" in position else ""
                if gegenteil and re.search(r"\b"+re.escape(name)+r"\s+(?:stands|is|sits|moves)\s+"+
                        gegenteil+r" the "+re.escape(position.split()[-1])+r"\b",teil,re.I):
                    hinweis(i,name,name+" → "+position,name+" → "+position,True)
        # Nur vor einem expliziten Folgetakt ohne Schnitt. Keine frei
        # erfundenen Sollzustände als Beleg für den Istzustand verwenden.
        if not ende and j+1 < len(marken) and marken[j+1][0].startswith("At "):
            if j and j < len(soll) and erwartet == soll[j-1] and not WECHSEL.search(aktion):
                ende = alt
            elif len(obj)==1 and len(erwartet)==1:
                k, name = next(iter(erwartet.items()))
                o = obj.get(k)
                if o and o.en and name in namen:
                    ding = "the single "+o.farbe+o.en
                    if re.search(r"\b"+re.escape(name)+r" (?:then )?lifts "+re.escape(ding)+r"\b",aktion,re.I) and len(WECHSEL.findall(aktion))==1:
                        ende = name+" holds "+ding
        zwischen=p.get("beats") and j+1<len(marken) and marken[j+1][0].startswith("At ")
        if zwischen and not j:
            # Der Anfang des Clips nennt den Besitzer schon und nichts wechselt: Das ist auch der Endzustand dieses Takts.
            for k,halter in erwartet.items():
                o=obj.get(k)
                if (o and o.en and not o.genannt(ende) and re.search(re.escape(halter+" holds the single "+o.farbe+o.en)+r"\b",aktion,re.I)
                        and not any(o.genannt(s) and WECHSEL.search(s) for s in aktion.split("."))):
                    ende=", ".join(filter(None,[ende,halter+" holds the single "+o.farbe+o.en]))
        if zwischen and j and j<len(soll):
            # Nur nachgewiesenen unveränderten Besitz aus dem vorigen Takt übernehmen.
            for k,halter in erwartet.items():
                o=obj.get(k)
                if (o and o.en and soll[j-1].get(k)==halter and not o.genannt(ende)
                        and not any(o.genannt(s) and WECHSEL.search(s) for s in aktion.split("."))):
                    beleg=next((s for s in alt.split(", ") if o.genannt(s)),"")
                    if beleg:
                        ende=", ".join(filter(None,[ende,beleg]))
        if not ende and MARKEN.search(text) and not (zwischen and not erwartet):
            hinweis(i,"","Endzustand fehlt.","Missing final state.",durchgehend and j==len(shots)-1)
        if i != 1 and re.search(r"Fixed look [^.]*\bempty hands\b",roh,re.I):
            hinweis(i,"empty hands","Leere Hände aus dem festen Steckbrief entfernen.",
                    "Remove empty hands from the fixed appearance.")
        for k, altname in varianten(p,obj):
            if m_alt := wort(altname).search(teil):
                hinweis(i,m_alt[0],"Fester Name: "+obj[k].en,"Fixed name: "+obj[k].en,True)
        for k,o in obj.items():
            if not o.en:
                hinweis(i,k,"Englischen Namen im Konzept ergänzen: "+k+" = …",
                        "Add English name to concept: "+k+" = …",True)
                continue
            kurzname = o.en.split()[-1]
            if p.get("beats") and not erwartet.get(k,"").startswith("on ") and re.search(
                    r"\b(?:drops|throws|discards|releases)\b[^.!?]{0,60}\b"+re.escape(kurzname)+r"\b",aktion,re.I):
                hinweis(i,k,"Besitzwechsel prüfen.","Check ownership change.",True)
            if re.search(r"\b(?:two|both|another|second|extra|duplicate|2)\s+(?:[\w-]+ ){0,8}"+re.escape(kurzname)+r"s?\b",teil,re.I):
                hinweis(i,k,"Mehrere Exemplare: "+o.de,"Multiple copies: "+o.en,True)
            if k in erwartet and not re.search(r"\b"+re.escape(o.en)+r"\b",ende,re.I):
                hinweis(i,k,"Im Endzustand fehlt: "+o.en,"Missing in final state: "+o.en,True)
        if p.get("szenen"):
            for k in ("bench","chair","stool","table","sofa","bottle","phone","guitar","book","bag","gift","lantern","plate"):
                if k=="chair" and re.search(r"\b(?:setzt|setzen|sitzt|sitzen|sits?|sitting)\b",basis,re.I):
                    continue   # wer sich setzt, braucht einen Stuhl
                if wort(k).search(teil) and not wort(k).search(basis) and not any(wort(k).search(o.en or "") for o in obj.values()):
                    hinweis(i,wort(k).search(teil)[0],DINGE[k][0]+" ohne Beleg in Drehbuch oder Referenzen.",
                            k.capitalize()+" not mentioned in the script or references.")
        bewegungen += len(KAMERA.findall(aktion))
        if bewegungen>1 and KAMERA.search(aktion) and not kamera_geplant(p):
            hinweis(i,KAMERA.search(aktion)[0],"Mehrere Kamerafahrten. Ruhigere Einstellung prüfen.",
                    "Multiple camera moves. Consider a steadier shot.",fix=kamera_beruhigen(p,text)!=text)
        for k,rx in muster.items():
            if not rx.search(ende+" "+alt) and k not in erwartet:
                continue
            vorherige, jetzt = besitz(k,alt,namen,rx), besitz(k,ende,namen,rx)
            anfang = besitz(k,WECHSEL.split(aktion,1)[0],namen,rx)
            ding = k if en else anzeigen[k]
            if erwartet.get(k,"").startswith("on the "):
                if jetzt or erwartet[k].lower() not in ende.lower():
                    hinweis(i,k,ding+" → "+erwartet[k],ding+" → "+erwartet[k],True)
                continue
            if k in erwartet and not erwartet[k].startswith("on "):
                for name in namen:
                    # Erst nehmen, dann weitergeben: „Rick takes the sparkler. Rick hands the sparkler to Sven.“
                    if re.search(r"(?<!\w)"+re.escape(name)+r" (?:hands|gives|passes)\b[^.!?]*\bto "+re.escape(erwartet[k])+r"(?!\w)",aktion,re.I):
                        continue
                    if name.casefold()!=erwartet[k].casefold() and re.search(r"\b"+re.escape(name)+
                            r"\s+(?:prepares to take|takes|grabs|receives|accepts)\b[^.!?,]{0,60}\b"+
                            re.escape(obj[k].en or k)+r"\b",aktion,re.I):
                        hinweis(i,k,ding+" → "+erwartet[k],ding+" → "+erwartet[k],True)
            if vorherige and anfang and vorherige.isdisjoint(anfang):
                hinweis(i,k,ding+" zu Beginn bei einer anderen Figur als im vorigen Endzustand.",
                        ding+" starts with a different holder than at the previous ending.")
            if len(jetzt)>1:
                hinweis(i,k,ding+" mehreren Figuren zugeordnet. Übergabe prüfen.",
                        ding+" has multiple holders. Check the handoff.",k in obj)
            elif k in erwartet and jetzt and erwartet[k].casefold() not in {n.casefold() for n in jetzt}:
                hinweis(i,k,f"{ding} laut Drehbuch bei {erwartet[k]}, im Endzustand bei {next(iter(jetzt))}.",
                        f"Script assigns the {ding} to {erwartet[k]}, final state to {next(iter(jetzt))}.",True)
            elif k in erwartet and ende and not jetzt:
                hinweis(i,k,f"{ding} bei {erwartet[k]} im Endzustand prüfen.",
                        f"Check that {erwartet[k]} holds the {ding} in the final state.",True)
            transfer = any(rx.search(s) and re.search(r"\b(?:takes|accepts|receives|grabs|passes|hands|gives|transfers|picks up)\s+(?!are\b|closed\b|empty\b)",s,re.I)
                           for s in re.split(r"[.!?]",aktion))
            zuvor = takte[j]["vor"].get(k) if j<len(takte) else None
            if zuvor and not zuvor.startswith("on ") and jetzt and zuvor not in jetzt:
                vorherige={zuvor}
            if vorherige and jetzt and vorherige.isdisjoint(jetzt) and not transfer:
                hinweis(i,k,ding+" wechselt ohne erkennbare Übergabe die Hände.",
                        ding+" changes hands without a visible handoff.",k in obj)
            for n in jetzt:
                if re.search(r"\b"+re.escape(n)+r"\b(?:\s+has|,)?\s+(?:both\s+)?(?:empty hands|hands (?:are )?empty)\b",ende,re.I):
                    hinweis(i,k,n+" hält etwas und hat zugleich leere Hände.",n+" holds a prop and has empty hands.",True)
        kurz = [anzeigen[k]+" → "+", ".join(sorted(halter)) for k,rx in muster.items()
                if (halter := besitz(k,ende,namen,rx))]
        zeilen.append(dict(nr=i, ende=ende, de=deutsch[1].strip() if deutsch else "", kurz=" · ".join(kurz),
                            soll=", ".join(k+" → "+n for k,n in erwartet.items()),
                            soll_de=", ".join(anzeigen[k]+" → "+n for k,n in erwartet.items())))
        alt = ende
    return dict(zustaende=zeilen, hinweise=warn)


def kamera_geplant(p):
    if any(r.get("angenommen") and r.get("kamera") not in (None,"","static camera") for r in (p.get("dynamik") or {}).get("regie",[])):
        return True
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


def pruefe_freigabe(projekt, nur=None, zeit_ok=""):
    from mcp_client import MaestroFehler
    ueber = projekt.get("clip_ueber_grenze")
    if ueber and nur is None:
        import handlung
        if zeit_ok != handlung.stand(projekt):
            raise MaestroFehler(handlung.msg(
                f"Die Clips sind mit {ueber['clip']:.1f} s länger, als Maestro empfiehlt ({ueber['grenze']:.1f} s). Bitte in der Freigabe eigens bestätigen.",
                f"The clips are {ueber['clip']:.1f} s long, more than Maestro recommends ({ueber['grenze']:.1f} s). Please confirm this separately."))
    if projekt.get("beats") or projekt.get("beat_required") or projekt.get("idee_original"):
        import handlung
        try:
            handlung.pruefen(projekt)
            if projekt.get("beats"):
                handlung.budget(projekt)
                if len(projekt.get("prompts",[])) != len(projekt["fenster"]):
                    raise ValueError(handlung.msg("Clip fehlt.", "Missing clip."))
        except ValueError as exc:
            raise MaestroFehler(str(exc)) from exc
        for w in projekt.get("zeitbudget",[]):
            if w["rot"] and nur in (None,w["clip"]) and (w.get("hart",True) or zeit_ok!=handlung.stand(projekt)):
                raise MaestroFehler(w["text"])
    vorher = ""
    import baukasten
    if konflikt := baukasten.konflikt(projekt):
        raise MaestroFehler(konflikt)
    for i,clip in enumerate(projekt.get("prompts") or [],1):
        text = clip.get("video_prompt","")
        if nur is None or nur==i:
            import steckbrief
            if fehlt := steckbrief.gaeste_ohne_aussehen(projekt,text):
                import handlung
                raise MaestroFehler(handlung.msg(
                    f"{fehlt[0]} hat noch kein Aussehen. Bitte unter „Nebenfiguren“ eintragen und den Plan erneut prüfen lassen.",
                    f"{fehlt[0]} has no look yet. Please enter it under “Supporting characters” and check the plan again."))
            if projekt.get("dialog_plan"):
                import drehbuch
                if any(w["stufe"]=="rot" for w in drehbuch.dialog_check(projekt,i,text)):
                    raise MaestroFehler(FEHLER)
            if any(w["stufe"]=="rot" for w in bericht(projekt,i,text,vorher)["hinweise"]):
                raise MaestroFehler(FEHLER)
        vorher = text


def anzeige(p,text):
    """Objektnamen in der deutschen Lesehilfe vereinheitlichen. Rede unverändert lassen."""
    teile = re.split(r"(<d>.*?</d>)",text,flags=re.I|re.S)
    obj=requisiten.inventar(p)
    for i in range(0,len(teile),2):
        for k,alt in varianten(p,obj):
            teile[i]=re.sub(r"\b(?:"+DINGE[alt][1]+r")\b(?![-\w])",obj[k].de,teile[i],flags=re.I)
        for o in obj.values():
            if o.en:
                teile[i]=re.sub(r"\b"+re.escape(o.en)+r"\b",o.de,teile[i],flags=re.I)
    return "".join(teile)
