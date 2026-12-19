"""Projektwörterbuch und zeitlich geordnete Zustände, ohne Änderungen an der Rede."""
import re
from dataclasses import dataclass, field

import drehbuch

REGEL = """For each physical prop in the script include a motive in this format:
German noun = a single fixed English description: initial position → holder → final position.
Use this exact English name throughout. Do not invent props. In each shot give only one short
visible action, expression or camera direction. The assistant inserts speech and tracked states.
Do not anticipate later actions or describe a future handoff."""
GREIFEN = r"hebt|hält|übernimmt|nimmt|erhält|lifts|holds|takes|receives|accepts|picks up|trägt|carries|greift sich"
GEBEN = r"gibt|übergibt|reicht|hands|passes|gives|übergibt"
ABLEGEN = r"stellt|legt|places|puts|sets"
ORTE = {"theke":"counter","tisch":"table","boden":"floor","sofa":"sofa","bank":"bench","stuhl":"chair",
        "regal":"shelf","tresen":"counter","counter":"counter","table":"table","floor":"floor","bench":"bench","shelf":"shelf"}
NEIN = r"\b(?:kein\w*|nicht|ohne|never|not|no|without)\s+(?:[\w-]+\s+){0,4}$"


@dataclass
class Objekt:
    de: str
    en: str
    muster: re.Pattern
    start: str = ""
    farbe: str = ""
    weg: list = field(default_factory=list)
    def genannt(self, s):
        return any(not re.search(NEIN,s[:m.start()],re.I) for m in self.muster.finditer(s))


def ort(s):
    m = re.search(r"\b("+"|".join(ORTE)+r")\b",s,re.I)
    return "on the "+ORTE[m[0].lower()] if m else ""


