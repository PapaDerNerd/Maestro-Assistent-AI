"""Bestätigte Aktionen werden je Szene und Dialogzeile an den Clip gebunden."""
import json
import math
import re

import drehbuch
import prompt_sprache
import sprache


def msg(de, en):
    return en if sprache.englisch() else de


def vorschlag(client, p):
    original = p.get("idee_original") or p["szenen"]
    szenen = struktur(p)
    daten = dict(original=original, script=szenen, language=msg("German", "English"))
    eingabe = json.dumps(daten, ensure_ascii=False)
    if len(eingabe) > 12500:
        raise ValueError(msg("Text zu lang für einen Durchgang. Handlungsliste manuell anlegen.",
                             "Too long for one pass. Enter actions manually."))
    import dynamik
    feld = dynamik.schema(text="string", en="string", typ="string", szene="integer",
                          nach="integer", voraus="string", zeit="string", ziel="string",
                          blick="string", ende="string", gast="boolean")
    form = dict(type="object", required=["actions"], properties=dict(actions=dict(type="array",minItems=1,items=feld)))
    antwort = client.json_chat(drehbuch.BEAT_REGEL, eingabe, form, temperatur=0, max_ausgabe=2900)
    liste = []
    for i, a in enumerate((antwort.get("actions") or []) if isinstance(antwort,dict) else [], 1):
        if not isinstance(a,dict):
            raise ValueError(msg("Ungültige Handlungsliste.", "Invalid action list."))
        def feldtext(k):
            wert = a.get(k)
            return "" if drehbuch.platzhalter(wert) else wert.strip(" .")
        liste.append(dict(id=f"B{i}", text=feldtext("text"), en=feldtext("en"), typ=a.get("typ",""),
                          ziel=feldtext("ziel"), blick=feldtext("blick"), ende=feldtext("ende"), gast=a.get("gast") is True,
                          szene=a["szene"], nach=a["nach"], pflicht=True,
                          voraus=re.findall(r"B[1-9]\d*", a["voraus"]),
                          zeit=a["zeit"] if a["zeit"] in ZEIT else "solo"))
    if not liste:
        raise ValueError(msg("Keine Handlungen erkannt.", "No actions detected."))
    return liste


ZEIT = {"parallel": 0, "teil": .7, "solo": 1.5, "wechsel": 2.5}


def struktur(p):
    import planer
    return drehbuch.zerlegen(p["szenen"], p.get("namen") or planer.namen(p))


def satz(a):
    return ". ".join(a[k].strip(" .") for k in ("en","ziel","blick","ende") if a.get(k))


def reserve(a):
    return a.get("sekunden") or ZEIT[a["zeit"]]


def clipaktionen(p,nr):
    ids = {x["id"] for x in p.get("beat_plan",[]) if x["clip"]==nr}
    return [a for a in p.get("beats",[]) if a["id"] in ids or not p.get("beat_plan")]


def blickwechsel(p,nr):
    return any(a.get("blick") or re.search(r"\b(?:looks?|glances?|stares?|gazes?|peers?) (?:at|down|up|away|toward|into)\b",satz(a),re.I)
               for a in clipaktionen(p,nr))


