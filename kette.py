"""Kurzfilm von Anfang an nahtlos rendern: Clip 1 mit Referenzbildern, jeder weitere ab dem letzten Bild des vorigen.

Maestros Director rendert alle Clips in einem Auftrag. Deshalb ist hier jeder Clip ein eigener Auftrag, und der Assistent
schneidet am Ende selbst. Kommt eine Figur neu dazu oder wechselt der Ort, beginnt der Clip neu mit Referenzbildern.
Eine Freigabe am Anfang gilt für alle Clips. Im Modus „pause“ wartet der Assistent nach jedem Clip auf den Nutzer.
Jeder Clip steht im Nachdreh-Verlauf. „uebernommen“ heißt: Er ist Teil des Films."""
from __future__ import annotations

import copy
import re
import time

import aussen
import einblendung
import galerie
import handlung
import kontinuitaet
import nachbearbeitung
import nachdreh
import nahtlos
import planer
import protokoll
import render
import schutz
import steckbrief
import zeiten
from mcp_client import MaestroFehler
from ollama_client import OllamaFehler
from zustand import AKTUELL, AUFGABE, CONFIG, mcp, melden, ollama

MODI = ("pause", "durch")
TAKT = 10.0          # Sekunden zwischen zwei Abfragen
WARTEN_FREI = 180    # so lange darf Maestro nach einem Clip noch aufräumen
AUSFAELLE = 30       # so viele Abfragen hintereinander dürfen scheitern (rund 5 Minuten)
LIVE: dict = {}      # Fortschritt des laufenden Clips, nicht gespeichert


class Gestoppt(Exception):
    pass


def _msg(de: str, en: str) -> str:
    return handlung.msg(de, en)


def moeglich(projekt: dict) -> str:
    """Leerer Text, wenn der Film nahtlos gerendert werden kann, sonst der Grund."""
    if projekt.get("art") != "kurzfilm":
        return _msg("Nahtlos rendern geht nur bei Kurzfilmen.", "Seamless rendering works for short films only.")
    if len(projekt.get("prompts") or []) < 2 or len(projekt["prompts"]) != len(projekt.get("fenster") or []):
        return _msg("Nahtlos rendern braucht mindestens zwei Clips.", "Seamless rendering needs at least two clips.")
    return ""


def neustarts(projekt: dict) -> dict[int, str]:
    """{Clip-Index: Grund} für Clips, die mit Referenzbildern neu beginnen sollten."""
    texte = [p.get("video_prompt", "") for p in projekt.get("prompts") or []]
    orte = steckbrief.orte(projekt)
    mit_bild = [b["label"] for b in projekt.get("bilder") or [] if b.get("rolle", "character") == "character" and b.get("label")]

    def zu_sehen(text):
        rest = steckbrief._alten_satz_weg(steckbrief._start_weg(text))
        return {n for n in mit_bild if steckbrief._kommt_vor(n, rest)}
    aus = {}
    for i in range(1, len(texte)):
        a, b = (steckbrief.orte_im_clip(t, orte) if orte else set() for t in (texte[i - 1], texte[i]))
        neu = sorted(zu_sehen(texte[i]) - zu_sehen(texte[i - 1]))
        if a and b and a != b or aussen.im_prompt(texte[i]) != aussen.im_prompt(texte[i - 1]):
            aus[i] = _msg("Der Ort wechselt.", "The location changes.")
        elif neu:
            aus[i] = _msg("Neu im Bild: ", "New in the picture: ") + ", ".join(neu)
        elif nahtlos.bilder(nachbearbeitung.clip_dauer(projekt, i)) > nahtlos.MAX_BILDER:
            aus[i] = _msg("Der Clip ist länger als 14 Sekunden.", "The clip is longer than 14 seconds.")
    return aus


def vorschlag(projekt: dict) -> dict:
    if grund := moeglich(projekt):
        return {"moeglich": False, "grund": grund}
    neu = neustarts(projekt)
    return {"moeglich": True, "clips": [{"nr": i + 1, "neu": i in neu, "grund": neu.get(i, "")} for i in range(1, len(projekt["prompts"]))],
            "stimmproben": [b["label"] for b in projekt.get("bilder") or [] if b.get("stimme") and b.get("label")]}


def fertige(projekt: dict) -> int:
    """Wie viele Clips ab dem ersten lückenlos stehen."""
    da = {int(v.get("clip_index", -1)) for v in projekt.get("nachdreh_verlauf") or [] if v.get("status") == "uebernommen" and v.get("dateien")}
    n = 0
    while n in da:
        n += 1
    return n


