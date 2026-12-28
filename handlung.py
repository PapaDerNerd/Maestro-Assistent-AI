"""Bestätigte Aktionen werden je Szene und Dialogzeile an den Clip gebunden."""
import bewegung
import math
import re

import drehbuch
import sprache


def msg(de, en):
    return en if sprache.englisch() else de


def vorschlag(client, p, fortschritt=None):
    return bewegung.planen(client,p,struktur(p),fortschritt)


# Geeicht am Bernd/Dino-Test: 5,7 s Sprache, Anheben, drei kleine Gesten und eine Übergabe passten in 10 s.
ZEIT = {"parallel": 0, "teil": .3, "solo": 1.0, "wechsel": 1.5}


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
    return any(a.get("blick") or re.search(r"\b(?:looks?|glances?|stares?|gazes?|peers?) (?:\w+ly )?(?:at|down|up|away|towards?|into)\b|\bpoints? (?:[\w'-]+ ){0,4}?towards? the\b",satz(a),re.I)
               for a in clipaktionen(p,nr))


def schaut(aktionen):
    return any(blickwechsel(dict(beats=[a]),1) for a in aktionen)


def abgewandt(aktionen,figuren):
    for a in aktionen:
        if not blickwechsel(dict(beats=[a]),1):
            continue
        blick=a.get("blick") or a["en"]
        if not any(re.search(r"\b(?:at|towards?) "+re.escape(n)+r"[.! ]*$",blick,re.I) for n in figuren):
            return True
    return False


def pruefen(p, entwurf=False):
    if p.get("szenen") and (p.get("idee_original") or p.get("beats")):
        def dialoge(szenen):
            return [(d["name"].casefold(), drehbuch._rede_norm(drehbuch.ohne_regie(d["text"])))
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
    namen = p.get("namen") or [b.get("label","") for b in p.get("bilder",[])]
    dialog = [drehbuch._rede_norm(d["text"]) for sz in szenen for d in sz["dialoge"]]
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
        if any(not isinstance(a.get(k,""),str) for k in ("figur","merkmal","zustand","von","zu","objekt","vorgang")) or type(a.get("abwesend",False))!=bool:
            stop("Ungültige Handlung.", "Invalid action.")
        wert=a.get("zustand","")
        if (wert or a.get("abwesend")) and (not a.get("figur","").strip() or
                (wert and (a.get("abwesend") or len(wert)>110 or bewegung.unbrauchbar(wert,namen,dialog)
                 or re.search(r"\b(no|not|never|absent|without|missing|abwesend)\b",wert,re.I)))):
            stop("Figur und kurzen positiven Zustand prüfen.","Check actor and short positive state.")
        en = satz(a)
        if bewegung.fremdtausch(a["text"],a["en"]):
            stop("Besitzwechsel prüfen.","Check ownership change.")
        if len(en)>400 or any(bewegung.unbrauchbar(a[k],namen,dialog) for k in bewegung.FELDER if a.get(k)):
            stop("Handlung und englische Bewegung prüfen.", "Check action and English movement.")


def am_takt(p, takt, nach=False):
    if "beat_ids" in takt:
        return [] if nach else [a for a in p["beats"] if a["id"] in takt["beat_ids"]]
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


def wechselzeit(reden):
    """Kurze Pause bei jedem Sprecherwechsel."""
    return .3*sum(a["name"]!=b["name"] for a,b in zip(reden,reden[1:]))


def schaetzung(liste,reden):
    return drehbuch.sprechdauer(reden) + sum(reserve(a) for a in liste) + wechselzeit(reden)


def zeit(liste,reden,dauer):
    rede = drehbuch.sprechdauer(reden)
    bedarf = schaetzung(liste,reden)
    if bedarf < dauer and not math.isclose(bedarf,dauer):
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
               f"Speech {rede:.1f} s, estimated total {bedarf:.1f} s in {dauer:.1f} s. Consider {clips} clips")+grenze,rede>dauer or bedarf>=1.5*dauer or math.isclose(bedarf,1.5*dauer)


