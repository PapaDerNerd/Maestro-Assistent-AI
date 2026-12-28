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


def motive(p, zeilen):
    """Übernehme bestätigte Projektnamen, ohne den Verlauf neu zu schreiben."""
    namen=dict(p.get("requisit_namen") or {})
    aus=[]
    for z in zeilen:
        links,sep,weg=z.partition(":")
        de=links.partition("=")[0].strip()
        if de in namen:
            links=de+" = a single "+namen.pop(de)
        aus.append(links+sep+weg)
    return aus+[de+" = a single "+en for de,en in namen.items()]


def pronomen(p,name):
    figur = next((b for b in p.get("bilder",[]) if b.get("label")==name),{})
    if figur.get("pronomen") in ("his","her","their"):
        return figur["pronomen"]
    beschreibung = " ".join(str(figur.get(k) or "") for k in ("beschreibung","steckbrief"))
    if re.search(r"\b(?:she|her|female|woman|frau|weiblich)\b",beschreibung,re.I):
        return "her"
    if re.search(r"\b(?:he|his|male|man|mann|männlich)\b",beschreibung,re.I):
        return "his"
    return {"mallemaus":"her","tom":"his","bernd":"his","dino":"his"}.get(name.casefold(),"their")


# Körperteile sind nie Requisiten, auch wenn ein Modell sie als Gegenstand meldet.
KOERPER = re.compile(r"\b(?:Arme?|Armen|Ärmchen|Hand|Hände|Händen|Händchen|Kopf|Blick|Beine?|Beinen|Fuß|Füße|Füßen|Stimme|Finger|Fingern|"
                     r"Mittelfinger|Zeigefinger|Auge|Augen|Mund|Maul|Schulter|Schultern|Faust|Fäuste|Atem|Brust|Bauch|Rücken|Schwanz|"
                     r"Pfoten?|Krallen?|Nase|Schnauze|Schnabel|Wangen?|Lippen?|Kinn|Stirn|Zähne|Zunge|Gesicht|Grinsen|Lächeln|Haare?|"
                     r"hands?|arms?|fingers?|thumbs?|fists?|heads?|eyes?|eyebrows?|ears?|legs?|knees?|foot|feet|mouth|lips?|face|cheeks?|chin|"
                     r"forehead|shoulders?|elbows?|hips?|tail|paws?|claws?|snout|tongue|teeth|hair|voice|smile|grin|gaze)",re.I)


MOEBEL = re.compile(r"[\w-]*(?:tisch|theke|tresen|regal|sofa|boden)",re.I)
HAFTET = re.compile(r"\b(?:kleb(?:t|en)|haft(?:et|en)|häng(?:t|en))\s+(?:[\w-]+\s+)?(?:an|auf|in|um)\s+"
                    r"(?:seine[rmn]?|ihre[rmn]?|dem|den|der|[A-ZÄÖÜ][\w-]+)\s+(?:"+KOERPER.pattern.removeprefix(r"\b")+r")\b",re.I)


def haftend(text,de):
    """Streusel an der Schnauze sind Aussehen, kein Gegenstand auf dem Tisch."""
    teile=[t for t in re.split(r"[.!?;,]",text) if re.search(r"\b"+re.escape(de)+r"\b",t)]
    return bool(teile) and all(HAFTET.search(t) for t in teile)


def inventar(p):
    from kontinuitaet import DINGE, TRAGBAR, wort, quelle
    from prompt_sprache import KEIN_DING
    text = quelle(p)
    if not text:
        return {}
    obj = {}
    for key in TRAGBAR:
        ding = Objekt(DINGE[key][0], key, wort(key))
        if ding.genannt(text):
            obj[key] = ding
    # Neue Begriffe werden über die zweisprachige Konzeptzeile verknüpft.
    kandidaten = re.findall(r"\b(?:hebt|nimmt|hält|übergibt|trägt|legt|stellt|greift nach|mit|reicht|gibt)\s+"
        r"(?:den|die|das|eine[nmr]?|dem|der)\s+(?:[a-zäöüß-]+\s+){0,5}([A-ZÄÖÜ][\w-]+)",text)
    kandidaten = [n for n in dict.fromkeys(kandidaten) if not any(o.genannt(n) for o in obj.values())]
    kandidaten = [n for n in kandidaten if not KOERPER.fullmatch(n) and n.lower() not in ORTE and not KEIN_DING.fullmatch(n)]
    # Kurzform und Kompositum sind dasselbe Objekt, sofern die Zuordnung eindeutig ist.
    projektliste={k:v for k,v in (p.get("requisit_namen") or {}).items() if not KOERPER.fullmatch(k)}
    langformen=list(dict.fromkeys(kandidaten+list(projektliste)))
    kurz={}
    for key,o in list(obj.items()):
        lang=[de for de in langformen if de!=o.de and de.casefold().endswith(o.de.casefold())]
        if len(lang)==1 and o.de not in projektliste:
            de=lang[0]
            kurz[de]=o.muster.pattern
            o.muster=re.compile(o.muster.pattern+r"|\b"+re.escape(de)+r"\b",re.I)
            o.de=de
            o.en=projektliste.get(de,"")
    for zeile in motive(p,(p.get("konzept") or {}).get("motive",[]) or []):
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
        if KOERPER.fullmatch(de):
            continue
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
            if not ding.en or re.search(r"\b"+re.escape(alt)+r"$",en):
                ding.en=en
                ding.muster=re.compile(ding.muster.pattern+"|"+muster.pattern,re.I)
        else:
            obj[en]=ding
        ding.weg=[x.strip() for x in re.split("→|->",pfad) if x.strip()]
        ding.start=ort(ding.weg[0]) if ding.weg else ""
    # Bereits englische Drehbücher benötigen keine Übersetzung im Konzept.
    for m in re.finditer(r"\b(?:a single|one)\s+([\w-]+(?:\s+(?!(?:and|in|to|on|at|from|with|for)\b)[\w-]+){0,6})",text):
        en=m[1].lower()
        if KOERPER.fullmatch(en.split()[0]) or KOERPER.fullmatch(en.split()[-1]):
            continue   # "with one hand" ist kein Gegenstand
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
    for o in obj.values():
        neu = (p.get("requisit_namen") or {}).get(o.de)
        if neu:
            o.en, o.farbe = neu, ""
            o.muster = re.compile(r"\b(?:"+re.escape(o.de)+"|"+re.escape(neu)+"|"+kurz.get(o.de,o.muster.pattern)+r")\b",re.I)
    return obj