def wurzel(v: dict) -> str:
    """Datei, deren letztes Bild diese Fassung zeigt. Eine einzeln erneuerte Fassung endet auf dem Bild ihrer Vorgängerin."""
    return v.get("endet_wie") or v["dateien"][-1]


def einzeln_moeglich(projekt: dict, ci: int) -> bool:
    """True, wenn der folgende Clip am letzten Bild hängt. Dann braucht eine neue Fassung dasselbe Ende."""
    dauer = nachbearbeitung.clip_dauer(projekt, ci)
    # H3 kennt nur feste Längen. Wird der Clip beim Schneiden gekürzt, läge das Endbild hinter dem Schnitt.
    return bool(_gewaehlt(projekt, ci) and _haengt(projekt, ci + 1) and abs(nahtlos.bilder(dauer) - dauer * nahtlos.FPS) < 1.5
                and nahtlos.bilder(dauer) <= nahtlos.MAX_BILDER)


def _haengt(projekt: dict, ci: int) -> bool:
    v = _gewaehlt(projekt, ci)
    return bool(v and v.get("quelle") != "referenz" and not v.get("einstieg"))


def _gewaehlt(projekt: dict, ci: int) -> dict | None:
    return next((v for v in reversed(projekt.get("nachdreh_verlauf") or [])
                 if v.get("clip_index") == ci and v.get("status") == "uebernommen" and v.get("dateien")), None)


def anschluss(projekt: dict) -> None:
    """Folgeclips müssen am letzten Bild der gewählten Fassung hängen. Passt eine ältere Fassung, wird sie genommen,
    sonst fällt der Clip aus dem Film und wird neu gerendert."""
    verlauf, k = projekt.get("nachdreh_verlauf") or [], projekt["kette"]
    vor = ""
    for ci in range(len(projekt["prompts"])):
        da = [v for v in verlauf if v.get("clip_index") == ci and v.get("status") in ("fertig", "uebernommen") and v.get("dateien")]
        passt = [v for v in da if v.get("quelle") == "referenz" or v.get("einstieg") or vor and v.get("anschluss_an") == vor]
        wahl = next((v for v in passt if v["status"] == "uebernommen"), None) or (passt[-1] if passt and ci else None)
        for v in da:
            v["status"] = "uebernommen" if v is wahl else "fertig"
        vor = wurzel(wahl) if wahl else ""
    if k["status"] != "laeuft":
        n = fertige(projekt)
        k.update(status="fertig" if n == len(projekt["prompts"]) else "wartet", clip=min(n + 1, len(projekt["prompts"])))


def laeuft(projekt: dict) -> bool:
    return (projekt.get("kette") or {}).get("status") == "laeuft"


def _hoechstens_ein_auftrag() -> None:
    if AUFGABE.get("laeuft"):
        raise MaestroFehler("Es laeuft schon eine Aufgabe.")
    if AKTUELL.get("status") == "rendert" or (AKTUELL.get("nachdreh") or {}).get("status") == "rendert" and not AKTUELL.get("kette"):
        raise MaestroFehler("Es laeuft schon ein Rendern.")
    if render.TEST.get("status") == "rendert":
        raise MaestroFehler("Es laeuft schon ein Rendern.")


def sprache_vorab(p: dict, haengend: list[int]) -> dict:
    """Prompts der Clips mit Startbild schon vor Clip 1 prüfen und deutsche Reste übersetzen.
    Test 2.4.1-A brach erst bei Clip 2 mit „Englische Fassung fehlt“ ab, da war Clip 1 schon gerendert."""
    import prompt_sprache
    aus = {}
    for ci in haengend:
        text = nahtlos.startbild_prompt(p, ci)
        namen = nahtlos.alle_namen(p, text)
        try:
            nahtlos.pruefe_prompt(p, ci, text)
            continue
        except ValueError as e:
            grund = str(e)
        neu = None
        for einzeln in (False, True):
            try:
                neu = prompt_sprache.uebersetzen(ollama(), text, "English", namen, einzeln)
                aus[str(ci)] = nahtlos.pruefe_prompt(p, ci, neu or "")
                break
            except (ValueError, OSError, OllamaFehler):
                neu = None
        if not neu:
            raise MaestroFehler(grund)
        melden(_msg(f"Clip {ci + 1}: deutsche Reste im Prompt übersetzt.", f"Clip {ci + 1}: translated leftover German in the prompt."))
    return aus