def pruefen(p, entwurf=False):
    if p.get("szenen") and (p.get("idee_original") or p.get("beats")):
        def dialoge(szenen):
            return [(d["name"].casefold(), drehbuch._rede_norm(d["text"]))
                    for sz in szenen for d in sz["dialoge"]]
        aktuell = dialoge(struktur(p))
        original = p.get("idee_original") or ""
        drehbuch.zitate_pruefen(original,[text for _,text in aktuell])
        fehler = msg("Sprecher und Dialogfolge mit dem Original abgleichen.",
                     "Check speakers and dialogue order against the original.")
        if any(drehbuch.NUMMER.match(z) for z in original.splitlines()):
            quelle = dialoge(struktur(dict(p,szenen=original)))
            rest = iter(aktuell)
            if any(d not in rest for d in quelle):
                raise ValueError(fehler)
        if not entwurf and "dialog_plan" in p:
            plan = dialoge([{"dialoge":p["dialog_plan"].get(str(f["index"]),[])}
                            for f in p.get("fenster",[])])
            if plan != aktuell:
                raise ValueError(fehler)
    if p.get("beat_required") and not p.get("beats"):
        raise ValueError(msg("Bitte die Handlungsliste ergänzen und bestätigen.",
                             "Complete and confirm the action list."))
    liste = p.get("beats", [])
    if not liste and not p.get("beat_script"):
        return
    if not isinstance(liste, list) or not liste or (not entwurf and p.get("beat_script") != p["szenen"]):
        raise ValueError(msg("Handlungsliste zum aktuellen Drehbuch bestätigen.", "Confirm actions for this script."))
    szenen = struktur(p)
    gesehen = {}
    vorher = (0,0)
    for a in liste:
        if not isinstance(a,dict) or not re.fullmatch("B[1-9][0-9]*",str(a.get("id",""))) or a["id"] in gesehen:
            raise ValueError(msg("Ungültige oder doppelte ID.", "Invalid or duplicate ID."))
        key = a["id"]
        nr, nach = a.get("szene"), a.get("nach")
        def stop(de, en):
            raise ValueError(key+" · "+msg(de,en))
        if (type(nr)!=int or not 1<=nr<=len(szenen) or type(nach)!=int or
                not 0<=nach<=len(szenen[nr-1]["dialoge"])):
            stop("Szene oder Dialogzeile fehlt.", "Missing scene or line.")
        if (nr,nach)<vorher:
            stop("Reihenfolge der Handlungen prüfen.", "Check action order.")
        vorher = nr,nach
        if type(a.get("pflicht"))!=bool or not isinstance(a.get("voraus"),list) or a.get("zeit") not in ZEIT:
            stop("Ungültige Handlung.", "Invalid action.")
        for dep in a["voraus"]:
            if not isinstance(dep,str) or dep not in gesehen or (a["pflicht"] and not gesehen[dep]):
                stop(f"Voraussetzung {dep} fehlt, ist optional oder kommt zu spät.",
                     f"Prerequisite {dep} missing, optional or too late.")
        gesehen[key] = a["pflicht"]
        sek = a.get("sekunden")
        if sek is not None and (type(sek) not in (int,float) or not 0 < sek <= 300):
            stop("Zeitbedarf prüfen.", "Check action duration.")
        if drehbuch.platzhalter(a.get("text")) or drehbuch.platzhalter(a.get("en")) or any(
                a.get(k) and drehbuch.platzhalter(a[k]) for k in ("ziel","blick","ende")):
            stop("Konkrete Bewegung fehlt.", "Missing concrete movement.")
        en = satz(a)
        if (not isinstance(a.get("text"),str) or not a["text"].strip() or not isinstance(en,str)
                or not en.strip(" .") or len(en)>400 or re.search(
                    r"[<>\[\]{}\n:]|\(S\d+\)|\b(?:camera|says|whispers|soundscape|stays in place)\b", en,re.I)
                or prompt_sprache.deutsch(en,p.get("namen") or [b.get("label","") for b in p.get("bilder",[])])):
            stop("Handlung und englische Bewegung prüfen.", "Check action and English movement.")


def am_takt(p, takt, nach=False):
    j = takt.get("zeile",1)
    if not nach and j!=1:
        return []
    return [a for a in p.get("beats",[]) if a["szene"]==takt["nr"] and a["nach"]==(j if nach else 0)]


def ergaenzen(teile, beats):
    for a in beats:
        en = satz(a)
        if not any(en.casefold() == t.strip(" .").casefold() for t in teile):
            teile.append(en)


def beleg(p, nr, gruppen):
    """IDs und Zielabschnitt bleiben außerhalb des H3-Texts."""
    aus = []
    for i,g in enumerate(gruppen,1):
        for slot in ("vorher","kern","nachher"):
            for t in ([g.get("kern",g)] if slot=="kern" else g.get(slot,[])):
                for nach in (False,True):
                    for a in am_takt(p,t,nach):
                        aus.append(dict(id=a["id"],clip=nr,takt=i,nach=nach or slot=="nachher"))
    return aus


def schaetzung(liste,reden):
    rede = drehbuch.sprechdauer(reden)
    zusatz = sum(reserve(a) for a in liste)
    wechsel = sum(a["name"]!=b["name"] for a,b in zip(reden,reden[1:]))
    return rede + zusatz + .5*wechsel


