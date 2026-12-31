"""Lokale Laufzeitprofile. Keine Eingabetexte, Dateinamen oder Medien speichern."""
import json
import math
import statistics
import threading
import time
import urllib.request
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import planer

_lock = threading.RLock()
_lokal = threading.local()
_aktiv = {}
_jobs = {}
_generation = 0

AUFGABEN = {
    "werkstatt/stimme", "werkstatt/neues_bild", "werkstatt/bild",
    "plan", "konzept_neu", "konzept_uebernehmen", "claude_antwort", "pruefen", "test_pruefen",
    "kulisse", "ki_regie", "steckbrief_aus_bild", "steckbrief_uebersetzen", "prompt_sprache", "prompt_fix",
    "briefing_vorschlag", "drehbuch_umschreiben", "song_analyse", "look", "duplizieren",
    "nachdreh/prompt", "nachdreh/pruefen", "nachdreh/reihe_pruefen",
}
HINTERGRUND = {"plan":"plan", "konzept_neu":"konzept", "konzept_uebernehmen":"prompts",
               "claude_antwort":"prompts", "pruefen":"pruefen", "test_pruefen":"test", "song_analyse":"analyse"}


def datei():
    return planer.STATS_DATEI.with_name("lernzeiten.json")


def laden():
    try:
        daten = json.loads(datei().read_text(encoding="utf-8"))
        if isinstance(daten, list):
            return [z for z in daten[-500:] if isinstance(z, dict) and isinstance(z.get("profil"), dict)
                    and isinstance(z.get("sek"), (int, float)) and 0 < z["sek"] < 864000]
    except (OSError, ValueError):
        pass
    return []


def statistik():
    with _lock:
        daten = laden()
    gruppen = {}
    for z in daten:
        key = json.dumps(z["profil"], sort_keys=True)
        gruppen.setdefault(key, []).append(z["sek"])
    return [dict(profil=json.loads(k), **schaetzen(v)) for k,v in reversed(list(gruppen.items()))]


def reset():
    global _generation
    with _lock:
        planer._json_speichern(datei(), [])
        datei().with_name(datei().name+".bak").unlink(missing_ok=True)
        _generation += 1
        _jobs.clear()
        for m in _aktiv.values():
            m["eta"] = {"n":0}