def anlegen(prepared_id: str, modus: str, neu: list, zeit_ok: str = "") -> dict:
    """Freigabe prüfen und die Kette anlegen. Startet noch keinen Auftrag. Rückgabe: Stand vorher, falls der Start scheitert."""
    p = AKTUELL
    _hoechstens_ein_auftrag()
    if grund := moeglich(p):
        raise MaestroFehler(grund)
    if not p.get("prepared_id") or p.get("status") != "wartet_auf_ok":
        raise MaestroFehler("Kein freigegebener, gepruefter Plan vorhanden.")
    if prepared_id != p["prepared_id"]:
        raise MaestroFehler("Die Einstellungen haben sich geändert, seit du sie bestätigt hast (anderer Stand als in der "
                            "Tabelle). Bitte Seite „Prüfen & Freigeben“ neu laden, Tabelle ansehen und erneut bestätigen.")
    if modus not in MODI:
        raise MaestroFehler("Unbekannter Modus.")
    kontinuitaet.pruefe_freigabe(p, zeit_ok=zeit_ok)
    frisch = sorted({int(n) - 1 for n in neu or [] if 1 < int(n) <= len(p["prompts"])})
    zu_lang = [str(i + 1) for i in range(1, len(p["prompts"])) if i not in frisch
               and nahtlos.bilder(nachbearbeitung.clip_dauer(p, i)) > nahtlos.MAX_BILDER]
    if zu_lang:
        raise MaestroFehler(_msg("Zu lang für ein Startbild (höchstens 14 Sekunden): Clip ", "Too long for a start image (14 seconds at most): clip ")
                            + ", ".join(zu_lang))
    if not einblendung.ffmpeg_finden(CONFIG):
        raise MaestroFehler("ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad).")
    # Lieber jetzt stoppen als nach dem ersten Clip
    if len(frisch) < len(p["prompts"]) - 1 and not nahtlos.modell_fuer(mcp(), p):
        raise MaestroFehler(_msg("Maestro hat zu deinem Modell kein installiertes Modell für Startbilder. Bitte in Maestro „H3 Fused 4-Step“ laden.",
                                 "Maestro has no installed start image model matching yours. Please download “H3 Fused 4-Step” in Maestro."))
    if haengend := [i for i in range(1, len(p["prompts"])) if i not in frisch]:
        laengster = max(nahtlos.bilder(nachbearbeitung.clip_dauer(p, i)) for i in haengend)
        if laengster > 243 and (grund := nahtlos.laenge_pruefen(mcp(), p, laengster)):   # bis 10,1 s teilt Maestro nicht
            raise MaestroFehler(grund)
    fertige_prompts = sprache_vorab(p, haengend)
    vorher = {k: copy.deepcopy(p.get(k)) for k in ("kette", "job_id", "status", "nachdreh", "nachdreh_verlauf", "einschuebe")}
    for k in ("verwaist", "abgebrochen", "job_ende", "job_id", "job_antwort", "nachdreh", "_nahtlos", "einschuebe"):
        p.pop(k, None)
    p["nachdreh_verlauf"] = []   # Fassungen eines früheren Renders gehören nicht in diesen Film
    p["kette"] = dict(modus=modus, neu=frisch, prompts=fertige_prompts, status="laeuft", clip=1, zeit_ok=zeit_ok)
    p.update(status="rendert", job_start=time.time())
    LIVE.clear()
    return vorher


