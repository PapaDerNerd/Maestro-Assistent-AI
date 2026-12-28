"""Aus bestätigten Handlungen abgeleitete Bewegungen und sichtbare Zustände."""
import re
import handlung

VERBEN = {"lift":"lifts|picks up|raises", "pass":"passes|hands|gives",
          "drop":"drops|discards|throws|releases", "place":"places|sets down|puts down",
          "hold":"holds|carries|takes|grabs"}


def vorschlag(a):
    """Sichtbarer, editierbarer Vorschlag vor der Bestätigung."""
    m = re.match(r"([\w-]+) (?:swaps|exchanges|replaces|changes) (?:\w+ ){0,4}(hand|arm|leg|head|wig)\b",a["en"],re.I)
    if m and not re.search(r"\bwith [A-Z]",a["en"]):
        a.update(figur=m[1],merkmal=m[2],zustand=f"{m[1]} wears the replacement {m[2]}")


def wechsel(a,obj,namen):
    text=a["en"]
    art=a.get("vorgang","")
    # Ein fallender Gegenstand ist selbst das Subjekt. Kein Geber.
    if not art and re.match(r"^(?:A|The) [\w -]+ drops (?:from|out of|onto)\b",text,re.I):
        return None
    treffer=[(m.start(),v) for v,rx in VERBEN.items()
             if (m:=re.search(r"\b(?:"+rx+r")\b",text,re.I))]
    verb=min(treffer)[1] if treffer else ""
    if re.search(r"\b(?:pushes|presses|puts|places|slips) [^.]*\binto [\w-]+(?:'s?|’s?) hands?\b",text,re.I):   # „drückt ihm die Kerze in die Hand“
        verb="pass"
    if not art:
        art=verb
    if not art:
        if a.get("objekt") or a.get("von") or a.get("zu"):
            raise ValueError(a["id"]+" · "+handlung.msg("Requisit, Geber und Ziel prüfen.","Check prop, giver and destination."))
        return None
    wahl=a.get("objekt","").strip().casefold()
    kandidaten=[k for k,o in obj.items() if (wahl in (o.de.casefold(),k.casefold(),o.en.casefold()) if wahl
                 else o.genannt(text) or (o.en and re.search(r"\b"+re.escape(o.en.split()[-1])+r"\b",text,re.I)))]
    if not kandidaten and not wahl and not a.get("vorgang"):
        if art=="drop" and re.search(r"\b(?:the|his|her|their)\s+",text,re.I) and not re.search(r"\b(?:gaze|head|arms?|eyes?)\b",text,re.I):
            raise ValueError(a["id"]+" · "+handlung.msg("Requisit, Geber und Ziel prüfen.","Check prop, giver and destination."))
        return None
    def fehler():
        raise ValueError(a["id"]+" · "+handlung.msg("Requisit, Geber und Ziel prüfen.","Check prop, giver and destination."))
    if len(kandidaten)!=1 or art not in VERBEN or (verb=="drop" and art!=verb):
        fehler()
    k=kandidaten[0]
    o=obj[k]
    personen={n.casefold():n for n in namen if n}
    erwähnt=[personen[w.casefold()] for w in re.findall(r"[\w-]+",text) if w.casefold() in personen]
    von=personen.get((a.get("von") or next(iter(erwähnt),"")).casefold())
    ziel=a.get("zu") or ""
    if not o.en:
        return None
    if not von or (art in ("lift","hold") and ziel and ziel.casefold()!=von.casefold()):
        fehler()
    ding="the single "+o.farbe+o.en
    if art=="pass":
        ziel=personen.get((ziel or next((n for n in erwähnt if n!=von),"")).casefold())
        if not ziel or ziel==von:
            fehler()
        wie=next((" with "+m for m in ("both tiny arms","both hands") if m in text),"")
        s=f"{von} hands {ding} to {ziel}, who takes it{wie}"
    elif art in ("drop","place"):
        if not re.fullmatch(r"on the [\w -]{1,60}",ziel):
            fehler()
        s=f"{von} places {ding} {ziel} and releases it" if art=="place" else f"{von} drops {ding} {ziel}"
    else:
        ziel=von
        s=f"{von} "+("lifts " if art=="lift" else "holds ")+ding
        # „nimmt die Wunderkerze von der Theke“: Nur „holds“ ließ sie aus dem Nichts auftauchen
        if art=="hold" and (woher:=re.match(re.escape(von)+r" (takes|grabs) [^.]*?\b(from the [\w-]+(?: [\w-]+)?)$",text.strip(" ."),re.I)):
            return k,art,von,ziel,f"{von} {woher[1].lower()} {ding} {woher[2]}"
        detail=re.search(r"\b(?:with|in) (?:his|her|their) (?:left|right) hand\b",text)
        if detail:
            s+=" "+detail[0]
        # "kommt von rechts ins Bild und hält …": Der Auftritt davor darf nicht verloren gehen.
        vorweg=re.match(r"(.+?)(?:,? and|,? while|,)\s+(?:"+VERBEN[art]+r"|holding|carrying|taking|lifting|raising)\b",text,re.I)
        if vorweg and re.match(re.escape(von)+r" \w+",vorweg[1]) and not o.genannt(vorweg[1]):
            s=vorweg[1].strip(" ,.")+". "+s
    return k,art,von,ziel,s