def platz_uebernehmen(p, g):
    """False, wenn das Drehbuch den Gegenstand bewegt. Sonst bekommt der Vorschlag g seinen festen Platz."""
    kopf=(g.get("name") or "").casefold().split()[-1:]
    treffer=[k for k,o in inventar(p).items() if kopf and (o.en or "").casefold().split()[-1:]==kopf]
    if len(treffer)!=1:
        return not treffer
    n=len(p.get("fenster") or []) or len(p.get("dialog_plan") or {}) or 1
    stand={x[f].get(treffer[0],"") for i in range(1,n+1) for x in ablauf(p,i,einzeln=True) for f in ("vor","nach")}-{""}
    if len(stand)>1 or any(not s.startswith("on ") for s in stand):
        return False
    if stand and not g.get("lage"):
        g["lage"]="is "+stand.pop()
    return True


def promptnamen(p):
    """Dieselbe Namensquelle für Konzept und nachträgliche Korrektur."""
    namen={o.de:o.farbe+o.en for o in inventar(p).values() if o.en}
    return namen


def kompakt(p):
    # Keine Einstellung im Projekt. Auch kopierte Antworten werden gleich behandelt.
    if any((p.get("dialog_plan") or {}).values()):
        return True
    import planer
    szenen = drehbuch.zerlegen(p.get("szenen") or "", planer.namen(p))
    return any(s["dialoge"] or re.search(r"\b(?:"+GEBEN+r"|übernimmt|receives|accepts)\b",s["text"],re.I)
               for s in szenen)


SEITE=r"\b(?:(links|linke[nr]?|left)|(rechts|rechte[nr]?|right))\b(?! (?:hand|arm|ärmchen|hände|hands|arms|bein|fuß|leg|foot|auge|eye)\b)"


AUFTRITT=re.compile(r"(?:enters|(?:steps|walks|comes|runs|strolls|hurries|moves|rides|rushes)\b[^.]*\b(?:in|into (?:the )?(?:frame|picture|image|shot|view|scene|room|caf[eé]|bar)))\b",re.I)


def noch_draussen(p,nr,takt):
    """Figuren, die laut Handlungsliste erst in diesem oder einem späteren Takt ins Bild kommen.
    Ihr Platz aus Schritt 6 gilt nicht, sonst stehen sie schon im ersten Bild."""
    import planer
    aus,gesehen=set(),set()
    plan={b["id"]:(b["clip"],b["takt"]) for b in p.get("beat_plan",[])}
    namen=planer.namen(p)
    for a in p.get("beats") or []:
        en=a.get("en") or ""
        for n in namen:
            if n in gesehen or not re.search(r"(?<!\w)"+re.escape(n)+r"(?!\w)",en):
                continue
            gesehen.add(n)
            if en.startswith(n+" ") and AUFTRITT.match(en[len(n)+1:].split(". ")[0]) and plan.get(a["id"],(0,0))>=(nr,takt):
                aus.add(n)
    return aus


def auftritt_klaeren(vor,draussen,sichtbar):
    """Genau ein Auftritt von genau einer Seite. Ohne das zeigte H3 Onkel Bernd im Café doppelt (23.12.2026)."""
    aus=[]
    for satz in vor:
        for n in draussen:
            m=re.fullmatch(re.escape(n)+r" (?:enters|(?:\w+) (?:in|into)) ?(?:the )?(?:frame|picture|image|shot|view|scene)?",satz)
            if m:
                seite="left" if any(re.search(r"(?<!\w)"+re.escape(n)+r" is on the left side",s) for s in vor) else "right"
                satz+=f" from the {seite} side"
        aus.append(satz)
    if sichtbar:
        # Vor dem ersten Satz über eine sichtbare Figur, nach Ausschnitt und Kamera
        i=next((k for k,s in enumerate(aus) if any(s.startswith(n+" ") for n in sichtbar)),len(aus))
        aus.insert(i,"At first only "+" and ".join(sichtbar)+(" is" if len(sichtbar)==1 else " are")+" in the picture")
    return aus


