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


def lesen(p):
    antwort=claude_bruecke.json_lesen(p["antwort"])
    rows=antwort.get("beats")
    if not isinstance(rows,list) or not rows:
        raise ValueError(handlung.msg("Handlungsliste fehlt.","Missing action list."))
    aus=[]
    for i,r in enumerate(rows,1):
        if not isinstance(r,dict):
            raise ValueError(f"B{i} · JSON")
        for k in ("id","text","typ","en","szene","nach","pflicht","zeit","voraus"):
            if k not in r:
                raise ValueError(f"B{i} · {k}")
        for k,v in r.items():
            if k not in FELDER or (k!="sekunden" and type(v)!=type(FELDER[k])):
                raise ValueError(f"B{i} · {k}")
        if r["voraus"] and not all(isinstance(x,str) for x in r["voraus"]):
            raise ValueError(f"B{i} · voraus")
        if r.get("vorgang") not in (None,"","lift","hold","pass","drop","place"):
            raise ValueError(f"B{i} · vorgang")
        if not re.fullmatch(r"B[1-9][0-9]{0,5}",r["id"]):
            raise ValueError(f"B{i} · id")
        aus.append(dict(FELDER,**r))
    handlung.pruefen(dict(p,beats=aus),entwurf=True)
    return aus