def fortschreiben(p,t,obj,namen,stand,zustaende):
    import aussen
    draussen=aussen.szenen(p)
    t.update(vor=dict(stand),anfang=dict(zustaende),saetze={},aktionen={},ankunft=None)
    for a in handlung.am_takt(p,t)+handlung.am_takt(p,t,True):
        s=handlung.satz(a)
        try:
            w=wechsel(a,obj,namen)
        except ValueError:
            # Vom Assistenten erzeugte Zeilen: Satz unverändert verwenden statt eine Tabelle abzufragen.
            if not a.get("quelle"):
                raise
            w=None
        if w:
            k,art,von,ziel,satz=w
            alt=stand.get(k,obj[k].start)
            if art=="lift" and not alt and k not in stand:
                from requisiten import ort
                if obj[k].genannt(t["szene"]):
                    alt=ort(t["szene"])
            if art=="pass" and "who takes it with" not in satz:
                for clause in re.split(r"[.!?;]",t["szene"]):
                    if not re.search(r"\b"+re.escape(ziel)+r"\s+(?:nimmt|übernimmt|greift|takes|accepts)\b",clause,re.I):
                        continue
                    if not (obj[k].genannt(clause) or len(obj)==1):
                        continue
                    if re.search(r"\b(?:beiden Ärmchen|both tiny arms)\b",clause,re.I):
                        satz+=" with both tiny arms"
                    elif re.search(r"\b(?:beiden Händen|both hands)\b",clause,re.I):
                        satz+=" with both hands"
                    break
            if alt and alt!=von and not a.get("quelle") and (not alt.startswith("on ") or art in ("pass","drop","place")):
                raise ValueError(a["id"]+" · "+handlung.msg("Besitzwechsel prüfen.","Check ownership change."))
            vor_rede=t["dialog"] and not a["nach"] and a["zeit"]!="parallel"
            kurz=any(d.get("emotion") not in (None,"neutral") for d in t["reden"])
            if art=="pass" and vor_rede:
                satz=("Before speaking, " if kurz else "In silence, ")+satz
                if t["fenster"]:
                    satz=satz.replace(" to "+ziel+","," through the window to "+ziel+",")
                    if not kurz:
                        satz+=" before anyone speaks"
            if art=="lift":
                if alt and alt.startswith("on "):
                    satz=f"{ziel} pauses. "+satz.replace(ziel+" lifts",ziel+" then lifts",1)
                if vor_rede:
                    satz+=" before speaking" if kurz else " in silence"
            if alt and k not in t["aktionen"]:
                t["vor"].setdefault(k,alt)
            stand[k]=ziel
            t["aktionen"][k]=art
            s=handlung.satz(dict(a,en=satz))
        t["saetze"][a["id"]]=s
        figur=a.get("figur","").strip().casefold()
        merkmal="position" if a.get("ortwechsel") and a.get("zustand") else a.get("merkmal","").strip().casefold()
        wert=a.get("zustand","").strip(" .")
        raus=[] if t["nr"] in draussen else aussen.verschwindet(a,namen)
        if raus:   # auch zu zweit: die KI meldet bei einem Paar nur die erste Figur als weg
            for n in raus:
                for key in [k for k in zustaende if k[0]==n.casefold()]:
                    del zustaende[key]
                zustaende[n.casefold(),""]=""
                for k in [k for k,wer in stand.items() if wer.casefold()==n.casefold()]:
                    del stand[k]
        elif a.get("abwesend") and not (t["nr"] in draussen and aussen.unterwegs(a,namen)):
            for key in list(zustaende):
                if key[0]==figur:
                    del zustaende[key]
            zustaende[figur,""]=""
            for k in list(stand):
                if stand[k].casefold()==figur:
                    del stand[k]
        elif t["nr"] in draussen:
            for n in namen:
                if re.search(r"(?<!\w)"+re.escape(n)+r"(?!\w)",a.get("en") or ""):
                    zustaende.pop((n.casefold(),""),None)
                    zustaende[n.casefold(),"position"]=aussen.platz(p,a,n,namen,zustaende.get((n.casefold(),"position"),""))
        elif figur:
            zustaende.pop((figur,""),None)
            if wert:
                zustaende[figur,merkmal]=wert
            elif merkmal:
                zustaende.pop((figur,merkmal),None)
    t.update(nach=dict(stand),schluss=dict(zustaende))


def sichtbar(z):
    return list(dict.fromkeys(v for v in z.values() if v))


def verlagert(z):
    """Figuren mit neuem Platz. Ihre Startposition aus Schritt 6 gilt nicht mehr."""
    return {f.casefold() for (f,k),v in z.items() if k=="position" and v}


def abwesend(z):
    return {f.casefold() for (f,k),v in z.items() if not v}


def besitz(stand,obj):
    result=[]
    for k,z in stand.items():
        ding="the single "+obj[k].farbe+obj[k].en
        result.append(ding+" rests "+z if z.startswith("on ") else z+" holds "+ding)
    return result


def montage(p,g,obj,erster):
    kern=g.get("kern",g)
    vor,nach=[],[]
    takte=[*g.get("vorher",[]),kern,*g.get("nachher",[])]
    if erster:
        vor.extend(sichtbar(takte[0]["anfang"]))
        for k,z in takte[0]["vor"].items():
            start=besitz({k:z},obj)[0]
            vor.append("Initially "+start if z.startswith("on ") else start)
    for t in takte:
        for danach in (False,True):
            ziel=nach if (t is kern and danach) or t in g.get("nachher",[]) else vor
            ziel.extend(t["saetze"][a["id"]] for a in handlung.am_takt(p,t,danach))
    ende=besitz(g["nach"],obj)+sichtbar(takte[-1]["schluss"])
    return vor,". ".join(nach),ende