def inventar(p):
    from kontinuitaet import DINGE, TRAGBAR, wort, quelle
    text = quelle(p)
    if not text:
        return {}
    obj = {}
    for key in TRAGBAR:
        ding = Objekt(DINGE[key][0], key, wort(key))
        if ding.genannt(text):
            obj[key] = ding
    # Neue Begriffe werden über die zweisprachige Konzeptzeile verknüpft.
    kandidaten = re.findall(r"\b(?:hebt|nimmt|hält|übergibt|trägt|legt|stellt|greift nach)\s+"
        r"(?:den|die|das|eine[nmr]?|dem|der)\s+(?:[a-zäöüß-]+\s+){0,5}([A-ZÄÖÜ][\w-]+)",text)
    kandidaten = [n for n in dict.fromkeys(kandidaten) if not any(o.genannt(n) for o in obj.values())]
    kandidaten = [n for n in kandidaten if not re.fullmatch(
        r"Arm|Ärmchen|Hand|Hände|Kopf|Blick|Bein|Fuß|Stimme|Finger|Augen|Mund|Schultern|Faust|Atem",n,re.I)]
    for zeile in (p.get("konzept") or {}).get("motive",[]) or []:
        links,_,pfad = str(zeile).partition(":")
        de,sep,en = links.partition("=")
        if not sep:
            if len(kandidaten)==1 and re.match(r"^(?:a single|one|a|an) ",de,re.I):
                en,de = de,kandidaten[0]
            elif re.match(r"^(?:a single|one) ",de,re.I) and de.lower() in text.lower():
                en=de
            else:
                continue
        de=de.strip()
        en=re.sub(r"^(?:a single|one|a|an|the|single)\s+","",en.strip(),flags=re.I).lower()
        if not re.fullmatch(r"[\w-]+(?: [\w-]+){0,10}", en) or not re.fullmatch(r"[\w-]+(?: [\w-]+){0,9}",de):
            continue
        noun=de.split()[-1]
        alt=next((k for k,o in obj.items() if o.genannt(noun)),None)
        muster = re.compile(r"\b(?:"+re.escape(noun)+"|"+re.escape(en)+r")\b",re.I)
        ding=Objekt(de,en,muster)
        if not ding.genannt(text) and not alt:
            continue
        if alt:
            ding=obj[alt]
            if re.search(r"\b"+re.escape(alt)+r"$",en):
                ding.en=en
        else:
            obj[en]=ding
        ding.weg=[x.strip() for x in re.split("→|->",pfad) if x.strip()]
        ding.start=ort(ding.weg[0]) if ding.weg else ""
    # Auch ohne KI-Konzept kann eine gestreifte Zuckerstange aus dem Text stammen.
    if not any(o.genannt("Zuckerstange") for o in obj.values()) and re.search(r"\bZuckerstange\b",text,re.I):
        en="red-and-white striped candy cane" if re.search(
            r"\brot[- ](?:und[- ])?weiß\w* gestreift\w* Zuckerstange\b",text,re.I) else "candy cane"
        obj[en]=Objekt("Zuckerstange",en,re.compile(r"\b(?:Zuckerstange|candy cane)\b",re.I))
    # Bereits englische Drehbücher benötigen keine Übersetzung im Konzept.
    for m in re.finditer(r"\b(?:a single|one)\s+([\w-]+(?:\s+(?!(?:and|in|to|on|at|from|with|for)\b)[\w-]+){0,6})",text):
        en=m[1].lower()
        if not any(o.genannt(en) for o in obj.values()) and not re.search(NEIN,text[:m.start()],re.I):
            obj[en]=Objekt(en,en,re.compile(r"\b"+re.escape(en)+r"\b",re.I))
    for n in kandidaten:
        if not any(o.genannt(n) for o in obj.values()):
            obj[n]=Objekt(n,"",re.compile(r"\b"+re.escape(n)+r"\b",re.I))
    for o in obj.values():
        for m in o.muster.finditer(text):
            farbe=re.search(r"\b(rot|blau|grün|gelb|weiß|schwarz)(?:e|er|es|en|em)?\s+$",text[:m.start()],re.I)
            if farbe and not o.en.startswith(("red","blue","green","yellow","white","black")):
                o.farbe={"rot":"red","blau":"blue","grün":"green","gelb":"yellow","weiß":"white","schwarz":"black"}[farbe[1].lower()]+" "
                break
    # Becher und Tasse bleiben als Inventarschlüssel unterscheidbar.
    # Beim Glühwein ist der englische Name für alle Vorkommen gleich.
    if "cup" in obj and "mug" not in obj and re.search(r"\bglühweinbecher\b",text,re.I):
        ding = obj["cup"]
        ding.en = "mug"
        if re.search(r"\brot\w* (?:glühwein)?becher\b",text,re.I):
            ding.farbe="red "
        ding.muster = re.compile(r"\b(?:cup|mug|becher|glühweinbecher)\b",re.I)
    return obj


def kompakt(p):
    # Keine Einstellung im Projekt. Auch kopierte Antworten werden gleich behandelt.
    if any((p.get("dialog_plan") or {}).values()):
        return True
    import planer
    szenen = drehbuch.zerlegen(p.get("szenen") or "", planer.namen(p))
    return any(s["dialoge"] or re.search(r"\b(?:"+GEBEN+r"|übernimmt|receives|accepts)\b",s["text"],re.I)
               for s in szenen)


