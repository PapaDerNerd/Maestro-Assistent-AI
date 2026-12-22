"""Aus bestätigten Handlungen abgeleitete Bewegungen und sichtbare Zustände."""
import re
import handlung

VERBEN = {"lift":"lifts|picks up|raises", "pass":"passes|hands|gives",
          "drop":"drops|discards|throws|releases", "place":"places|sets down|puts down",
          "hold":"holds|carries|takes|grabs"}


def vorschlag(a):
    """Sichtbarer, editierbarer Vorschlag vor der Bestätigung."""
    m = re.match(r"([\w-]+) (?:swaps|replaces|changes) (?:\w+ ){0,4}(hand|arm|leg|head|wig)\b",a["en"],re.I)
    if m:
        a.update(figur=m[1],merkmal=m[2],zustand=f"{m[1]} wears the replacement {m[2]}")


def wechsel(a,obj,namen):
    text=a["en"]
    art=a.get("vorgang","")
    verb=next((v for v,rx in VERBEN.items() if re.search(r"\b(?:"+rx+r")\b",text,re.I)), "")
    if not art:
        art=verb
    if not art:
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
    if not von:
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
        detail=re.search(r"\b(?:with|in) (?:his|her|their) (?:left|right) hand\b",text)
        if detail:
            s+=" "+detail[0]
    return k,art,von,ziel,s


def fortschreiben(p,t,obj,namen,stand,zustaende):
    t.update(vor=dict(stand),anfang=dict(zustaende),saetze={},aktionen={},ankunft=None)
    for a in handlung.am_takt(p,t)+handlung.am_takt(p,t,True):
        s=handlung.satz(a)
        w=wechsel(a,obj,namen)
        if w:
            k,art,von,ziel,satz=w
            alt=stand.get(k,obj[k].start)
            if art in ("pass","drop","place") and alt and alt!=von:
                raise ValueError(a["id"]+" · "+handlung.msg("Besitzwechsel prüfen.","Check ownership change."))
            if art=="lift" and alt and alt.startswith("on "):
                satz=f"Initially the single {obj[k].farbe}{obj[k].en} rests {alt}. "+satz
            if alt:
                t["vor"].setdefault(k,alt)
            stand[k]=ziel
            t["aktionen"][k]=art
            s=handlung.satz(dict(a,en=satz))
        t["saetze"][a["id"]]=s
        figur=a.get("figur","").strip()
        merkmal=a.get("merkmal","").strip()
        wert=a.get("zustand","").strip(" .")
        if a.get("abwesend"):
            for key in list(zustaende):
                if key[0]==figur:
                    del zustaende[key]
            zustaende[figur,""]=""
            for k in list(stand):
                if stand[k]==figur:
                    del stand[k]
        elif figur:
            zustaende.pop((figur,""),None)
            if wert:
                zustaende[figur,merkmal]=wert
            elif merkmal:
                zustaende.pop((figur,merkmal),None)
    t.update(nach=dict(stand),schluss=dict(zustaende))


def sichtbar(z):
    return [v for v in z.values() if v]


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
        vor.extend(sichtbar(takte[0]["anfang"])+besitz(takte[0]["vor"],obj))
    for t in takte:
        for danach in (False,True):
            ziel=nach if (t is kern and danach) or t in g.get("nachher",[]) else vor
            ziel.extend(t["saetze"][a["id"]] for a in handlung.am_takt(p,t,danach))
    ende=besitz(g["nach"],obj)+sichtbar(takte[-1]["schluss"])
    return vor,". ".join(nach),ende