def sitzt_schon(vor,aktionen):
    """'sits at the table' las H3 als Bewegung: Tante Marie stand im ersten Bild und setzte sich erst (23.12.2026).
    Nur der Ausgangszustand wird umgeschrieben, ein Hinsetzen aus der Handlung bleibt."""
    aktionen={a.strip(" .") for a in aktionen}
    return [s if s in aktionen else re.sub(r"^([\w-]+(?: [\w-]+)?) (?:sits|is seated)(?! down\b)\b",r"\1 is already seated",s) for s in vor]


def sitzt_und_steht(saetze):
    text=" ".join(saetze)
    return bool(re.search(r"\b(?:sits|is seated)\b",text) and re.search(r"\bstands\b",text))


def feste_seiten(p,position):
    """Jeder Clip wird einzeln gerendert. Ohne feste Bildseite tauschen zwei Figuren von Clip zu Clip den Platz."""
    import dialogplan
    if not p.get("beats") or len(position)!=2:
        return ""
    namen=[b.get("label","") for b in p.get("bilder") or [] if b.get("rolle")=="character" and b.get("label")]
    wer={}
    for s in position:
        m=re.fullmatch(r"(.+?) is in the (?:foreground|background)",s.strip(" ."),re.I)
        n=next((n for n in namen if m and n.casefold()==m[1].casefold()),"")
        if not n:
            return ""
        wer[n]=1
    paar=[n for n in namen if n in wer]
    if len(paar)!=2:
        return ""
    # Regieentscheidungen aus Schritt 6 gehen vor, danach das Drehbuch.
    for text in (dialogplan.regieentscheidungen(p),drehbuch_ohne_rede(p)):
        wahl={n:s for n in paar if (s:=seite(text,n))}
        if len(set(wahl.values()))==2:
            paar=sorted(paar,key=lambda n:wahl[n])
            break
        if len(wahl)==1:
            n,s=next(iter(wahl.items()))
            andere=next(x for x in paar if x!=n)
            paar=[n,andere] if s=="left" else [andere,n]
            break
        if wahl or re.search(SEITE,text,re.I):
            return ""   # unklare oder widersprüchliche Angabe nicht überstimmen
    return f"{paar[0]} is on the left side of the frame, {paar[1]} is on the right side"


def seite(text,name):
    """'batman steht links' -> left"""
    m=re.search(r"(?<!\w)"+re.escape(name)+r"\b[^.,;:?!\n]{0,40}?"+SEITE,text or "",re.I)
    return "" if not m else "left" if m[1] else "right"


def drehbuch_ohne_rede(p):
    return "\n".join(z for z in (p.get("szenen") or "").splitlines() if not re.match(r"\s*[\w .()-]{1,40}:",z))


def ablauf(p,nr,einzeln=False):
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
            if actor.casefold() not in {n.casefold() for n in namen} and actor not in ("Dann","Er","Sie","He","She","The"):
                namen.append(actor)
    obj=inventar(p)
    plan=p.get("dialog_plan") or {}
    ziele=[int(i) for i in sorted(plan,key=int) for d in plan[i]]
    if plan and [(d["name"].casefold(),d["text"]) for s in sz for d in s["dialoge"]] != [
            (str(d.get("name")).casefold(),d.get("text")) for i in sorted(plan,key=int) for d in plan[i]]:
        return []
    anzahl=len(p.get("fenster") or []) or len(plan) or 1
    personen=r"\b(?:"+"|".join(map(re.escape,sorted(namen,key=len,reverse=True)))+r")\b" if namen else r"(?!)"
    import regieliste
    besitz,zustaende={},{}
    gesehen={}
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
        if not p.get("beats"):
            aktionen={}
            ankunft = re.search("("+personen+r")\s+stellt sich\b([^.!?]*?)\s+neben ("+personen+r")\b",t,re.I)
            if ankunft:
                for k,o in obj.items():
                    if o.genannt(ankunft[2]):
                        stand[k]=start[k]=ankunft[1]
            for k,o in obj.items():
                if k not in stand and o.genannt(t):
                    platz = o.start or ort(t)
                    if o.weg and not platz:
                        platz = next((n for n in namen if re.search(r"\b"+re.escape(n)+r"(?:['’]?s)?\b",o.weg[0],re.I)), "")
                    if platz:
                        stand[k]=start[k]=platz
            for m in re.finditer(r"\b("+GREIFEN+"|"+GEBEN+"|"+ABLEGEN+r")\b([^.!?;,]*)",t,re.I):
                if re.match(r"\s+sich\b",m[2],re.I):
                    continue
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
        ids=p.get("beat_stumm",{}).get(str(index+1),[]) if p.get("beats") and not s["dialoge"] else []
        for j,d in enumerate(s["dialoge"] or [None]*max(1,len(ids))):
            clip=ziele.pop(0) if d and ziele else ((index+1)*anzahl-1)//len(sz)+1
            if not d and (dort:=[int(c) for c,t_ in (p.get("szenen_plan") or {}).items() if index in t_ and int(c)<=anzahl]):
                clip=max(dort)
            if p.get("beats"):
                clip=p.get("beat_slots",{}).get(f"{index+1}.{j+1}",clip)
                takt=dict(zeile=j+1,dialog=d,nr=index+1,position=dict(pos),szene=t if not j else "")
                import dialogplan
                gesehen[clip]=gesehen.get(clip,0)+int(bool(d))
                i=max(1,gesehen[clip])
                positionen=p.get("standorte",{}).get(str(clip),{}).get(str(i),{})
                takt["fenster"]=any(r.startswith("Seen from outside, ") for r in dialogplan.verankern(p,positionen)[1])
                takt["reden"]=plan.get(str(clip),[])
                if ids:
                    takt["beat_ids"]=[ids[j]]
                regieliste.fortschreiben(p,takt,obj,namen,besitz,zustaende)
                if clip==nr:
                    folge.append(takt)
                continue
            if clip==nr:
                folge.append(dict(vor=dict(start if not j else stand),nach=dict(stand),position=dict(pos),
                                  zeile=j+1,dialog=d,szene=t if not j else "",ankunft=ankunft if not j else None,nr=index+1,aktionen=aktionen if not j else {}))
    # Stumme Aktionen gehören zum benachbarten Dialog. Die einzelnen
    # Übergänge bleiben erhalten, auch bei mehreren Besitzerwechseln.
    if einzeln or not any(x["dialog"] for x in folge):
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