def weiter(ab: int | None = None, prompt: str = "", modus: str = "", nur: bool = False) -> int:
    """Nächsten Clip vormerken, oder ab Clip „ab“ (1-basiert) neu. Rückgabe: Clip-Index."""
    p, k = AKTUELL, AKTUELL.get("kette")
    if not k:
        raise MaestroFehler(_msg("Dieser Film wird nicht nahtlos gerendert.", "This film is not rendered seamlessly."))
    _hoechstens_ein_auftrag()
    n, gesamt = fertige(p), len(p["prompts"])
    ci = n if ab is None else int(ab) - 1
    if not 0 <= ci <= n or ci >= gesamt:
        raise MaestroFehler(_msg("Dieser Clip kann noch nicht gerendert werden.", "This clip cannot be rendered yet."))
    if (ci == 0 or ci in k["neu"]) and not (nur and einzeln_moeglich(p, ci)):
        _referenz_prompt(ci, prompt if prompt.strip() else _auffrischen(ci), k.get("zeit_ok") or "")
        prompt = ""
    kontinuitaet.pruefe_freigabe(p, nur=ci + 1, zeit_ok=k.get("zeit_ok") or "")   # Prompts können sich seit dem Start geändert haben
    if nur and _haengt(p, ci + 1) and not einzeln_moeglich(p, ci):
        raise MaestroFehler(_msg("Dieser Clip lässt sich wegen seiner Länge nicht einzeln erneuern. Nutze „Ab hier neu“.",
                                 "This clip cannot be redone on its own because of its length. Use “Redo from here”."))
    nur = nur and einzeln_moeglich(p, ci)
    k.pop("einzeln", None)
    if nur:
        k["einzeln"] = {"clip": ci, "prompt": nahtlos.pruefe_prompt(p, ci, prompt) if prompt.strip() else ""}
    elif prompt.strip():
        k["prompts"][str(ci)] = nahtlos.pruefe_prompt(p, ci, prompt)
    if modus in MODI:
        k["modus"] = modus
    for x in ("stopp", "fehler"):
        k.pop(x, None)
    k.update(status="laeuft", clip=ci + 1, einer=ab is not None and (nur or k["modus"] == "pause" or ci == gesamt - 1))
    p.update(status="rendert", job_start=time.time())
    LIVE.clear()
    return ci


def _referenz_prompt(ci: int, prompt: str, zeit_ok: str = "") -> None:
    """Geänderten Prompt eines Clips mit Referenzbildern übernehmen. Besteht er die Prüfung nicht, bleibt der alte."""
    import prompt_sprache
    p, neu = AKTUELL, " ".join(prompt.split())
    alt = p["prompts"][ci]
    if neu == alt.get("video_prompt"):
        return
    rede = lambda t: re.findall(r"<d>.*?</d>", t)
    if rede(neu) != rede(alt["video_prompt"]):
        raise MaestroFehler(_msg("Der gesprochene Text muss unverändert bleiben.", "Keep the spoken lines unchanged."))
    if prompt_sprache.deutsch(re.sub(r"<d>.*?</d>", " ", neu), planer.namen(p)):
        raise MaestroFehler(prompt_sprache.fehler_text(neu, planer.namen(p), ci + 1))
    p["prompts"][ci] = {**alt, "video_prompt": neu, "prompt_de": ""}
    try:
        kontinuitaet.pruefe_freigabe(p, nur=ci + 1, zeit_ok=zeit_ok)
    except MaestroFehler:
        p["prompts"][ci] = alt
        raise


def _auffrischen(ci: int) -> str:
    """Prompt eines Referenzclips. Ein Clip draußen aus einer älteren Testversion wird mit den heutigen Regeln neu gebaut."""
    p = AKTUELL
    text = p["prompts"][ci].get("video_prompt", "")
    if aussen.ALT in text and p.get("beats"):
        text = steckbrief.alles_einfuegen(planer.kurzfilm_nachbearbeiten({}, p, p["fenster"][ci])["video_prompt"], p)
    return text


def prompt_fuer(ci: int, nur: bool = False) -> str:
    """Prompt zum Ansehen und Ändern."""
    p, k = AKTUELL, AKTUELL.get("kette") or {}
    if nur and 0 <= ci and einzeln_moeglich(p, ci):
        return nahtlos.endbild_prompt(p, ci, nahtlos.bilder(nachbearbeitung.clip_dauer(p, ci)))
    if not 0 <= ci < len(p.get("prompts") or []):
        return ""
    if ci == 0 or ci in k.get("neu", []):
        return _auffrischen(ci)
    return (k.get("prompts") or {}).get(str(ci)) or nahtlos.startbild_prompt(p, ci)


def _stopp_pruefen() -> None:
    if (AKTUELL.get("kette") or {}).get("stopp"):
        raise Gestoppt()


def _schlafen(sek: float) -> None:
    ende = time.time() + sek
    while time.time() < ende:
        _stopp_pruefen()
        time.sleep(min(1.0, max(0.01, ende - time.time())))


def _maestro_frei() -> None:
    ende = time.time() + WARTEN_FREI
    while True:
        _stopp_pruefen()
        lage = schutz.maestro_lage(mcp())
        if not lage["auftraege"] and not lage["belegt"]:
            return
        if time.time() > ende:
            raise MaestroFehler("Maestro arbeitet gerade. Bitte warten, bis der laufende Auftrag fertig ist.")
        _schlafen(TAKT)