def ablauf(p,nr):
    """Je Szene ein stummer Takt oder einer je Dialog. Über Clipgrenzen fortschreiben."""
    from kontinuitaet import rollen
    namen=rollen(p)
    sz=drehbuch.zerlegen(p.get("szenen") or "",namen)
    if not sz or not str(nr).isdigit():
        return []
    nr=int(nr)
    for s in sz:
        for d in s["dialoge"]:
            if d["name"] not in namen:
                namen.append(d["name"])
    for s in sz:
        for actor in re.findall(r"\b([A-ZÄÖÜ][\w-]*)\s+(?:"+GREIFEN+"|"+GEBEN+"|"+ABLEGEN+r"|steht|sitzt|stands|sits)\b",s["text"]):
            if actor not in namen and actor not in ("Dann","Er","Sie","He","She","The"):
                namen.append(actor)
    obj=inventar(p)
    plan=p.get("dialog_plan") or {}
    ziele=[int(i) for i in sorted(plan,key=int) for d in plan[i]]
    if plan and [(d["name"],d["text"]) for s in sz for d in s["dialoge"]] != [
            (d.get("name"),d.get("text")) for i in sorted(plan,key=int) for d in plan[i]]:
        return []
    anzahl=len(p.get("fenster") or []) or len(plan) or 1
    personen=r"\b(?:"+"|".join(map(re.escape,sorted(namen,key=len,reverse=True)))+r")\b" if namen else r"(?!)"
    stand, pos, folge={}, {}, []
    for index,s in enumerate(sz):
        t=s["text"]
        start=dict(stand)
        for m in re.finditer("("+personen+r")\s+(steht|sitzt|stands|sits)\s+(hinter|vor|auf|behind|in front of|on)\s+(?:der |dem |the )?(\w+)",t,re.I):
            if m[4].lower() in ORTE:
                wo={"hinter":"behind","vor":"in front of","auf":"on"}.get(m[3].lower(),m[3].lower())
                pos[m[1]]= ("sits" if m[2].lower() in ("sitzt","sits") else "stands")+" "+wo+" the "+ORTE[m[4].lower()]
        for n in list(pos):
            if re.search(r"\b"+re.escape(n)+r"\s+(?:geht|läuft|verlässt|steht auf|walks|leaves|moves|gets up)\b",t,re.I):
                del pos[n]
        aktionen={}
        for k,o in obj.items():
            if k not in stand and o.genannt(t):
                platz = o.start or ort(t)
                if o.weg and not platz:
                    platz = next((n for n in namen if re.search(r"\b"+re.escape(n)+r"(?:['’]?s)?\b",o.weg[0],re.I)), "")
                if platz:
                    stand[k]=start[k]=platz
        for m in re.finditer(r"\b("+GREIFEN+"|"+GEBEN+"|"+ABLEGEN+r")\b([^.!?;,]*)",t,re.I):
            # Eine vorher genannte Empfängerfigur ist nicht automatisch der Handelnde.
            wer=re.findall(personen,re.split(r"[.!?]",t[:m.start()])[-1],re.I)
            if not wer or re.search(r"(?:nicht|never|not)\s*$",t[:m.start()],re.I):
                continue
            actor=wer[-1]
            rest=re.split(r"\b(?:und|and|aber|but)\b",m[2],maxsplit=1,flags=re.I)[0]
            for k,o in obj.items():
                if not o.genannt(rest) and not (len(obj)==1 and re.match(r"\s+(ihn|sie|es|it)\b",rest,re.I)):
                    continue
                if re.fullmatch(ABLEGEN,m[1],re.I):
                    ziel=ort(rest)
                elif re.fullmatch(GEBEN,m[1],re.I):
                    ziel=next((n for n in re.findall(personen,rest,re.I) if n!=actor),"")
                    if ziel and (k not in stand or (index==0 and stand[k].startswith("on ") and not o.start)):
                        # Eine explizite Übergabe benennt auch ohne Auftaktszene den Geber.
                        start[k]=actor
                else:
                    ziel=actor
                if ziel:
                    stand[k]=ziel
                    aktionen[k]=m[1].lower()
        for j,d in enumerate(s["dialoge"] or [None]):
            clip=ziele.pop(0) if d and ziele else ((index+1)*anzahl-1)//len(sz)+1
            if clip==nr:
                folge.append(dict(vor=dict(start if not j else stand),nach=dict(stand),position=dict(pos),
                                  dialog=d,szene=t,nr=index+1,aktionen=aktionen if not j else {}))
    # Stumme Aktionen gehören zum benachbarten Dialog. Die einzelnen
    # Übergänge bleiben erhalten, auch bei mehreren Besitzerwechseln.
    if not any(x["dialog"] for x in folge):
        return folge
    gruppen, vorspiel = [], []
    for x in folge:
        if x["dialog"]:
            gruppen.append(dict(x, kern=x, vorher=vorspiel, nachher=[]))
            vorspiel = []
        elif gruppen:
            gruppen[-1]["nachher"].append(x)
            gruppen[-1].update(nach=x["nach"], position=x["position"])
        else:
            vorspiel.append(x)
    return gruppen