def zusatzaktion(p,takt,texte,obj):
    """Nur einer konkreten Drehbuchzeile zugeordnete freie Bewegung zulassen."""
    import planer, kontinuitaet
    sz=takt["szene"]
    if not sz:
        return ""
    for figur in kontinuitaet.rollen(p):
        m=re.search(r"\b"+re.escape(figur)+r"\s+(winkt|nickt|lacht|lächelt|grinst|zuckt mit den Schultern)\b",sz,re.I)
        if m:
            return figur+" "+{"winkt":"waves","nickt":"nods","lacht":"laughs","lächelt":"smiles",
                              "grinst":"grins","zuckt mit den schultern":"shrugs"}[m[1].lower()]
    m=re.search(r"\b([\w-]+) dreht sich (langsam )?um\b",sz,re.I)
    return m[1]+(" slowly" if m[2] else "")+" turns around" if m else ""


FESTE_KAMERA = "Static locked-off camera"


def _ortsfester_dialog(p, nr, takte, settings):
    import baukasten
    if p.get("art") != "kurzfilm" or sum(bool(t["dialog"]) for t in takte) < 2:
        return False
    orte = (p.get("standorte") or {}).get(str(nr), {})
    ausschnitt = set()
    for i, gruppe in enumerate(takte, 1):
        for x in [*gruppe.get("vorher", []), gruppe.get("kern", gruppe), *gruppe.get("nachher", [])]:
            w = baukasten.effektiv(settings, x["nr"])
            if (w.get("camera") not in (None, "", "static camera")
                    or w.get("transition") not in (None, "", "continuous shot")):
                return False
            if x["ankunft"] or re.search(
                    r"\b(?:schwenk\w*|kamera\w*fahrt\w*|kameraschwenk\w*|zoom\w*|schnitt|gegenschuss|"
                    r"totale|nahaufnahme|wide shot|close-up|pan|tracking shot|pullback|cut|"
                    r"geht|läuft|verlässt|betritt|walks?|runs?|steps?|enters?|exits?)\b", x["szene"], re.I):
                return False
            stand = orte.get(str(i), {}) if p.get("hybrid") else x["position"]
            ausschnitt.add((w.get("framing") or "", w.get("angle") or "", tuple(sorted(stand.items()))))
    return len(ausschnitt) == 1