def _wie_freigegeben(vorbereitet) -> None:
    """Auflösung wie in der bestätigten Tabelle, sonst wird nicht gerendert."""
    soll = str((AKTUELL.get("einstellungen") or {}).get("resolution") or "")
    ist = str(dict(planer.einstellungen_tabelle(vorbereitet) if isinstance(vorbereitet, dict) else vorbereitet).get("resolution") or "")
    if soll and ist and soll != ist:
        raise MaestroFehler(_msg(f"Maestro würde diesen Clip in {ist} statt {soll} rendern. Es wurde nichts gestartet.",
                                 f"Maestro would render this clip at {ist} instead of {soll}. Nothing was started."))


def _mit_referenzen(ci: int) -> dict:
    p = AKTUELL
    e = render.einzelclip(p, ci, nachbearbeitung.clip_dauer(p, ci), p.get("aufloesung") or "", bool(p.get("self_refiner")),
                          ohne_proben=True)   # die Stimmen setzt am Ende stimmen.py
    fertig = e["vorbereitet"]
    if not (fertig or {}).get("prepared_id"):
        raise MaestroFehler("Maestro hat keine prepared_id geliefert.")
    _wie_freigegeben(fertig)
    try:
        ollama().entladen()
    except Exception:
        pass
    _stopp_pruefen()
    job = render._job_id(render._einreichen(fertig["prepared_id"]))
    if not job:
        raise MaestroFehler("Maestro hat keine Job-ID geliefert.")
    p["nachdreh"] = dict(job_id=job, clip_index=ci, art="startbild", quelle="referenz", status="rendert", start=time.time(),
                         problem="", prompt=e["prompt"]["video_prompt"])
    p.setdefault("nachdreh_verlauf", []).append(dict(p["nachdreh"]))
    return p["nachdreh"]


def _mit_startbild(ci: int) -> dict:
    p, k = AKTUELL, AKTUELL["kette"]
    vor = schnittclip(ci - 1)
    n = nahtlos.vorschlag(p, ci, [vor], einblendung.ffmpeg_finden(CONFIG), nachbearbeitung.clip_dauer(p, ci))
    v = nahtlos.vorbereiten(mcp(), p, k["prompts"].get(str(ci)) or n["prompt"], melden)
    _wie_freigegeben(v["tabelle"])
    _stopp_pruefen()
    nd = nahtlos.starten(mcp(), p, v["prepared_id"], ollama().entladen)
    nd["anschluss_an"] = p["nachdreh_verlauf"][-1]["anschluss_an"] = wurzel(_gewaehlt(p, ci - 1))
    return nd


def _einzeln(ci: int) -> dict:
    """Nur diesen Clip neu: gleiches erstes und gleiches letztes Bild, die anderen Clips bleiben."""
    p, alt = AKTUELL, _gewaehlt(AKTUELL, ci)
    ffmpeg, dauer = einblendung.ffmpeg_finden(CONFIG), nachbearbeitung.clip_dauer(p, ci)
    ordner, clip = planer.PROJEKTE / planer.sicherer_name(p["name"]), schnittclip(ci)
    start = ordner / f"startbild_clip{ci + 1}.png"
    if ci and alt.get("quelle") != "referenz" and not alt.get("einstieg"):
        nahtlos.letztes_bild(ffmpeg, schnittclip(ci - 1), start)
    else:
        nahtlos.erstes_bild(ffmpeg, clip, start)
    ende = nahtlos.letztes_bild(ffmpeg, clip, ordner / f"endbild_clip{ci + 1}.png")
    n = nahtlos.bilder(dauer)
    p["_nahtlos"] = dict(clip_index=ci, bild=str(start), ende=str(ende), bilder=n, vor=alt.get("anschluss_an") or "", alt=clip["datei"].name)
    v = nahtlos.vorbereiten(mcp(), p, AKTUELL["kette"]["einzeln"]["prompt"] or nahtlos.endbild_prompt(p, ci, n), melden)
    _wie_freigegeben(v["tabelle"])
    _stopp_pruefen()
    nd = nahtlos.starten(mcp(), p, v["prepared_id"], ollama().entladen)
    for x in (nd, p["nachdreh_verlauf"][-1]):
        x["endet_wie"] = wurzel(alt)
        if alt.get("quelle") or alt.get("einstieg"):   # beginnt mit eigenem Bild, hängt also nicht am vorigen Clip
            x["einstieg"] = True
    return nd