def schaetzen(werte):
    """Median und robuste Streuung. Keine frei erfundene Restzeit ohne Daten."""
    werte = sorted(werte[-30:])
    if not werte:
        return {"n":0}
    mitte = statistics.median(werte)
    if len(werte) >= 3:
        mad = statistics.median(abs(x-mitte) for x in werte)
        grenze = max(3.5*mad, mitte*0.55, 1)
        werte = [x for x in werte if abs(x-mitte) <= grenze]
    r = dict(n=len(werte), sek=round(statistics.median(werte), 2))
    if len(werte) >= 10:
        r.update(von=werte[len(werte)//10], bis=werte[-1-len(werte)//10])
    return r


def prognose(profil):
    with _lock:
        daten = laden()
    treffer = [z["sek"] for z in daten if z["profil"] == profil]
    if not treffer and profil.get("geraet") == "cold":
        # Beim Start ist noch offen, wie Ollama das Modell verteilt.
        kandidaten = [z for z in daten if z["profil"].get("start")=="cold"
                      and dict(z["profil"], geraet="cold")==profil]
        if kandidaten:
            geraet = kandidaten[-1]["profil"].get("geraet")
            treffer = [z["sek"] for z in kandidaten if z["profil"].get("geraet")==geraet]
    if treffer:
        return schaetzen(treffer)
    # Nur die Arbeitsmenge variieren. Hardware, Modell, Auflösung und Start bleiben gleich.
    kandidaten = []
    for z in daten:
        alt = z["profil"]
        if profil.get("geraet") == "cold" and alt.get("start") == "cold":
            alt = dict(alt, geraet="cold")
        faktor = vergleich(profil, alt)
        if faktor is not None:
            kandidaten.append((abs(math.log(faktor)), faktor*z["sek"]))
    if not kandidaten:
        return {"n":0}
    beste = min(d for d,_ in kandidaten)
    return dict(schaetzen([s for d,s in kandidaten if d <= beste+0.25]), grob=True)


def vergleich(neu, alt):
    video = neu.get("art")=="video"
    variabel = {"text","figuren","refs","szenen","clips","aenderungen","bilder","pixel"}
    if video:
        variabel = {"frames","dauer","clips","refs"}
    if any(neu.get(k)!=alt.get(k) for k in (neu.keys()|alt.keys())-variabel):
        return None
    def zahl(p,k):
        try:
            return max(0,float(p.get(k) or 0))
        except (ValueError,TypeError):
            return 0
    if video:
        if abs(zahl(neu,"refs")-zahl(alt,"refs"))>1:
            return None
        def laenge(p):
            return zahl(p,"frames") or zahl(p,"dauer")*24
        a,b = laenge(neu),laenge(alt)
        if not a or not b or not .65 <= a/b <= 1.55:
            return None
        return a/b
    if bool(neu.get("bilder")) != bool(alt.get("bilder")):
        return None
    if neu.get("bilder"):
        if not isinstance(alt.get("pixel"),list) or not isinstance(neu.get("pixel"),list):
            return None
        if sorted(set(map(str,neu["pixel"])))!=sorted(set(map(str,alt["pixel"]))):
            return None
        if not .5 <= zahl(neu,"bilder")/max(1,zahl(alt,"bilder")) <= 2:
            return None
    def aufwand(p):
        return 3+sum(zahl(p,k) for k in ("text","szenen","clips","aenderungen"))+3*zahl(p,"bilder")
    faktor=aufwand(neu)/aufwand(alt)
    if .4 <= faktor <= 2.5:
        return faktor


def merken(profil, sek, generation=None):
    if not profil or not 0.1 <= sek < 864000:
        return
    with _lock:
        if generation is not None and generation != _generation:
            return
        daten = laden()
        daten.append(dict(profil=profil, sek=round(sek, 2)))
        try:
            planer._json_speichern(datei(), daten[-500:], indent=1)
        except (OSError,ValueError,TypeError):
            pass  # Ein Schreibfehler darf nie einen Auftrag wiederholen.


@lru_cache(maxsize=1)
def rechner():
    import benchmark
    try:
        h = benchmark.hardware()
        return {k:h.get(k) for k in ("gpu","cpu","ram_gb","vram_gb")}
    except Exception:
        return {}


def basis(art):
    from zustand import CONFIG
    hw = rechner()
    return dict(art=art, gpu=hw.get("gpu") or "?", cpu=hw.get("cpu") or "?",
                ram=hw.get("ram_gb") or CONFIG.get("ram_gb"), vram=hw.get("vram_gb") or CONFIG.get("vram_gb"))


def geraet(modell):
    from zustand import CONFIG
    url = CONFIG.get("ollama_url","")
    try:
        if urlsplit(url).hostname not in ("localhost","127.0.0.1","::1"):
            return "?"
        with urllib.request.urlopen(url.rstrip("/")+"/api/ps",timeout=0.35) as r:
            modelle = json.load(r)["models"]
        for m in modelle:
            if (m.get("name") or m.get("model","")).removesuffix(":latest") == modell.removesuffix(":latest"):
                anteil = m["size_vram"]/m["size"]
                return "GPU" if anteil >= .98 else "CPU" if anteil <= .02 else "CPU+GPU"
        return "cold"
    except Exception:
        return "?"


def profil(art, d):
    from zustand import CONFIG, AKTUELL
    import drehbuch
    from werkstatt import bildgroesse
    p = basis(art)
    projekt = d if art in ("plan","ki_regie","briefing_vorschlag","drehbuch_umschreiben") else AKTUELL
    bilder = projekt.get("bilder") or []
    if art == "kulisse":
        p["aktion"] = d.get("aktion")
    vision = (art=="kulisse" and d.get("aktion")=="image") or art=="steckbrief_aus_bild" or (art=="ki_regie" and d.get("bildanalyse") and bilder)
    if vision:
        pfade = [d.get("bild")] if art=="kulisse" else [d.get("pfad")] if art=="steckbrief_aus_bild" else [b.get("pfad") for b in bilder]
        root = CONFIG.get("medien_ordner")
        groessen = []
        for pfad in pfade:
            if root and pfad and Path(pfad).resolve().is_relative_to(Path(root).resolve()):
                groesse = bildgroesse(Path(pfad))
                if groesse:
                    groessen.append("%dx%d"%groesse)
        p.update(bilder=len(pfade), pixel=sorted(groessen), bildmodell=CONFIG.get("ollama_bildmodell"))
    if not art.startswith("werkstatt/") and art not in ("kulisse","steckbrief_aus_bild","prompt_sprache","steckbrief_uebersetzen","prompt_fix"):
        p.update(figuren=sum(b.get("rolle")=="character" for b in bilder), refs=len(bilder),
                 szenen=len(drehbuch.zerlegen(projekt.get("szenen") or "",planer.namen(projekt))),
                 clips=len(projekt.get("fenster") or []))
    if art in ("plan","konzept_neu","konzept_uebernehmen","claude_antwort","test_pruefen","pruefen"):
        p.update(planer=projekt.get("planer") or "ollama", modus=projekt.get("art"), video=projekt.get("modell"),
                 aufloesung=d.get("aufloesung") or projekt.get("aufloesung"), dauer=projekt.get("dauer"))
    if art=="plan":
        p["konzept"] = CONFIG.get("konzept_pruefen",True)
    if art=="test_pruefen":
        p.update(kurz=bool(d.get("kurz")),refiner=bool(d.get("self_refiner")))
    if art=="pruefen":
        p["aenderungen"] = len(d.get("clips") or [])
    text = " ".join(str(d.get(k) or "") for k in ("text","prompt","szenen","liedtext","briefing","antworten"))
    if art in ("konzept_neu","konzept_uebernehmen","pruefen"):
        text += str(projekt.get("szenen") or "")+str(projekt.get("briefing") or "")
    p["text"] = math.ceil(len(text.strip())/500)
    modell = CONFIG.get("ollama_modell","")
    if art.startswith("werkstatt/"):
        p["text"]=math.ceil(len(d.get("beschreibung") or d.get("anweisung") or d.get("wunsch") or "")/100)
    if art=="steckbrief_aus_bild":
        p["text"]=math.ceil(len(d.get("beschreibung") or "")/500)
    if art=="song_analyse":
        p.update(modell=CONFIG.get("whisper_modell"),geraet=CONFIG.get("whisper_geraet"))
    else:
        status = geraet(p.get("bildmodell") or modell)
        p.update(modell=modell, geraet=status, start="cold" if status=="cold" else "?" if status=="?" else "warm")
    return p


def anfang(pfad, body, token):
    art = pfad.removeprefix("/api/")
    _lokal.lauf = None
    if art not in AUFGABEN or not isinstance(body,dict):
        return
    if body.get("ziel") in ("claude","chatgpt","gemini") and art!="claude_antwort":
        return
    try:
        p = profil(art,body)
        m = dict(profil=p, eta=prognose(p), token=token, start=time.monotonic(), generation=_generation)
        with _lock:
            _aktiv[id(m)] = m
        _lokal.lauf = m
    except Exception:
        pass  # Messung ist optional, auch bei ungültigen Eingaben.


def uebergeben(art):
    m = getattr(_lokal,"lauf",None)
    if m and HINTERGRUND.get(m["profil"]["art"])==art:
        _lokal.lauf = None
        return m


def stand(token):
    with _lock:
        for m in _aktiv.values():
            if (token and m["token"]==token) or (not token and m.get("hintergrund")):
                return dict(m["eta"], laufzeit=time.monotonic()-m["start"], bild=m.get("bild"))
    return {}


def bild(n, gesamt):
    m = getattr(_lokal,"lauf",None)
    if m:
        m["bild"]=[n,gesamt]


def modell_aktiv(name):
    m = getattr(_lokal,"lauf",None)
    if m and m["profil"].get("geraet") in ("cold","?") and name==(m["profil"].get("bildmodell") or m["profil"].get("modell")):
        status = geraet(name)
        if status not in ("cold","?"):
            m["profil"]["geraet"]=status
            m["eta"]=prognose(m["profil"])


def fortsetzen(m):
    _lokal.lauf = m
    if m:
        m["hintergrund"]=True


def ende(ok):
    m = getattr(_lokal,"lauf",None)
    _lokal.lauf = None
    if not m:
        return
    with _lock:
        _aktiv.pop(id(m),None)
    if ok:
        merken(m["profil"],time.monotonic()-m["start"],m["generation"])


def video(p):
    cfg = p.get("einstellungen") or {}
    frames = p.get("frames") or sum(int(f.get("native_duration_frames") or f.get("duration_frames") or 0)
                                    for f in p.get("fenster") or [])
    return dict(basis("video"),modell=cfg.get("model_type") or p.get("modell"),
                aufloesung=cfg.get("resolution") or p.get("aufloesung"), frames=frames,
                dauer=None if frames else p.get("dauer"), refs=len(p.get("bilder") or []),
                refiner=bool(p.get("self_refiner")),clips=len(p.get("fenster") or []) or 1)


def projektzeit(projekt):
    # Keine Rechnerdaten in Projektkopien übernehmen.
    p = video(projekt)
    cfg = {r[0]:r[1] for r in projekt.get("tabelle") or [] if isinstance(r,(list,tuple)) and len(r)==2 and isinstance(r[0],str)}
    p["modell"] = cfg.get("model_type") or p["modell"]
    p["aufloesung"] = cfg.get("resolution") or p["aufloesung"]
    return p


def bildprofil(workflow,kontext,vorbereitet,body):
    cfg = dict(planer.einstellungen_tabelle(vorbereitet))
    return dict(basis(workflow),modell=cfg.get("model_type") or kontext.get("model_type"),
                aufloesung=cfg.get("resolution") or body.get("resolution") or (kontext.get("params") or {}).get("resolution"),
                refs=len(body.get("references") or []))


def start_job(job, p):
    if job and p:
        with _lock:
            if len(_jobs)>=32:
                _jobs.pop(next(iter(_jobs)))
            _jobs[str(job)] = (p,time.monotonic(),_generation)


def job(job, erfolg=None, dauer=None):
    with _lock:
        eintrag = _jobs.get(str(job)) if erfolg is None else _jobs.pop(str(job),None)
    if not eintrag:
        return {}
    p,start,generation = eintrag
    sek = min(time.monotonic()-start, dauer or float("inf"))
    if erfolg is True:
        merken(p,sek,generation)
    return dict(prognose(p),laufzeit=sek) if erfolg is None else {}
