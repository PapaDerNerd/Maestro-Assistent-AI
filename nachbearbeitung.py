"""Nach dem Rendern: Nachdreh-Verlauf, Video selbst zusammenschneiden.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import protokoll

import galerie
import nachdreh
import planer
import schnitt
import re
import time
from pathlib import Path
from mcp_client import MaestroFehler
from zustand import AKTUELL, CONFIG, mcp, melden, ollama


def _verlauf_setzen(nd: dict, status: str) -> None:
    """Eintrag des Nachdreh-Verlaufs (gleiche job_id) auf den neuen Stand setzen."""
    for v in reversed(AKTUELL.get("nachdreh_verlauf") or []):
        if v.get("job_id") == nd.get("job_id"):
            v["status"] = status
            if nd.get("dateien"):
                v["dateien"] = nd["dateien"]
            break


def _vorlage_zurueck(nd: dict) -> None:
    """Gescheiterter Nachdreh: vorbereiteten Prompt wieder bereitlegen, damit ein neuer Versuch ihn benutzt."""
    if nd.get("vorlage"):
        AKTUELL.setdefault("nachdreh_vorlagen", {}).setdefault(str(nd.get("clip_index", 0)), nd["vorlage"])


def clip_dauer(projekt: dict, index: int) -> float:
    """Laenge eines Clips in Sekunden (aus Maestros Fenstern, sonst aus der Anzeige '12.0-21.5 s', sonst 10)."""
    try:
        f = (projekt.get("fenster") or [])[index]
        d = float(f.get("end_seconds", 0)) - float(f.get("start_seconds", 0))
        if d > 0:
            return d
    except (IndexError, TypeError, ValueError, AttributeError):
        pass
    try:
        m = re.match(r"([\d.]+)-([\d.]+)", str((projekt.get("clips_anzeige") or [])[index].get("zeit", "")))
        if m:
            return float(m.group(2)) - float(m.group(1))
    except (IndexError, AttributeError, ValueError):
        pass
    return 10.0


def reihe_stand() -> dict | None:
    """Laufende Nachdreh-Reihe fuer das Sperrfenster, mit geschaetzter Restzeit in Sekunden."""
    import zeiten
    r = AKTUELL.get("_reihe")
    if not r:
        return None
    offen = [nr for nr in r["clips"] if nr not in r["fertig"] and nr not in r["fehler"]]
    sek = sum(zeiten.schaetzen("nachdreh", clip_dauer(AKTUELL, nr - 1))["sek"] for nr in offen)
    nd = AKTUELL.get("nachdreh") or {}
    if offen and nd.get("status") == "rendert":
        sek -= min(time.time() - nd.get("start", time.time()),
                   zeiten.schaetzen("nachdreh", clip_dauer(AKTUELL, nd.get("clip_index", 0)))["sek"])
    neu = {}   # je fertigem Clip: neue Datei und Fassung davor, zum Ansehen waehrend die Reihe noch laeuft
    for v in AKTUELL.get("nachdreh_verlauf") or []:
        nr = v.get("clip_index", -1) + 1
        if nr in r["fertig"] and v.get("status") in ("fertig", "uebernommen") and v.get("dateien"):
            neu[str(nr)] = {"neu": v["dateien"][-1], "vorher": v.get("vorher_datei") or ""}
    return {**r, "offen": len(offen), "rest_sek": round(max(0, sek)), "dateien": neu}


def nachdreh_stand() -> dict:
    """Stand des laufenden/letzten Nachdrehs bei Maestro abfragen und im Projekt nachfuehren (seit v1.17.0 hier,
    damit Route und Nachdreh-Reihe dieselbe Logik nutzen). Rueckgabe wie /api/nachdreh/status."""
    import deutsch
    import render
    import zeiten
    nd = AKTUELL.get("nachdreh") or {}
    gedreht = {}
    for v in AKTUELL.get("nachdreh_verlauf") or []:
        if v.get("status") in ("fertig", "uebernommen"):
            gedreht[v.get("clip_index", 0) + 1] = gedreht.get(v.get("clip_index", 0) + 1, 0) + 1
    if not nd.get("job_id"):
        return {"status": "keiner", "neu_gedreht": gedreht, "reihe": reihe_stand()}
    try:
        st = nachdreh.status(mcp(), nd["job_id"])
    except Exception as e:
        if not render.ist_verwaist(e):
            raise
        if nd.get("status") == "rendert":   # Ergebnis unbekannt -> nicht als fertig werten
            nd["status"] = "fehler"
            _verlauf_setzen(nd, "fehler")
            _vorlage_zurueck(nd)
        AKTUELL["nachdreh"] = {}
        planer.projekt_speichern(AKTUELL)
        return {"status": "keiner", "neu_gedreht": gedreht, "reihe": reihe_stand()}
    nr = nd.get("clip_index", 0) + 1
    if st["status"] in ("completed", "complete", "done") and nd.get("status") == "rendert":
        nd["status"] = "fertig"
        nd["dateien"] = st["dateien"]
        nd["ende"] = time.time()
        _verlauf_setzen(nd, "fertig")
        dauer = time.time() - nd.get("start", time.time())
        protokoll.eintragen(AKTUELL, "nachdreh", f"Nachdreh Clip {nr} fertig nach " + deutsch.dauer(dauer),
                            dateien=st["dateien"])
        if dauer > 60:
            zeiten.merken("startbild" if nd.get("art") == "startbild" else "nachdreh", clip_dauer(AKTUELL, nr - 1), dauer)
        planer.projekt_speichern(AKTUELL)
    elif st["status"] in ("failed", "error", "cancelled") and nd.get("status") == "rendert":
        nd["status"] = "fehler"
        nd["ende"] = time.time()
        _verlauf_setzen(nd, "fehler")
        _vorlage_zurueck(nd)
        protokoll.eintragen(AKTUELL, "fehler", f"Nachdreh Clip {nr} fehlgeschlagen: "
                            + str(st.get("fehler") or st.get("meldung") or st["status"]))
        planer.projekt_speichern(AKTUELL)
    ende = nd.get("ende") or (time.time() if nd.get("status") == "rendert" else None)
    if not ende:   # aeltere Nachdrehs ohne Endzeit: Zeitpunkt der fertigen Datei
        try:
            ende = (galerie.ordner(CONFIG) / (nd.get("dateien") or [""])[-1]).stat().st_mtime
        except OSError:
            ende = time.time()
    return {**st, "clip": nr, "phase": nd.get("status"), "neu_gedreht": gedreht,
            "laufzeit": deutsch.dauer(max(0, ende - nd.get("start", ende))),
            "vorher": nd.get("vorher_datei") or nd.setdefault("vorher_datei", vorher_datei(nr)),
            "reihe": reihe_stand()}


def vorher_datei(nr: int) -> str:
    """Fassung vor dem laufenden Nachdreh: juengste andere Datei desselben Clips in der Galerie (v1.25.1)."""
    nd = AKTUELL.get("nachdreh") or {}
    jetzt = set(nd.get("dateien") or [])
    try:
        eintraege = galerie.liste(CONFIG, {AKTUELL.get("job_id", ""): AKTUELL.get("name", "")}).get("dateien") or []
    except Exception:
        return ""
    for d in eintraege:   # neueste zuerst
        if d.get("pipeline") == AKTUELL.get("job_id") and d.get("clip_nr") == nr and d["name"] not in jetzt:
            return d["name"]
    return ""


def nachdreh_beginnen(pruefung: dict, kategorie: str, problem: str, prompt: str) -> dict:
    """Einen Nachdreh bei Maestro starten: Steckbriefe, Ort und Nebenfiguren einsetzen, Verlauf und Protokoll fuehren."""
    import steckbrief
    if steckbrief.nebenfiguren_ohne_steckbrief(AKTUELL):   # aeltere Projekte: Nebenfiguren einmal beschreiben
        try:
            neu = steckbrief.nebenfiguren_ergaenzen(AKTUELL, ollama(), melden)
            if neu:
                melden("Nebenfiguren bekommen ein festes Aussehen: " + ", ".join(neu))
        except Exception as e:   # Nachdreh soll daran nicht scheitern
            melden(f"Nebenfiguren konnten nicht beschrieben werden ({e}).")
    try:
        ollama().entladen()
    except Exception:
        pass
    import schutz
    schutz.speicher_frei(mcp())
    prompt = steckbrief.alles_einfuegen(prompt or pruefung.get("prompt", ""), AKTUELL)
    ci = int(pruefung.get("clip_index", 0) or 0)   # v1.23.0: Haltungs-Uebergabe vom vorigen Clip
    alle = AKTUELL.get("prompts") or []
    fertig = bool(nachdreh.vorlage(AKTUELL, ci).get("fertig"))   # Bühnen-Abgleich: Anfangszustand passt schon zum neuen Ablauf
    if 0 < ci < len(alle) and not fertig:
        prompt = steckbrief.uebergabe_einfuegen(prompt, alle[ci - 1].get("video_prompt", ""), AKTUELL, ci + 1)
    fenster = AKTUELL.get("fenster") or []
    if ci < len(fenster) and not fertig:   # v1.27.6: Lippensync auch beim Nachdreh
        einzel = [{"video_prompt": prompt}]
        steckbrief.gesang_alle(einzel, [fenster[ci]], AKTUELL)
        prompt = einzel[0]["video_prompt"]
    erg = nachdreh.starten(mcp(), AKTUELL, pruefung, kategorie, problem, prompt)
    AKTUELL["nachdreh"] = {**erg, "status": "rendert", "start": time.time(), "problem": problem, "prompt": prompt,
                           "vorher_datei": pruefung.get("datei") or ""}   # v1.25.1: fuer den Vorher/Nachher-Vergleich
    AKTUELL.setdefault("nachdreh_verlauf", []).append(dict(AKTUELL["nachdreh"]))
    vl = (AKTUELL.get("nachdreh_vorlagen") or {}).pop(str(ci), None)   # vorbereiteter Prompt ist jetzt verbraucht
    vl = (AKTUELL.get("buehne_neu") or {}).pop(str(ci), None) if not vl else vl
    if vl:
        AKTUELL["nachdreh"]["vorlage"] = vl   # kommt zurueck, falls Maestro scheitert
    AKTUELL.pop("_nachdreh_pruefung", None)
    planer.projekt_speichern(AKTUELL)
    protokoll.eintragen(AKTUELL, "nachdreh", f"Nachdreh Clip {pruefung['clip_index'] + 1} gestartet",
                        problem=problem, kategorie=kategorie, prompt=prompt, job_id=erg.get("job_id"))
    return erg


def fassung_waehlen(job_id: str) -> int:
    """Fertige Nachdreh-Fassung fuers Video waehlen; Rueckgabe: Clip-Index."""
    verlauf = AKTUELL.get("nachdreh_verlauf") or []
    eintrag = next((v for v in verlauf if v.get("job_id") == job_id), None)
    if not eintrag or eintrag.get("status") not in ("fertig", "uebernommen") or not eintrag.get("dateien"):
        raise MaestroFehler("Diese Fassung gibt es nicht (mehr).")
    ci = int(eintrag.get("clip_index", 0))
    for v in verlauf:
        if int(v.get("clip_index", -1)) == ci and v.get("status") == "uebernommen":
            v["status"] = "fertig"
    eintrag["status"] = "uebernommen"
    protokoll.eintragen(AKTUELL, "nachdreh", f"Clip {ci + 1}: Nachdreh-Fassung fürs Video gewählt ({eintrag['dateien'][-1]})")
    return ci


def reihe_pruefen(clips: list[int]) -> dict:
    """Vorschau fuer mehrere Nachdrehs: Budget, Zeit, Hinweise – startet nichts."""
    import zeiten
    clips = sorted({int(c) for c in clips if 1 <= int(c) <= len(AKTUELL.get("prompts") or [])})
    if not clips:
        raise ValueError("Bitte mindestens einen Clip wählen.")
    frei_gesamt = nachdreh.budget_stand(AKTUELL, 0)["frei"]
    zeilen, gehen = [], []
    for nr in clips:
        b = nachdreh.budget_stand(AKTUELL, nr - 1)
        ok = b["clip_benutzt"] < b["clip_max"] and len(gehen) < frei_gesamt
        zeilen.append({"clip": nr, "benutzt": b["clip_benutzt"], "max": b["clip_max"], "geht": ok})
        if ok:
            gehen.append(nr)
    sek = sum(clip_dauer(AKTUELL, nr - 1) for nr in gehen)
    import steckbrief
    neben = steckbrief.nebenfiguren(AKTUELL)
    mit_gruppe = [nr for nr in gehen if steckbrief.gruppe_im_prompt(
        ((AKTUELL.get("prompts") or [])[nr - 1] or {}).get("video_prompt", ""), neben)]
    return {"clips": zeilen, "gehen": gehen, "frei_gesamt": frei_gesamt, "gesamt_max": nachdreh.MAX_GESAMT,
            "mit_gruppe": mit_gruppe,
            "dauer": zeiten.text("nachdreh", sek) if gehen else "–",
            "ohne_refiner": bool(AKTUELL.get("self_refiner"))}


def _reihe_haelt(rest: list[int]) -> None:
    if rest:
        melden("Die Reihe hält hier an, damit keine Nachdrehs verloren gehen. "
               f"Nicht gestartet: Clip {', '.join(map(str, rest))}")


def nachdreh_reihe(clips: list[int], kategorie: str, problem: str, uebernehmen: bool = True,
                   uebergang: str = "", blende: float = 0) -> None:
    """Mehrere Clips nacheinander nachdrehen (seit v1.17.0; vorher nur einzeln per Klick).
    Jeder Clip nimmt seinen eigenen Prompt; Steckbriefe, Ort und Nebenfiguren werden frisch eingesetzt.
    Danach auf Wunsch alle neuen Fassungen uebernehmen und das Video neu schneiden."""
    import schutz
    import zeiten
    vorschau = reihe_pruefen(clips)
    liste = vorschau["gehen"]
    uebersprungen = [z["clip"] for z in vorschau["clips"] if not z["geht"]]
    if uebersprungen:
        melden("Nachdreh-Budget reicht nicht für Clip " + ", ".join(map(str, uebersprungen)) + " – wird übersprungen.")
    if not liste:
        raise MaestroFehler("Für keinen der gewählten Clips ist noch ein Nachdreh frei.")
    AKTUELL["_reihe"] = {"clips": liste, "fertig": [], "fehler": [], "aktuell": None, "uebernehmen": bool(uebernehmen)}
    fertige_jobs = []
    voll = False
    try:
        for i, nr in enumerate(liste, 1):
            AKTUELL["_reihe"]["aktuell"] = nr
            ci = nr - 1
            melden(f"Clip {nr} ({i} von {len(liste)}): Maestro prüft den Clip …")
            try:
                eigene = AKTUELL.get("prompts") or []
                eigener = (eigene[ci] or {}).get("video_prompt", "") if isinstance(eigene[ci], dict) else ""
                vorher = nachdreh.letzte_fassung(AKTUELL, ci)
                if vorher and vorher.get("prompt"):
                    eigener = vorher["prompt"]
                vl = nachdreh.vorlage(AKTUELL, ci)   # v1.23.1: vorbereiteter Nachdreh
                if vl:
                    eigener = vl["prompt"]
                pruefung = nachdreh.pruefen(mcp(), AKTUELL["job_id"], ci, eigener,
                                            vorher["dateien"][-1] if vorher else "", vorrang=bool(vl), figuren=planer.namen(AKTUELL))
                erg = nachdreh_beginnen(pruefung, kategorie, (vl.get("problem") if vl else "") or problem, pruefung["prompt"])
            except schutz.SpeicherFehler as e:
                AKTUELL["_reihe"]["fehler"].append(nr)
                melden(f"❌ {e}")
                _reihe_haelt(liste[i:])
                break
            except MaestroFehler as e:
                AKTUELL["_reihe"]["fehler"].append(nr)
                melden(f"❌ Clip {nr} ließ sich nicht starten: {e}")
                continue
            melden(f"Clip {nr} wird neu gedreht (Auftrag {erg['job_id'][:8]}, {zeiten.text('nachdreh', clip_dauer(AKTUELL, ci))}) …")
            grenze = time.time() + max(3600, 3 * zeiten.schaetzen("nachdreh", clip_dauer(AKTUELL, ci))["bis"])
            while True:
                time.sleep(15)
                st = nachdreh_stand()
                if st.get("phase") == "fertig":
                    AKTUELL["_reihe"]["fertig"].append(nr)
                    fertige_jobs.append(erg["job_id"])
                    melden(f"✅ Clip {nr} fertig ({st.get('laufzeit')}): {(st.get('dateien') or ['?'])[-1]}")
                    break
                if st.get("phase") == "fehler" or st.get("status") == "keiner":
                    AKTUELL["_reihe"]["fehler"].append(nr)
                    melden(f"❌ Clip {nr} fehlgeschlagen: {st.get('fehler') or st.get('meldung') or st.get('status')}")
                    voll = nachdreh.speicher_voll(st.get("fehler") or st.get("meldung"))
                    break
                if time.time() > grenze:
                    AKTUELL["_reihe"]["fehler"].append(nr)
                    melden(f"❌ Clip {nr} dauert ungewöhnlich lange – die Reihe hört hier auf. Bitte in Maestro nachsehen.")
                    raise MaestroFehler(f"Nachdreh von Clip {nr} hängt.")
            if voll:
                _reihe_haelt(liste[i:])
                break
        r = AKTUELL["_reihe"]
        melden(f"Nachdreh-Reihe fertig: {len(r['fertig'])} von {len(liste)} Clips neu gedreht"
               + (f", fehlgeschlagen: {', '.join(map(str, r['fehler']))}" if r["fehler"] else "") + ".")
        protokoll.eintragen(AKTUELL, "nachdreh", "Nachdreh-Reihe fertig", fertig=r["fertig"], fehler=r["fehler"])
        if uebernehmen and fertige_jobs:
            for job in fertige_jobs:
                fassung_waehlen(job)
            planer.projekt_speichern(AKTUELL)
            melden("Neue Fassungen übernommen – schneide das Video neu …")
            video_neu_schneiden(uebergang, blende)
    finally:
        AKTUELL.pop("_reihe", None)
        planer.projekt_speichern(AKTUELL)


def aktuelle_clips(projekt: dict, melden=melden) -> list[dict]:
    """Je Clip die Datei, die ins Video kommt (uebernommener Nachdreh oder Maestros Clip)."""
    if not projekt.get("job_id"):
        raise MaestroFehler("Das Projekt wurde noch nicht gerendert.")
    ordner = galerie.ordner(CONFIG)
    if projekt.get("kette"):   # jeder Clip war ein eigener Auftrag, es zählt nur die gewählte Fassung
        return schnitt.clip_liste(projekt, [{} for _ in projekt["prompts"]], ordner)
    pipeline_clips = None
    if not projekt.get("verwaist"):
        melden("Hole die aktuelle Clip-Liste von Maestro …")
        try:
            pipeline_clips = nachdreh.pipeline_zustand(mcp(), projekt["job_id"]).get("clips") or []
        except MaestroFehler as e:
            melden(f"Maestro liefert den Projektstand nicht ({str(e)[:120]}) – nehme die Clips aus dem Ausgabeordner.")
    if pipeline_clips is None:
        pipeline_clips = schnitt.lokale_clips(projekt, ordner)
        melden(f"{len(pipeline_clips)} Clips aus dem Ausgabeordner gefunden.")
        ersetzt = [str(i + 1) for i, c in enumerate(pipeline_clips) if c.get("ersatz")]
        if ersetzt:
            melden("Original fehlt, nehme die Nachdreh-Fassung für Clip " + ", ".join(ersetzt) + ".")
    return schnitt.clip_liste(projekt, pipeline_clips, ordner)


def anfaenge_pruefen(projekt: dict, clips: list[dict] | None = None, melden=melden) -> dict[int, dict]:
    """v1.24.0: leere/graue Clip-Anfaenge finden (Ergebnis je Datei im Projekt gespeichert)."""
    import anfang
    import einblendung
    ffmpeg = einblendung.ffmpeg_finden(CONFIG)
    if not ffmpeg:
        raise MaestroFehler("ffmpeg nicht gefunden (Einstellungen → ffmpeg-Pfad).")
    clips = clips if clips is not None else aktuelle_clips(projekt, melden)
    prompts = projekt.get("prompts") or []
    mit = []
    for c in clips:   # der Prompt sagt, welche Schnitte geplant waren und ob gleich gesungen oder gesprochen wird
        i = int(c["nr"]) - 1
        eigener = prompts[i].get("video_prompt", "") if i < len(prompts) and isinstance(prompts[i], dict) else ""
        mit.append({**c, "prompt": (nachdreh.uebernommene_fassung(projekt, i) or {}).get("prompt") or eigener})
    return anfang.fuer_clips(ffmpeg, projekt, mit)


def einschuebe_setzen(projekt: dict, clips: list[dict], melden=print) -> int:
    """v1.26.0: projekt['einschuebe'] = {Clip-Index: {ab, quelle (Clip-Index), quelle_ab, fuer_datei}} an die Clips haengen.
    Gilt nur fuer die Fassung, an der die Zeit gemessen wurde (fuer_datei) – sonst Hinweis und weglassen."""
    n = 0
    nach_nr = {c["nr"]: c for c in clips}
    for k, e in (projekt.get("einschuebe") or {}).items():
        c, q = nach_nr.get(int(k) + 1), nach_nr.get(int(e.get("quelle", -9)) + 1)
        if not c or not q:
            continue
        if e.get("fuer_datei") and Path(c["datei"]).name != e["fuer_datei"]:
            melden(f"Clip {c['nr']}: Einschub übersprungen – er gehört zu einer anderen Fassung dieses Clips.")
            continue
        c["einschub"] = {"ab": float(e["ab"]), "datei": q["datei"], "quelle_ab": float(e.get("quelle_ab") or 0)}
        melden(f"Clip {c['nr']}: ab {float(e['ab']):.1f} s Ausschnitt aus Clip {q['nr']} (ab {float(e.get('quelle_ab') or 0):.1f} s).")
        n += 1
    return n


def video_neu_schneiden(uebergang: str = "", blende: float = 0) -> None:
    """Gesamtvideo selbst mit ffmpeg schneiden (Maestros Rejoin ist fuer Agenten gesperrt, Issue #240)."""
    import anfang
    projekt = AKTUELL
    ordner = galerie.ordner(CONFIG)
    clips = aktuelle_clips(projekt, melden)
    if projekt.get("anfang_reparieren", True):   # v1.24.0: leeren Anfang mit dem ersten guten Bild ueberdecken
        try:
            befunde = anfaenge_pruefen(projekt, clips, melden)
        except MaestroFehler:
            befunde = {}
        for c in clips:
            if c["nr"] in befunde:
                c["anfang"] = anfang.filter_text(befunde[c["nr"]], str(c["nr"]))
                c["anfang_einfach"] = anfang.filter_text(befunde[c["nr"]], einfach=True)
                melden(f"Clip {c['nr']}: {anfang.text(befunde[c['nr']])} – {anfang.art_text(befunde[c['nr']])}.")
    einschuebe_setzen(projekt, clips, melden)
    neu = [str(c["nr"]) for c in clips if c["nachdreh"]]
    if neu and not projekt.get("kette"):
        melden("Neu gedrehte Clips im Video: " + ", ".join(neu))
    if uebergang in schnitt.UEBERGAENGE:
        projekt["uebergang"] = {"art": uebergang, "dauer": float(blende or 0.3)}
    wahl = projekt.get("uebergang") or {"art": "hart", "dauer": 0.3}
    try:
        ziel = schnitt.zusammenschneiden(CONFIG, projekt, clips, ordner, melden, wahl["art"], wahl["dauer"])
    except MaestroFehler:
        if not any(c.get("anfang") != c.get("anfang_einfach") for c in clips):
            raise
        melden("Der Schnitt mit gefüllten Anfängen hat nicht geklappt. Ich versuche es noch einmal mit Standbildern …")
        for c in clips:
            c["anfang"] = c.get("anfang_einfach")
        ziel = schnitt.zusammenschneiden(CONFIG, projekt, clips, ordner, melden, wahl["art"], wahl["dauer"])
    projekt.setdefault("schnitte", []).append({"datei": ziel.name, "zeit": time.time(), "nachdrehs": neu})
    protokoll.eintragen(projekt, "schnitt", f"Video neu geschnitten: {ziel.name}", uebergang=wahl, nachdrehs=neu)
    planer.projekt_speichern(projekt)


def video_exportieren(optionen: dict) -> None:
    """Export (v1.13.0): hochskalieren (Maestro), Format, Lautheit, Vorschaubild."""
    import export
    projekt = AKTUELL
    ordner = galerie.ordner(CONFIG)
    o = export.optionen_pruefen(optionen)
    if o["hochskalieren"] != "aus":
        import schutz
        lage = schutz.maestro_lage(mcp())
        if lage["auftraege"] or lage["belegt"]:
            raise MaestroFehler("Maestro arbeitet gerade (" + (", ".join(lage["auftraege"]) or "ein Auftrag") +
                                "). Hochskalieren bitte starten, wenn Maestro frei ist.")
    erg = export.exportieren(CONFIG, projekt, ordner, o, mcp() if o["hochskalieren"] != "aus" else None, melden)
    projekt.setdefault("exporte", []).append({**erg, "zeit": time.time(), "optionen": o})
    projekt["export_wahl"] = {k: v for k, v in o.items() if k != "quelle"}
    protokoll.eintragen(projekt, "schnitt", f"Export: {erg['video']} ({erg['groesse']})", export=erg, optionen=o)
    planer.projekt_speichern(projekt)


def maestro_rejoin() -> None:
    """Maestros eigener Rejoin (seit Maestro 4.3 fuer Agenten erlaubt, Issue #240).
    Nimmt Maestros aktuelle Clip-Fassungen; ohne unsere Uebergaenge, Lautheit oder lokale Fassungswahl."""
    import schutz
    projekt = AKTUELL
    if projekt.get("verwaist"):
        raise MaestroFehler("Dieses Projekt stammt aus einer früheren Maestro-Verbindung – Maestro lässt den Rejoin "
                            "nicht zu. Bitte „✂ Video … neu zusammenschneiden“ nehmen.")
    pid = projekt.get("job_id")
    if not pid:
        raise MaestroFehler("Kein Maestro-Projekt geöffnet.")
    melden("Maestro fügt die Clips selbst zusammen (Rejoin) …")
    op = schutz._op_id(mcp(), "api.post_director_pipelines_by_pid_rejoin")
    try:
        antwort = mcp().aufruf("execute_operation", {"operation_id": op, "path_params": {"pid": pid},
                                                     "request_id": planer.neue_request_id("rejoin")}, timeout=1800)
    except MaestroFehler as e:
        if "binary transfers" in str(e):
            raise MaestroFehler("Dein Maestro lässt den Rejoin für Agenten noch nicht zu – das geht erst ab "
                                "Maestro 4.3.0. Bitte Maestro in Pinokio aktualisieren oder selbst schneiden.") from e
        raise
    erg = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    if isinstance(erg, dict) and erg.get("error"):
        raise MaestroFehler("Maestro-Rejoin fehlgeschlagen: " + str(erg["error"]))
    datei = ""
    if isinstance(erg, dict):
        datei = str(erg.get("filename") or erg.get("output") or erg.get("video_filename") or "")
    datei = re.split(r"[\\/]", datei)[-1] if datei else ""
    projekt.setdefault("maestro_rejoins", []).append({"datei": datei, "zeit": time.time()})
    protokoll.eintragen(projekt, "schnitt", f"Maestro-Rejoin: {datei or 'fertig'}", antwort=erg)
    planer.projekt_speichern(projekt)
    melden(f"Fertig: Maestro hat das Video zusammengefügt{': ' + datei if datei else ''}.")