def schnittclip(ci: int) -> dict:
    """Die gewählte Datei eines fertigen Clips."""
    v = next((v for v in reversed(AKTUELL.get("nachdreh_verlauf") or [])
              if v.get("clip_index") == ci and v.get("status") == "uebernommen" and v.get("dateien")), None)
    datei = galerie.ordner(CONFIG) / v["dateien"][-1] if v else None
    if not datei or not datei.is_file():
        raise MaestroFehler(f"Für Clip {ci + 1} gibt es noch kein fertiges Video.")
    return {"nr": ci + 1, "datei": datei, "dauer": nachbearbeitung.clip_dauer(AKTUELL, ci)}


def _abfragen(nd: dict) -> dict:
    """{status, datei, fehler, schritt, schritte, rest} des laufenden Clips."""
    if nd.get("quelle") == "referenz":
        d = render._pipeline_status(nd["job_id"])
        if d is None:
            raise MaestroFehler("Maestro hat den Projektstand nicht geliefert.")
        z = str(d.get("status") or "").lower()
        datei = ""
        if z in render.FERTIG_WOERTER:
            datei = nachdreh.clip_info(nachdreh.pipeline_zustand(mcp(), nd["job_id"]), 0)["datei"]
        return dict(status=z, datei=datei, fehler=d.get("fehler"), schritt=d.get("schritt"), schritte=d.get("schritte_gesamt"),
                    rest=d.get("rest_gesamt_sek"))
    d = nachdreh.status(mcp(), nd["job_id"])
    f = d.get("fortschritt")
    f = f if isinstance(f, dict) else {}
    return dict(status=d["status"], datei=(d["dateien"] or [""])[-1], fehler=d.get("fehler") or None,
                schritt=f.get("step", f.get("current_step")), schritte=f.get("total_steps", f.get("total")), rest=f.get("eta_seconds"))


def _abwarten(nd: dict) -> str:
    """Bis zum Ende dieses Auftrags warten. Rückgabe: Dateiname."""
    ausfall = 0
    while True:
        _stopp_pruefen()
        try:
            st = _abfragen(nd)
            ausfall = 0
        except MaestroFehler as e:
            ausfall += 1
            if ausfall > AUSFAELLE or render.ist_verwaist(e):
                raise
            _schlafen(TAKT)
            continue
        LIVE.update(st)
        if st["status"] in render.FERTIG_WOERTER:
            if not st["datei"]:
                raise MaestroFehler(_msg("Maestro meldet den Clip als fertig, nennt aber keine Datei.",
                                         "Maestro reports the clip as finished but names no file."))
            return st["datei"]
        if st["status"] in ("cancelled", "canceled"):
            raise Gestoppt()
        if st["status"] in render.FEHLER_WOERTER:
            raise MaestroFehler(str(st["fehler"] or _msg("Maestro hat den Clip nicht fertig gerendert.", "Maestro did not finish the clip.")))
        _schlafen(TAKT)


def _clip(ci: int) -> None:
    p, k = AKTUELL, AKTUELL["kette"]
    nd = p.get("nachdreh") or {}
    if nd.get("status") == "rendert" and nd.get("clip_index") == ci:
        melden(_msg(f"Clip {ci + 1} läuft noch in Maestro, ich warte weiter …", f"Clip {ci + 1} is still running in Maestro, waiting …"))
    else:
        if nd.get("status") == "rendert":
            p.pop("nachdreh", None)
        _maestro_frei()
        einzeln = (k.get("einzeln") or {}).get("clip") == ci
        referenz = not einzeln and (ci == 0 or ci in k["neu"])
        melden(_msg(f"Clip {ci + 1} von {len(p['prompts'])}: ", f"Clip {ci + 1} of {len(p['prompts'])}: ")
               + (_msg("nur dieser Clip, Anfang und Ende bleiben gleich …", "only this clip, keeping its first and last frame …") if einzeln
                  else _msg("Start mit Referenzbildern …", "starting with reference images …") if referenz
                  else _msg("Start mit dem letzten Bild des vorigen Clips …", "starting with the last frame of the previous clip …")))
        nd = _einzeln(ci) if einzeln else _mit_referenzen(ci) if referenz else _mit_startbild(ci)
        if ci == 0:
            p["job_id"] = nd["job_id"]   # daran hängt die Galerie
        protokoll.eintragen(p, "render", f"Clip {ci + 1} gestartet", job_id=nd["job_id"], prompt=nd["prompt"])
        planer.projekt_speichern(p)
    datei = _abwarten(nd)
    ende = time.time()
    nd.update(status="fertig", dateien=[datei], ende=ende)
    eintrag = next(v for v in reversed(p["nachdreh_verlauf"]) if v.get("job_id") == nd["job_id"])
    eintrag.update(status="fertig", dateien=[datei], ende=ende)
    nachbearbeitung.fassung_waehlen(nd["job_id"])
    nd["status"] = "uebernommen"
    anschluss(p)
    if ende - nd["start"] > 60:
        zeiten.merken("startbild" if nd.get("quelle") != "referenz" else "referenzclip", nachbearbeitung.clip_dauer(p, ci), ende - nd["start"])
    planer.projekt_speichern(p)
    melden(_msg(f"Clip {ci + 1} ist fertig.", f"Clip {ci + 1} is finished."))