def leerlauf(liste,reden,dauer,passend=False):
    """Test Z11 (28.12.2026): 14,4-s-Clips mit einem kurzen Satz. Die Figuren füllten die Zeit mit Wiederholungen und Fantasiesprache."""
    rede=drehbuch.sprechdauer(reden) if reden else 0
    frei=dauer-rede-sum(reserve(a) for a in liste)
    # Gemessen: 32 bis 40 % Rede ergab Fantasiesprache, 45 % und mehr war sauber (Filme vom 28.12.2026)
    if not rede or dauer<8 or rede>=dauer*.42 or frei<4:
        return ""
    if passend:
        return msg(f"nur etwa {rede:.0f} s Text auf {dauer:.0f} s. Alle Clips sind gleich lang, die Szene mit den meisten Bewegungen gibt die Länge vor. "
                   "Kürze dort die Bewegungen, dann werden alle Clips kürzer.",
                   f"only about {rede:.0f} s of speech in {dauer:.0f} s. All clips have the same length, set by the scene with the most movements. "
                   "Shorten the movements there and all clips get shorter.")
    return msg(f"nur etwa {rede:.0f} s Text auf {dauer:.0f} s. Die Figur kann die Zeit mit Wiederholungen oder Fantasiesprache füllen. "
               "Besser: Clip-Länge „Passend zum Dialog“ und eine kürzere Filmlänge in Schritt 2.",
               f"only about {rede:.0f} s of speech in {dauer:.0f} s. The character may fill the time with repeated or made-up words. "
               "Better: clip length “Match the dialogue” and a shorter film in step 2.")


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
            result.append(dict(clip=nr,text=text,rot=rot,hart=drehbuch.sprechdauer([g["dialog"] for g in gruppen if g["dialog"]])>planer._clip_dauer(f)))
        elif leer:=leerlauf(beats,[g["dialog"] for g in gruppen if g["dialog"]],planer._clip_dauer(f),(p.get("cliplaenge") or "auto")=="auto"):
            result.append(dict(clip=nr,text=leer,rot=False,hart=False,leer=True))
    if [r["id"] for r in zuordnung]!=[a["id"] for a in p["beats"]]:
        raise ValueError(msg("Handlungen und Clipzuordnung prüfen.", "Check actions and clip assignment."))
    p["beat_plan"]=zuordnung
    p["zeitbudget"]=result


def abdeckung(p,nr,texte,hinweis):
    # Nach manuellen Änderungen muss die bestätigte Formulierung weiterhin im
    # zugeordneten Takt nachweisbar sein. Rede zählt nie als sichtbare Aktion.
    index={a["id"]:a for a in p["beats"]}
    import requisiten,regieliste
    takte=requisiten.ablauf(p,nr,einzeln=True)
    saetze={k:v for t in takte for k,v in t["saetze"].items()}
    if takte and texte:
        for z,teil in [(takte[0]["anfang"],texte[0].split("<d>")[0].split("Final state:")[0]),
                       (takte[-1]["schluss"],texte[-1].partition("Final state:")[2])]:
            for wert in regieliste.sichtbar(z):
                if wert.casefold() not in teil.casefold():
                    hinweis(1,"","Zustand fehlt · "+wert,"Missing state · "+wert,True)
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
        ziel=norm(saetze.get(a["id"],satz(a)))
        ganz=norm(teil)
        pos=ganz.find(ziel,cursor.get(key,0))
        if pos<0 and im_clip([norm(ganz[cursor.get(key,0):])],ziel,satz(a)):
            continue   # Test Z9: gleiche Bewegung, nur anderer Artikel ("the single food basket")
        if pos<0:
            label=a["id"]+" · "+a["text"]
            woanders=im_clip(texte,ziel,satz(a))
            stuecke=[s for s in re.split(r"\.\s+",satz(a)) if s.strip()]
            if len(stuecke)>1 and all(im_clip([teil],s) for s in stuecke):
                # Test 2.4.1-A: „vergleicht Karte und Spuren“ wurde zu zwei Sätzen, zwischen denen etwas anderes stand. Das sperrt nicht mehr.
                hinweis(i,"",label+" – steht im Prompt, nur in anderer Reihenfolge."," ".join((label,"– is in the prompt, only in a different order.")),False)
                continue
            hinweis(i,"",label+(" – steht an anderer Stelle im Clip. Reihenfolge oder Sprechzeile prüfen." if woanders else " – fehlt, geändert oder verschoben."),
                    label+(" – appears elsewhere in the clip. Check the order or the spoken line." if woanders else " – missing, changed or moved."),a["pflicht"])
        else:
            cursor[key]=pos+len(ziel)-1