def geruest(p,nr,shots,dauer):
    import planer, baukasten
    takte=ablauf(p,nr)
    if not takte:
        return shots
    obj=inventar(p)
    streng = kompakt(p)
    settings = baukasten.daten(p)
    gewichte=[max(1,drehbuch.sprechdauer([x["dialog"]])) if x["dialog"] else 1 for x in takte]
    aus=[]
    for i,gruppe in enumerate(takte):
        x=gruppe.get("kern",gruppe)
        src=shots[i] if i<len(shots) else {}
        name=(x["dialog"] or {}).get("name","")
        info=planer._ohne_rede(src.get("beschreibung") or "")
        info=re.split(r"Final state:|\[Shot |Only \w+ moves|\(S\d+\)",info,flags=re.I)[0]
        teile=[]
        for s in re.split(r"(?<=[.!?])\s+",info):
            if streng or re.search(r"\b(?:camera|pan|tracking shot|zoom|dolly|pullback)\b",s,re.I):
                continue
            if len(s)>160 or any(o.genannt(s) or (o.en and re.search(r"\b"+re.escape(o.en.split()[-1])+r"s?\b",s,re.I)) for o in obj.values()):
                continue
            if obj and re.search(r"\b(?:reaches|hands over|takes|grabs|passes|receives|holds|empty hands|glass|mug|prepares to|about to)\b",s,re.I):
                continue
            if x["position"] and re.search(r"\b(?:stands|sits|walks|steps|moves|foreground|background|behind|in front)\b",s,re.I):
                continue
            if re.search(r"\b(?:says|speaks|replies|asks)\b",s,re.I):
                continue
            if s.strip():
                teile.append(s.strip(" ."))
        if streng:
            # Bei einem einzigen KI-Block keine freie Handlung in Shot 1 übernehmen.
            # Kurze Mimik anhand der belegten Handlung statt neuer Requisiten.
            for figur in planer.namen(p):
                m=re.search(r"\b"+re.escape(figur)+r"\b[^.!?]*?\b(lächelt|smiles|grinst|grins)\b",x["szene"],re.I)
                if m:
                    teile=[figur+(" grins" if m[1].lower() in ("grinst","grins") else " smiles")]
                    break
            # Requisitenfreie Gesten aus einem passenden Einzelshot zulassen.
            if not teile and len(shots)==len(takte) and name:
                geste = re.fullmatch(re.escape(name)+r" (?:nods|waves|smiles|frowns|blinks|grins|shrugs|looks up|looks down|shakes (?:his|her|their) head)\.?",info.strip(),re.I)
                if geste:
                    teile=[geste[0].rstrip(".")]
        position=[n+" "+v for n,v in x["position"].items()]
        def zustand(takt):
            aktion,ende=[],[]
            for k,ziel in takt["nach"].items():
                o=obj[k]
                if not o.en:
                    continue
                vorher=takt["vor"].get(k,"")
                ding="the single "+o.farbe+o.en
                wie=""
                if vorher!=ziel:
                    if ziel.startswith("on "):
                        if vorher and not vorher.startswith("on "):
                            aktion.append(f"{vorher} places {ding} {ziel} and releases it")
                    elif vorher and not vorher.startswith("on "):
                        if re.search(r"\b(?:beiden Ärmchen|both tiny arms)\b",takt["szene"],re.I):
                            wie=" with both tiny arms"
                        elif re.search(r"\b(?:beiden Händen|both hands)\b",takt["szene"],re.I):
                            wie=" with both hands"
                        aktion.append(f"{vorher} hands {ding} to {ziel}, who takes it{wie}")
                        if vorher not in takt["nach"].values():
                            ende.append(vorher+" has empty hands")
                    elif takt["aktionen"].get(k) not in ("hält","holds","trägt","carries"):
                        if vorher:
                            frei=" with empty hands" if ziel not in takt["vor"].values() else ""
                            aktion.append(f"Initially {ding} rests {vorher}. {ziel} pauses{frei}. {ziel} then lifts {ding}")
                        else:
                            aktion.append(f"{ziel} lifts {ding}")
                ende.append(ding+" rests "+ziel if ziel.startswith("on ") else ziel+" holds "+ding+wie)
            return aktion,ende

        aktion,ende=zustand(x)
        vorlauf=[satz for y in gruppe.get("vorher",[]) for satz in zustand(y)[0]]
        folge=[]
        for y in gruppe.get("nachher",[]):
            bewegung,ende=zustand(y)
            folge.extend(bewegung)
        if name and not any(re.search(r"\b"+re.escape(name)+r"\b",z,re.I) for z in position+ende) and (obj or position):
            ende.append(name+" remains in place")
        if not streng and not ende and not position and not obj:
            original=src.get("endzustand") or (src.get("beschreibung") or "").partition("Final state:")[2]
            if original and not re.search(r"\[Shot |<d>|Final state:",original,re.I):
                ende.append(planer._ohne_rede(original).strip(" ."))
        if not ende and not position:
            ende.append((name or "The scene")+" remains in place")
        # Die Übergabe erst nach dem Dialog, falls das Drehbuch das verlangt.
        nach=""
        if x["dialog"] and re.search(r"\b(?:danach|antwortet und greift dann|after speaking|after replying)\b",x["szene"],re.I):
            nach=". ".join(aktion)
            aktion=[]
        if re.search(r"\b(?:zeigt .{0,45}auf sich|points at (?:himself|herself))\b",x["szene"],re.I) and name:
            aktion.append(name+" points at their own chest")
        if re.search(r"\b(?:plustert sich|puffs up)\b",x["szene"],re.I) and name:
            aktion.insert(0,name+" puffs up indignantly")
        if re.search(r"\bGrinsen friert ein\b",x["szene"],re.I):
            empfaenger=[n for k,n in x["nach"].items() if n!=x["vor"].get(k) and not n.startswith("on ")]
            if len(empfaenger)==1:
                nach=(nach+" "+empfaenger[0]+"'s proud grin freezes.").strip()
        if folge:
            nach=". ".join(filter(None,[nach.rstrip("."), *folge]))
        vor=position+vorlauf+aktion+teile[:1]
        wahl=baukasten.effektiv(settings,x["nr"])
        kamera=wahl.get("camera")
        if kamera in ("static camera","slow pan","tracking shot","slow zoom","slow pullback"):
            vor.insert(0,kamera.capitalize())
        elif i==0 and (streng or p.get("art")=="kurzfilm"):
            vor.insert(0,"The camera stays steady")
        if wahl.get("framing") in ("wide shot","medium shot","close-up","extreme close-up"):
            vor.insert(0,wahl["framing"].capitalize())
        if not vor:
            vor=[name+" stays in place" if name else "The camera stays steady"]
        aus.append(dict(start_sek=dauer*sum(gewichte[:i])/sum(gewichte),dialoge=[x["dialog"]] if x["dialog"] else [],danach=nach,
                        beschreibung=". ".join(vor)+". Final state: "+", ".join(position+ende)+"."))
    return aus