def laufen(ci: int) -> None:
    """Hintergrundaufgabe: Clips nacheinander rendern, bis zur Pause oder bis zum fertigen Film."""
    p, k = AKTUELL, AKTUELL["kette"]
    gesamt = len(p["prompts"])
    try:
        planer.projekt_speichern(p)
        while ci < gesamt:
            k["clip"] = ci + 1
            LIVE.clear()
            LIVE["start"] = time.time()
            _stopp_pruefen()
            _clip(ci)
            ci = fertige(p)   # spätere Clips können noch passen
            if ci < gesamt and (k["modus"] == "pause" or k.get("stopp")):
                k.update(status="wartet", clip=ci + 1)
                p.update(status="fertig", job_ende=time.time())
                return
        k.update(status="fertig", clip=gesamt)
        p.update(status="fertig", job_ende=time.time())
        melden(_msg("Alle Clips sind fertig. Ich schneide den Film zusammen …", "All clips are finished. Joining the film …"))
        planer.projekt_speichern(p)
        try:
            nachbearbeitung.video_neu_schneiden("hart", 0.3)
        except Exception as e:
            k["fehler"] = str(e)
            raise
    except Gestoppt:
        _nicht_fertig("fehler")
        k.update(status="fertig" if fertige(p) == gesamt else "gestoppt")   # abgebrochen wurde nur eine neue Fassung
        p.update(status="fertig" if fertige(p) else "fehler", job_ende=time.time())
        melden(_msg("Rendern abgebrochen. Fertige Clips bleiben erhalten.", "Rendering cancelled. Finished clips are kept."))
    except Exception as e:
        if k["status"] == "laeuft":
            _nicht_fertig("fehler")
            k.update(status="fertig" if fertige(p) == gesamt else "fehler", fehler=str(e))
            p.update(status="fertig" if fertige(p) else "fehler", job_ende=time.time())
        raise
    finally:
        k.pop("stopp", None)
        k.pop("einzeln", None)
        k.pop("einer", None)
        planer.projekt_speichern(p)


def _nicht_fertig(status: str) -> None:
    nd = AKTUELL.get("nachdreh") or {}
    if nd.get("status") == "rendert":
        nd["status"] = status
        nachbearbeitung._verlauf_setzen(nd, status)


def abbrechen() -> dict:
    """Laufenden Clip in Maestro stoppen. Fertige Clips bleiben."""
    p, k = AKTUELL, AKTUELL.get("kette") or {}
    if not laeuft(p):
        raise MaestroFehler("Es läuft gerade kein Rendern, das abgebrochen werden könnte.")
    nd = p.get("nachdreh") or {}
    if nd.get("status") == "rendert":
        op, feld = (("api.post_director_pipeline_by_pid_stop", "pid") if nd.get("quelle") == "referenz"
                    else ("api.post_cancel_by_job_id", "job_id"))
        antwort = mcp().aufruf("execute_operation", {"operation_id": schutz._op_id(mcp(), op), "path_params": {feld: nd["job_id"]},
                                                     "request_id": planer.neue_request_id("stop")}, timeout=120)
        erg = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
        if isinstance(erg, dict) and erg.get("cancelled") is False:
            raise MaestroFehler(f"Maestro hat nicht abgebrochen (Status: {erg.get('status') or 'unbekannt'}).")
    k["stopp"] = True
    ende = time.time() + 6   # bis die Hintergrundaufgabe es bemerkt hat, sonst zeigt die Oberfläche noch „läuft“
    while laeuft(p) and AUFGABE.get("laeuft") and time.time() < ende:
        time.sleep(.1)
    return {}