def _locker(s):
    """Vergleich ohne Artikel: „presses the single food basket“ ist dieselbe Bewegung wie „presses the food basket“."""
    return " "+" ".join(w for w in re.findall(r"\w+",s.casefold()) if w not in ("the","a","an","single"))+" "


def im_clip(texte,*fassungen):
    ganz=_locker(" ".join(re.sub(r"Final state:[^.]*\.?"," ",re.sub(r"<d>.*?</d>"," . ",t,flags=re.I|re.S)) for t in texte))
    return any(_locker(f).strip() and _locker(f) in ganz for f in fassungen)


def verteilen(p, szenen, fenster):
    """Erst bei bestätigter Liste. Nie innerhalb einer Dialogzeile schneiden."""
    import planer
    gruppen=[]
    stumm={}
    for nr,s in enumerate(szenen,1):
        if not s["dialoge"] and len(fenster)>1:
            rows=am_takt(p,dict(nr=nr))
            if len(rows)>1:
                stumm[str(nr)]=[a["id"] for a in rows]
                for j,a in enumerate(rows,1):
                    gruppen.append((nr,j,None,max(.5,reserve(a))))
                continue
        for j,d in enumerate(s["dialoge"] or [None],1):
            t=dict(nr=nr,zeile=j)
            aktionen=am_takt(p,t)+am_takt(p,t,True)
            kosten=sum(reserve(a) for a in aktionen)
            gruppen.append((nr,j,d,max(.5,kosten+(drehbuch.sprechdauer([d]) if d else 0))))
    if len(gruppen)<len(fenster):
        dauer=planer._clip_dauer(fenster[0])
        raise ValueError(msg(f"Maestro liefert {len(fenster)} Clips zu etwa {dauer:.1f} s, das Drehbuch hat aber nur {len(gruppen)} Dialogtakte. "
                             "Abhilfe: „Clip-Länge: Passend zum Dialog“ wählen, eine kleinere Auflösung nehmen (Maestro erlaubt dann längere Clips) "
                             "oder Szenen aufteilen.",
                             f"Maestro provides {len(fenster)} clips of about {dauer:.1f} s, but the script only has {len(gruppen)} beats. "
                             "Fix: set “Clip length” to match the dialogue, use a smaller resolution (Maestro then allows longer clips) "
                             "or split scenes."))
    import aussen
    grenze=aussen.start(p)
    if grenze and len(fenster)<2:
        raise ValueError(aussen.fenster_noetig())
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
            innen=grenze and any(g[0]<grenze for g in gruppen)
            if k and nr==grenze and any(int(s.split(".")[0])<grenze for s,c in slots.items() if c==f["index"]):
                break   # draußen beginnt ein eigener Clip
            if k and i+1<len(fenster) and not (innen and i+2==len(fenster)) and abs(summe-ziel)<=abs(summe+kosten-ziel):
                break
            gruppen.pop(0)
            slots[f"{nr}.{j}"]=f["index"]
            if d:
                plan[f["index"]].append(d)
            summe+=kosten
        sekunden-=dauer
        rest-=summe
    p["beat_stumm"]=stumm
    p["beat_slots"]=slots
    return plan


def stand(p):
    """Einmalige Zeitfreigabe an den angezeigten Plan binden."""
    import hashlib,json
    daten={k:p.get(k) for k in ("name","beats","szenen","dauer","fenster","beat_slots","beat_stumm","dialog_plan","prepared_id")}
    daten["texte"]=[(x.get("video_prompt"),x.get("image_prompt")) for x in p.get("prompts",[])]
    return hashlib.sha256(json.dumps(daten,sort_keys=True,default=str).encode()).hexdigest()
