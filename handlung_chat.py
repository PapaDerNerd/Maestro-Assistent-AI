"""Kopierauftrag für den Listenvorschlag. Keine Dateien oder Zugangsdaten übertragen."""
import json
import re

import claude_bruecke
import handlung
import requisiten

FELDER=dict(id="B1",text="",typ="",en="",ziel="",blick="",ende="",szene=1,nach=0,
            voraus=[],pflicht=True,zeit="solo",sekunden=None,gast=False,ortwechsel=False,
            vorgang="",objekt="",von="",zu="",figur="",merkmal="",zustand="",abwesend=False)

def auftrag(p):
    script=p["szenen"]
    props=dict.fromkeys([o.de for o in requisiten.inventar(p).values()],"")
    props.update(p.get("requisit_namen") or {})
    daten=dict(original=p.get("idee_original") or script,script=script,cast=p.get("namen",[]),
               props=props,language=handlung.msg("Deutsch","English"),duration=p.get("dauer"))
    return claude_bruecke.HANDLUNG_REGEL+json.dumps({"beats":[FELDER]})+"\nProject data\n"+json.dumps(daten,ensure_ascii=False)


def _angleichen(r,i):
    """Harmlose Abweichungen fremder Chats annehmen: null, Zahlen als Text, fehlende Kür, unbekannte Felder."""
    aus={}
    for k,standard in FELDER.items():
        v=r.get(k)
        if v is None:
            if k in ("text","en","szene"):
                raise ValueError(f"B{i} · {k}")
            v=f"B{i}" if k=="id" else [] if k=="voraus" else standard
        elif type(standard)==int or k=="sekunden":
            if isinstance(v,str):
                v=v.strip().replace(",",".")
                v=float(v) if re.fullmatch(r"\d+(?:\.\d+)?",v) else None if k=="sekunden" and not v else v
            if isinstance(v,float) and v==int(v):
                v=int(v)
        elif type(standard)==bool and isinstance(v,str) and v.strip().lower() in ("true","false"):
            v=v.strip().lower()=="true"
        elif k=="voraus" and isinstance(v,str):
            v=[x for x in re.split(r"[,\s]+",v) if x]
        if k=="sekunden":
            if v is not None and type(v) not in (int,float):
                raise ValueError(f"B{i} · {k}")
        elif type(v)!=type(standard):
            raise ValueError(f"B{i} · {k}")
        aus[k]=v
    return aus


def lesen(p):
    antwort=claude_bruecke.json_lesen(p["antwort"])
    rows=antwort.get("beats")
    if not isinstance(rows,list) or not rows:
        raise ValueError(handlung.msg("Handlungsliste fehlt.","Missing action list."))
    aus=[]
    for i,r in enumerate(rows,1):
        if not isinstance(r,dict):
            raise ValueError(f"B{i} · JSON")
        r=_angleichen(r,i)
        if r["voraus"] and not all(isinstance(x,str) for x in r["voraus"]):
            raise ValueError(f"B{i} · voraus")
        if r.get("vorgang") not in (None,"","lift","hold","pass","drop","place"):
            raise ValueError(f"B{i} · vorgang")
        if not re.fullmatch(r"B[1-9][0-9]{0,5}",r["id"]):
            raise ValueError(f"B{i} · id")
        aus.append(dict(FELDER,**r))
    # Szene 0 heißt: Handlung fehlt im Drehbuch. Sie bleibt als offene Zeile sichtbar.
    offen=[a for a in aus if a["szene"]==0]
    ids={a["id"] for a in offen}
    zugeordnet=[dict(a,voraus=[v for v in a["voraus"] if v not in ids]) for a in aus if a["szene"]!=0]
    if zugeordnet:
        handlung.pruefen(dict(p,beats=zugeordnet),entwurf=True)
    return aus if offen else zugeordnet