def geruest(p,nr,shots,dauer,aktionen=None):
    import planer, baukasten, dynamik, handlung
    takte=ablauf(p,nr)
    if not takte:
        return shots
    obj=inventar(p)
    streng = kompakt(p)
    texte={a["nr"]:a.get("aktion") for a in (aktionen or []) if isinstance(a,dict) and type(a.get("nr")) is int}
    settings = baukasten.daten(p)
    gewichte=[max(1,drehbuch.sprechdauer([x["dialog"]])) if x["dialog"] else 1 for x in takte]
    figuren=list(dict.fromkeys([t["dialog"]["name"] for t in takte if t["dialog"]]+planer.namen(p)))
    kurz = any((t["dialog"] or {}).get("emotion") not in (None, "neutral") for t in takte)
    fest = _ortsfester_dialog(p, nr, takte, settings)
    def angenommen(regie):
        return regie.get("kamera") if regie.get("angenommen") else ""
    if any(angenommen(dynamik.takt(p,t)) not in (None,"","static camera") and
           not baukasten.effektiv(settings,t["nr"]).get("camera") for t in ablauf(p,nr,einzeln=True)):
        fest=False
    vorige_position = None
    phasenliste=[]
    mindestzeit=[]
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
            if re.search(r"\b(?:says|speaks|replies|asks|exclaims|whispers)\b",s,re.I):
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
        if p.get("hybrid"):
            x["position"] = dict(p.get("standorte",{}).get(str(nr),{}).get(str(i+1),{}))
        if not p.get("hybrid") and not x["position"] and len(planer.namen(p))==2 and name and p.get("format")=="9:16":
            a,b=planer.namen(p)
            x["position"]={a:"is in the foreground",b:"is slightly further back"}
        import aussen,dialogplan,regieliste
        draussen=set()
        if p.get("beats"):
            weg=regieliste.abwesend(x["anfang"])|regieliste.verlagert(x["anfang"])
            figuren=[n for n in dict.fromkeys([t["dialog"]["name"] for t in takte if t["dialog"]]+planer.namen(p)) if n.casefold() not in weg]
            x["position"]={n:v for n,v in x["position"].items() if n.casefold() not in weg}
            draussen=noch_draussen(p,nr,i+1)
            x["position"]={n:v for n,v in x["position"].items() if n not in draussen}
        verortet,barrieren=dialogplan.verankern(p,x["position"])
        position=[n+" "+v for n,v in verortet.items()]
        stille_vor_rede=False
        def zustand(takt):
            nonlocal stille_vor_rede
            aktion,ende=[],[]
            sz=takt["szene"]
            ankunft=takt["ankunft"]
            if ankunft:
                aktion.append(f"{ankunft[1]} steps up beside {ankunft[3]}")
            musterung=re.search(r"\b([\w-]+) mustert (ihn|sie)\b",sz,re.I)
            if musterung:
                wen="him" if musterung[2].lower()=="ihn" else "her"
                aktion.append(musterung[1]+" looks "+wen+" up and down"+
                              (" with a sceptical raised eyebrow" if "pikiert" in sz.lower() else "")+
                              (", then grins" if "grinst" in sz.lower() else ""))
            if re.search(r"\b(?:beide lachen|both laugh)\b",sz,re.I):
                paar=" and ".join(figuren) if len(figuren)==2 else "Both"
                aktion.append(paar+" burst out laughing, looking at each other")
            for k,ziel in takt["nach"].items():
                o=obj[k]
                if not o.en:
                    continue
                vorher=takt["vor"].get(k,"")
                ding="the single "+o.farbe+o.en
                wie=""
                if ankunft and ziel==ankunft[1]:
                    aktion.append(ziel+" holds "+ding)
                if not ziel.startswith("on ") and re.search(r"\b"+re.escape(ziel)+r"\s+steckt\b[^.!?]*\bin den Mund\b",sz,re.I) and (o.genannt(sz) or len(obj)==1):
                    wie=" with its end in "+pronomen(p,ziel)+" mouth"
                    aktion.append(ziel+" puts the end of "+ding+" in "+pronomen(p,ziel)+" mouth")
                if vorher!=ziel:
                    if ziel.startswith("on "):
                        if vorher and not vorher.startswith("on "):
                            aktion.append(f"{vorher} places {ding} {ziel} and releases it")
                    elif vorher and not vorher.startswith("on "):
                        if re.search(r"\b(?:beiden Ärmchen|both tiny arms)\b",takt["szene"],re.I):
                            wie=" with both tiny arms"
                        elif re.search(r"\b(?:beiden Händen|both hands)\b",takt["szene"],re.I):
                            wie=" with both hands"
                        pause=""
                        if takt is x and p.get("hybrid") and x.get("dialog") and not re.search(
                                r"\b(?:während|gleichzeitig|dabei|while|simultaneously)\b",takt["szene"],re.I):
                            pause="Before speaking, " if kurz else "In silence, "
                        if pause and any(r.startswith("Seen from outside, ") for r in barrieren):
                            ende_fenster = "" if kurz else " before anyone speaks"
                            aktion.append(f"{pause}{vorher} hands {ding} through the window to {ziel}, who takes it{wie}{ende_fenster}")
                        else:
                            aktion.append(f"{pause}{vorher} hands {ding} to {ziel}, who takes it{wie}")
                        if vorher not in takt["nach"].values():
                            ende.append(vorher+" has empty hands")
                    elif takt["aktionen"].get(k) not in ("hält","holds","trägt","carries"):
                        if vorher:
                            frei=" with empty hands" if ziel not in takt["vor"].values() else ""
                            if takt is x and p.get("hybrid") and x.get("dialog"):
                                stille_vor_rede=True
                            ruhig=(" before speaking" if kurz else " in silence") if takt is x and stille_vor_rede else ""
                            aktion.append(f"Initially {ding} rests {vorher}. {ziel} pauses{frei}. {ziel} then lifts {ding}{ruhig}")
                        else:
                            aktion.append(f"{ziel} lifts {ding}")
                ende.append(ding+" rests "+ziel if ziel.startswith("on ") else ziel+" holds "+ding+wie)
            if streng and not aktion and (takt is not x or not teile) and not re.search(
                    r"\b(?:plustert|zeigt|puffs|points|steht|sitzt|stands|sits)\b",sz,re.I):
                if satz:=zusatzaktion(p,takt,texte,obj):
                    aktion.append(satz)
            regie=dynamik.takt(p,takt)
            if takt is not x and not fest:
                kamera_stumm=baukasten.effektiv(settings,takt["nr"]).get("camera") or angenommen(regie)
                if kamera_stumm in dynamik.KAMERAS and kamera_stumm:
                    aktion.insert(0,kamera_stumm.capitalize())
            if takt is not x:
                handlung.ergaenzen(aktion,handlung.am_takt(p,takt))
            if regie.get("vor"):
                aktion.append(regie["vor"])
            if (takt is not x or not takt["dialog"]) and regie.get("nach"):
                aktion.append(regie["nach"])
            return aktion,ende

        regie=dynamik.takt(p,x)
        if p.get("beats"):
            aktion,nach,ende=regieliste.montage(p,gruppe,obj,i==0)
            if i and not fest:   # nach einem Schnitt sagt nur der neue Platz, wo eine Figur jetzt ist
                anfang=(gruppe.get("vorher") or [x])[0]["anfang"]
                aktion=[v for (_,k),v in anfang.items() if k=="position" and v and v not in aktion]+aktion
            teile,vorlauf,folge=[],[],[]
        else:
            aktion,ende=zustand(x)
            kernende=ende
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
                aktion.append(name+" points at "+pronomen(p,name)+" own chest")
            if re.search(r"\b(?:plustert sich|puffs up)\b",x["szene"],re.I) and name:
                aktion.insert(0,name+" puffs up indignantly")
            if re.search(r"\bGrinsen friert ein\b",x["szene"],re.I):
                empfaenger=[n for k,n in x["nach"].items() if n!=x["vor"].get(k) and not n.startswith("on ")]
                if len(empfaenger)==1:
                    nach=(nach+" "+empfaenger[0]+"'s proud grin freezes.").strip()
            handlung.ergaenzen(aktion,handlung.am_takt(p,x))
            danach=[nach] if nach else []
            handlung.ergaenzen(danach,handlung.am_takt(p,x,True))
            nach=". ".join(danach)
            regie=dynamik.takt(p,x)
            if x["dialog"] and regie.get("nach"):
                nach=". ".join(filter(None,[nach.rstrip("."),regie["nach"]]))
            if folge:
                nach=". ".join(filter(None,[nach.rstrip("."), *folge]))
            if x["ankunft"] or re.search(r"\bmustert\b",x["szene"],re.I):
                teile=[]
        # Nur ein durchgehender Take erbt die räumliche Aufstellung.
        gleich = (fest or kurz) and vorige_position == (position, barrieren)
        vorige_position = (position, barrieren)
        raum = [] if fest and gleich else position + barrieren
        vor = vorlauf + ([] if kurz else raum) + aktion + teile[:1]
        if folge:
            ende.extend(e for e in kernende if e.endswith(" has empty hands") and e.split(" has ")[0] not in gruppe["nach"].values())
        # Beim Beginn einer Übergabe beide Hände nur bei eindeutiger Belegung beschreiben.
        if i==0 and len(figuren)==2 and len(obj)==1 and (not p.get("beats") or not regieliste.abwesend(x["schluss"])) and len(gruppe["nach"])==1:
            halter=next(iter(gruppe["nach"].values()))
            if halter in figuren:
                frei=next(n for n in figuren if n!=halter)
                handmikro=any(b.get("label")==frei and b.get("mikro")=="hand" for b in p.get("bilder") or [])
                haelt=any(b.get("label")==frei and (b.get("ausruestung") or "").strip() for b in p.get("bilder") or []) or any(
                    re.search(re.escape(frei)+r"\b[^.]*\b(?:holds?|holding|carries|carrying|presses|clutches)\b",a.get("en") or "",re.I) for a in p.get("beats") or [])
                if not handmikro and not haelt and frei+" has empty hands" not in ende:
                    ende.append(frei+" has empty hands")
        # Sichtbare Phasen zählen, unabhängig von Requisit, Sprache und Besetzung.
        # Aufnehmen vom Möbel hat drei Phasen: zeigen, innehalten, anheben.
        phasen=sum(len(s.rstrip(".").split(". ")) for s in vorlauf+aktion)
        if nach:
            phasen+=len(nach.rstrip(".").split(". "))
        # Beim Besitzerwechsel greifen und loslassen. Eine zeitgleiche
        # Schlussreaktion zählt bereits als zweite Phase.
        wechsel=any(k in x["vor"] and x["vor"][k]!=ziel and
                     not x["vor"][k].startswith("on ") and not ziel.startswith("on ")
                     for k,ziel in x["nach"].items())
        geplant = [a for a in handlung.clipaktionen(p,nr) if any(
            b["id"]==a["id"] and b["clip"]==nr and b["takt"]==i+1 for b in p.get("beat_plan",[]))]
        if p.get("beats"):
            # Zeigen, innehalten und anheben bzw. greifen und loslassen.
            # Kurze Gesten bekommen je eine Phase, unabhängig von Satzlänge.
            vorher=handlung.am_takt(p,x)
            def gewicht(a):
                s=x["saetze"].get(a["id"],"")
                if a.get("sekunden"):
                    return a["sekunden"]/.6
                if a["zeit"]=="parallel":
                    return 0
                if " then lifts " in s:
                    return 3
                if "who takes it" in s or a["zeit"]=="wechsel":
                    return 2
                return .5 if a["zeit"]=="teil" else 1
            phasenliste.append(sum(gewicht(a) for a in geplant))
            mindestzeit.append(sum(.6*gewicht(a) for a in vorher))
        else:
            phasenliste.append(max(2 if wechsel else 1,phasen))
        if barrieren:
            # Auch beim Ablegen und Aufnehmen dasselbe feste Element nennen.
            for wert in x["position"].values():
                if " behind the " in wert:
                    ding=wert.split(" behind the ",1)[1]
                    _,voll=dialogplan.ortsbezug(p,ding)
                    if voll!=ding:
                        vor=[re.sub(r"\bon the "+re.escape(ding)+r"\b","on the "+voll,s) for s in vor]
                    break
        wahl=baukasten.effektiv(settings,x["nr"])
        kamera=wahl.get("camera") or angenommen(regie)
        fenster=any(r.startswith("Seen from outside, ") for r in barrieren)
        if i and not fest and fenster and not kamera and not wahl.get("framing") and not re.search(
                r"\b(?:Totale|wide shot|Nahaufnahme|close-up)\b",x["szene"],re.I):
            vor.insert(0,"Keep the opening camera angle and framing through the same window")
        if fest:
            if i == 0:
                winkel = "" if wahl.get("angle") else " at eye level"
                bild = wahl.get("framing") or ("medium two-shot" if len(figuren)==2 else "medium shot")
                if not wahl.get("framing") and sitzt_und_steht(position+[*x.get("anfang",{}).values()]+[a.get("zustand","") for a in handlung.clipaktionen(p,nr)]):
                    bild = "medium wide shot with every head fully in the picture"
                if any(a.get("kamera") for a in handlung.clipaktionen(p,nr)):   # sonst widerspricht die Fahrt der festen Kamera
                    vor.insert(0, "The camera holds a steady" + (" eye-level" if winkel else "") + " " + bild + " until the final camera move")
                else:
                    vor.insert(0, FESTE_KAMERA + winkel + ", the same " + bild + " for the whole video")
        elif kamera in ("static camera","slow pan","tracking shot","slow zoom","slow pullback"):
            vor.insert(0,kamera.capitalize())
        elif i==0 and (streng or p.get("art")=="kurzfilm") and not any(a.get("kamera") for a in handlung.clipaktionen(p,nr)):
            vor.insert(0,"The camera stays steady")
        if not fest and wahl.get("framing") in ("wide shot","medium shot","close-up","extreme close-up"):
            vor.insert(0,wahl["framing"].capitalize())
        elif not fest and i==0 and any(t["dialog"] for t in takte):
            vor.insert(0,"Wide shot" if re.search(r"\b(?:Totale|wide shot)\b",x["szene"],re.I) else
                "Wide framing with full bodies and open space above" if any(a.get("gast") and a.get("ortwechsel") or a.get("gast") and a.get("quelle") for a in handlung.clipaktionen(p,nr)) else
                # Sitzt eine Figur und steht die andere, schneidet "waist up" der stehenden den Kopf ab.
                "Medium wide framing with every head fully in the picture" if sitzt_und_steht(position+[*x.get("anfang",{}).values()]+[
                    a.get("zustand","") for a in handlung.clipaktionen(p,nr)]) else "Medium close framing from the waist up")
        if not gleich and p.get("hybrid") and p.get("format") in ("9:16","3:4") and len(position)>1:
            vor.insert(0,"Stagger the characters in depth at their assigned positions, never side by side")
        if not gleich and i==0 and (seiten:=feste_seiten(p,position)):
            vor.insert(0,seiten)
            if nr>1 and "The very first frame already shows" not in " ".join(vor):
                # Sonst beginnt ein Folgeclip gern als Nahaufnahme des Referenzbilds.
                vor.insert(0,"The very first frame already shows "+" and ".join(re.findall(r"(?:^|, )(.+?) is on the",seiten))+" together at their assigned positions in the scene")
        if not fest and i==0 and p.get("hybrid") and barrieren and len(verortet)==2 and not x["ankunft"] and wahl.get("framing") not in ("close-up","extreme close-up"):
            vor.insert(0,"The very first frame already shows "+" and ".join(verortet)+" together at their assigned positions in the scene, already in motion")
        if p.get("beats") and handlung.blickwechsel(p,nr):
            blick=handlung.am_takt(p,x)
            if not handlung.schaut(blick):   # 2.4.1: Wer vorher im Clip zum Busch blickt, schaut beim Sprechen weiter dorthin
                blick=[a for t in takte[:i] for a in handlung.am_takt(p,t)+handlung.am_takt(p,t,True) if handlung.schaut([a]) and re.search(r"\b(?:at|towards?|into) the [\w -]+$",handlung.satz(a).strip(" ."),re.I)][-1:] or blick
            if x["dialog"] and len(figuren)==2 and not handlung.abgewandt(blick,figuren):
                vor.append(" and ".join(figuren)+" face each other in three-quarter profile, not the camera")
            elif x["dialog"] and name and (ziel:=next((m[1] for a in reversed(blick) if (m:=re.match(r"(?:both\b|(?:[\w -]+ and )?"+re.escape(name)+r"\b|"+re.escape(name)+r" and )"+
                    r".*\b(?:looks?|glances?|stares?|gazes?|peers?|points?) (?:\w+ly |[\w' -]{0,30}?(?=towards? ))?((?:at|towards?|into) the [\w -]{2,40})$",handlung.satz(a).strip(" ."),re.I))),"")):
                vor.append(name+" keeps the eyes "+re.sub(r"^(?:at|towards?|into)","on",ziel)+" while speaking")   # Test Z9: sonst Blick in die Kamera
        elif i==0 and len(figuren)==2 and any(t["dialog"] for t in takte) and not handlung.blickwechsel(p,nr):
            vor.append(" and ".join(figuren)+" look at each other in three-quarter profile, not at the camera")
        if kurz:
            vor = raum + vor
        if i==0 and p.get("beats") and not draussen and not aussen.start(p):
            import kurzregie
            vor = kurzregie.kulisse_satz(p,x["szene"])+vor
        if not vor and nach and p.get("beats"):
            vor=["The speaker is visible"]
        if not vor:
            vor=[name+" stays in place" if name else "The camera stays steady"]
        schluss = position + ende
        if fest:
            # Bei echter Übergabe/Ablage den neuen Zustand sichern. Ein
            # eindeutiges Anheben ist bereits im Handlungssatz belegt.
            schluss = ende or position or ["The characters remain in place"]
            if i < len(takte)-1 and ((not obj or (i > 0 and gruppe["vor"] == gruppe["nach"])) or
                    (len(obj)==1 and any(" lifts the single " in s for s in vor) and not wechsel)):
                schluss = []
        if p.get("beats"):
            zustand_am_ende=(gruppe.get("nachher") or [x])[-1]["schluss"]
            weg=regieliste.abwesend(zustand_am_ende)|regieliste.verlagert(zustand_am_ende)
            if fest and i<len(takte)-1:
                anfang=(gruppe.get("vorher") or [x])[0]
                geaendert={k:v for k,v in gruppe["nach"].items() if anfang["vor"].get(k)!=v}
                # Ein eindeutiger Hebesatz belegt den Besitzer bereits.
                if len(obj)==1 and len(geaendert)==1 and len(x["aktionen"])==1 and "lift" in x["aktionen"].values() and not gruppe.get("nachher"):
                    geaendert={}
                schluss=regieliste.besitz(geaendert,obj)+regieliste.sichtbar({
                    k:v for k,v in zustand_am_ende.items() if anfang["anfang"].get(k)!=v})
            else:
                schluss=[s for s in position if not any(s.casefold().startswith(n+" ") for n in weg)]+[
                    s for s in ende if not any(re.match(re.escape(n)+r"(?![\w-])",s,re.I) for n in regieliste.abwesend(zustand_am_ende))] or aussen.ende(p,(gruppe.get("nachher") or [x])[-1]["nr"],zustand_am_ende) or ["The scene remains steady"]
        if draussen:
            vor=auftritt_klaeren(vor,draussen,[n for n in figuren if n not in draussen] if i==0 else [])
        if x["nr"] in aussen.szenen(p):
            vor=[s for s in vor if not s.startswith("The very first frame already shows")]
            if i==0:
                if not wahl.get("framing") and not any("framing" in s or " shot" in s for s in vor):
                    vor.insert(0,"Wide framing with full bodies")
                erstes,mitfahrt=aussen.beginn(p,handlung.clipaktionen(p,nr),planer.namen(p))
                if mitfahrt:
                    vor=[mitfahrt if s=="The camera stays steady" else s for s in vor]
                if erstes:
                    vor.insert(0,erstes)
                vor.insert(0,aussen.satz(p))
        if i==0:
            vor=sitzt_schon(vor,[a.get("en") or "" for a in p.get("beats") or []])
        beschreibung = ". ".join(vor)+"."
        if schluss:
            beschreibung += " Final state: "+", ".join(schluss)+"."
        aus.append(dict(_ohne_schnitt=fest and i > 0, dialoge=[x["dialog"]] if x["dialog"] else [],danach=nach,stille_vor_rede=stille_vor_rede,
                        beschreibung=beschreibung))
    # Erst Sprechzeit sichern. Restzeit nach sichtbaren Handlungsphasen
    # verteilen. Bei knappen Clips die Dialogproportionen beibehalten.
    rede=sum(gewichte)
    frei=dauer-rede
    if frei<=0 or not sum(phasenliste):
        for i,shot in enumerate(aus):
            shot["start_sek"]=dauer*sum(gewichte[:i])/rede
    else:
        # Bis zu drei zusätzliche Frames als Ausklang. Auf 100 ms runden, sofern
        # das Zeitfenster die geschätzte Sprechdauer zulässt.
        spielraum=max(0,frei-min(dauer%1,3/24))
        sprechzeiten=gewichte
        if mindestzeit and sum(mindestzeit):
            # Die Rede bleibt geschützt, auch wenn die Bewegungen zu viel Zeit benötigen.
            faktor=min(1,spielraum/sum(mindestzeit))
            gewichte=[w+faktor*m for w,m in zip(gewichte,mindestzeit)]
            spielraum=max(0,spielraum-faktor*sum(mindestzeit))
        for i,shot in enumerate(aus):
            ziel=sum(gewichte[:i])+spielraum*sum(phasenliste[:i])/sum(phasenliste)
            unten=aus[i-1]["start_sek"]+sprechzeiten[i-1] if i else 0
            oben=dauer-sum(sprechzeiten[i:])
            shot["start_sek"]=min(oben,max(unten,round(ziel,1)))
    return aus