def stand() -> dict:
    """Antwort für /api/job. Fragt Maestro nicht, das macht die Hintergrundaufgabe."""
    import deutsch
    p, k = AKTUELL, AKTUELL["kette"]
    if k["status"] == "laeuft" and not AUFGABE.get("laeuft") and time.time() - float(p.get("job_start") or 0) > 5:
        # Der Assistent wurde während des Renderns beendet
        k["status"] = "unterbrochen"
        p["status"] = "fertig" if fertige(p) else "fehler"
        planer.projekt_speichern(p)
    n, gesamt, aktiv = fertige(p), len(p.get("prompts") or []), k["status"] == "laeuft"
    zeiten_je = [v["ende"] - v["start"] for v in p.get("nachdreh_verlauf") or [] if v.get("ende") and v.get("start") and v.get("dateien")]
    schnitt = sum(zeiten_je) / len(zeiten_je) if zeiten_je else 0
    lauf = max(0.0, time.time() - float(LIVE.get("start") or time.time())) if aktiv else 0.0
    schritt, schritte = LIVE.get("schritt") or 0, LIVE.get("schritte") or 0
    einer = aktiv and bool(k.get("einer"))   # nur dieser Clip entsteht neu
    offen = gesamt - int(k["clip"]) if k["modus"] == "durch" and not einer else 0
    rest_clip = LIVE.get("rest") or (max(0.0, schnitt - lauf) if schnitt else None)
    rest = rest_clip + offen * schnitt if aktiv and rest_clip and (schnitt or not offen) else None
    anteil = min(.99, schritt / schritte) if schritte else (min(.95, lauf / schnitt) if schnitt else 0)
    basis = int(k["clip"]) - 1 if aktiv else n
    titel = {"laeuft": _msg("Film wird nahtlos gerendert", "Rendering the seamless film"),
             "wartet": _msg(f"Clip {n} ist fertig. Bitte ansehen.", f"Clip {n} is finished. Please review it."),
             "gestoppt": _msg("Abgebrochen", "Cancelled"), "fehler": _msg("Ein Clip ist fehlgeschlagen", "A clip failed"),
             "unterbrochen": _msg("Unterbrochen", "Interrupted"), "fertig": _msg("Alle Clips sind fertig", "All clips are finished")}[k["status"]]
    if einer:
        titel = _msg(f"Clip {k['clip']} wird neu gerendert", f"Rendering clip {k['clip']} again")
    schneidet = k["status"] == "fertig" and bool(AUFGABE.get("laeuft")) and AUFGABE.get("art") == "kette"
    if schneidet:
        titel = _msg("Der Film wird zusammengeschnitten …", "Joining the film …")
    dateien = [v["dateien"][-1] for v in sorted(p.get("nachdreh_verlauf") or [], key=lambda v: v.get("clip_index", 0))
               if v.get("status") == "uebernommen" and v.get("dateien")]
    if k["status"] == "fertig" and p.get("schnitte"):
        dateien.append(p["schnitte"][-1]["datei"])
    return {
        "status": {"laeuft": "running", "fertig": "completed"}.get(k["status"], k["status"]), "status_de": titel,
        "projekt_status": p.get("status"), "phase_titel": titel, "erklaerung": "", "meldung_de": "", "meldung_original": "",
        "fehler": k.get("fehler"), "aktueller_clip": int(k["clip"]), "clips_gesamt": gesamt, "schritt": schritt,
        "schritte_gesamt": schritte, "prozent": round(100 * anteil, 1) if einer else round(100 * (basis + (anteil if aktiv else 0)) / gesamt, 1) if gesamt else None,
        "vergangen_sek": lauf, "rest_sek": rest, "rest_clip": deutsch.dauer(rest_clip) if aktiv else "",
        "rest_gesamt": deutsch.dauer(rest), "zeitprognose": {}, "eta_sicherheit": None, "clips": p.get("clips_anzeige") or [],
        "laufzeit": deutsch.dauer(lauf or sum(zeiten_je)), "ausgaben": dateien, "fertige_clips": n,
        "fassungen": render.fassungen(p), "roh": {k2: v for k2, v in k.items() if k2 not in ("prompts", "zeit_ok")},
        "kette": {"status": k["status"], "einer": einer, "schneidet": schneidet, "modus": k["modus"], "fertig": n, "gesamt": gesamt, "clip": int(k["clip"]),
                  "datei": dateien[n - 1] if 0 < n <= len(dateien) and k["status"] != "fertig" else "",
                  "dateien": dateien[:n], "nur": [i + 1 for i in range(n) if einzeln_moeglich(p, i) or not _haengt(p, i + 1)] if n == gesamt else [],
                  "neu": [i + 1 for i in k["neu"]]},
    }