def zeit(liste,reden,dauer):
    rede = drehbuch.sprechdauer(reden)
    bedarf = schaetzung(liste,reden)
    if bedarf <= dauer+.01:
        return "",False
    clips=max(2,math.ceil(bedarf/max(1,dauer)))
    grenze = ""
    grenzen=[i for i in range(1,len(liste)) if
             (liste[i-1]["szene"],max(1,liste[i-1]["nach"])) != (liste[i]["szene"],max(1,liste[i]["nach"]))]
    if grenzen:
        schnitt=min(grenzen,key=lambda i:abs(i-len(liste)/clips))
        key=liste[schnitt-1]["id"]
        grenze=msg(f" · möglicher Schnitt nach {key}", f" · possible cut after {key}")
    return msg(f"Sprache {rede:.1f} s, gesamt ca. {bedarf:.1f} s bei {dauer:.1f} s. Vorschlag {clips} Clips",
               f"Speech {rede:.1f} s, estimated total {bedarf:.1f} s in {dauer:.1f} s. Consider {clips} clips")+grenze,rede>dauer+.01


def budget(p):
    import planer,requisiten
    result=[]
    zuordnung=[]
    for f in p["fenster"]:
        nr=f["index"]
        gruppen=requisiten.ablauf(p,nr)
        rows=beleg(p,nr,gruppen)
        zuordnung.extend(rows)
        ids={r["id"] for r in rows}
        beats=[a for a in p["beats"] if a["id"] in ids]
        text,rot=zeit(beats,[g["dialog"] for g in gruppen if g["dialog"]],planer._clip_dauer(f))
        if text:
            result.append(dict(clip=nr,text=text,rot=rot))
    if [r["id"] for r in zuordnung]!=[a["id"] for a in p["beats"]]:
        raise ValueError(msg("Handlungen und Clipzuordnung prüfen.", "Check actions and clip assignment."))
    p["beat_plan"]=zuordnung
    p["zeitbudget"]=result


def abdeckung(p,nr,texte,hinweis):
    # Nach manuellen Änderungen muss die bestätigte Formulierung weiterhin im
    # zugeordneten Takt nachweisbar sein. Rede zählt nie als sichtbare Aktion.
    index={a["id"]:a for a in p["beats"]}
    cursor={}
    if not p.get("beat_plan"):
        hinweis(1,"","Handlungen und Clipzuordnung prüfen.","Check actions and clip assignment.",True)
        return
    for b in p["beat_plan"]:
        if b["clip"]!=nr:
            continue
        a=index[b["id"]]
        i=b["takt"]
        text=texte[i-1] if i<=len(texte) else ""
        teile=re.split(r"<d>.*?</d>",text,flags=re.I|re.S)
        teil=teile[-1 if b["nach"] else 0].split("Final state:")[0]
        norm=lambda s:" "+" ".join(re.findall(r"\w+",s.casefold()))+" "
        key=(i,b["nach"])
        ziel=norm(satz(a))
        pos=norm(teil).find(ziel,cursor.get(key,0))
        if pos<0:
            label=a["id"]+" · "+a["text"]
            hinweis(i,"",label+" – fehlt, geändert oder verschoben.",label+" – missing, changed or moved.",a["pflicht"])
        else:
            cursor[key]=pos+len(ziel)-1


def verteilen(p, szenen, fenster):
    """Erst bei bestätigter Liste. Nie innerhalb einer Dialogzeile schneiden."""
    import planer
    gruppen=[]
    for nr,s in enumerate(szenen,1):
        for j,d in enumerate(s["dialoge"] or [None],1):
            t=dict(nr=nr,zeile=j)
            aktionen=am_takt(p,t)+am_takt(p,t,True)
            kosten=sum(reserve(a) for a in aktionen)
            gruppen.append((nr,j,d,max(.5,kosten+(drehbuch.sprechdauer([d]) if d else 0))))
    if len(gruppen)<len(fenster):
        raise ValueError(msg("Mehr Clips als Dialogtakte. Szenen aufteilen oder Film kürzen.",
                             "More clips than beats. Split scenes or shorten the film."))
    plan={f["index"]:[] for f in fenster}
    rest=sum(g[3] for g in gruppen)
    sekunden=sum(planer._clip_dauer(f) for f in fenster)
    slots={}
    for i,f in enumerate(fenster):
        dauer=planer._clip_dauer(f)
        ziel=rest*dauer/max(.01,sekunden)
        frei=len(gruppen)-(len(fenster)-1-i)
        summe=0
        for k in range(frei):
            nr,j,d,kosten=gruppen[0]
            if k and i+1<len(fenster) and abs(summe-ziel)<=abs(summe+kosten-ziel):
                break
            gruppen.pop(0)
            slots[f"{nr}.{j}"]=f["index"]
            if d:
                plan[f["index"]].append(d)
            summe+=kosten
        sekunden-=dauer
        rest-=summe
    p["beat_slots"]=slots
    return plan
