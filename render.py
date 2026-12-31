"""Rendern, Status verfolgen, Testlauf.

Teil des Maestro Assistenten (aus app.py ausgelagert in v1.9.0)."""
from __future__ import annotations

import lernzeit

import steckbrief
import kontinuitaet

import protokoll

import aufloesung
import deutsch
import galerie
import json
import planer
import pruefung as promptcheck
import re
import schutz
import time
from mcp_client import MaestroFehler
from pathlib import Path
from planung import kontext_holen
from zustand import AKTUELL, CONFIG, mcp, melden, ollama
def _job_id(daten) -> str | None:
    if isinstance(daten, dict):
        for k in ("job_id", "pipeline_id", "task_id", "id"):
            if isinstance(daten.get(k), (str, int)):
                return str(daten[k])
        for v in daten.values():
            r = _job_id(v)
            if r:
                return r
    return None


PLAN_WEG = re.compile(r"unavailable or expired|prepare a new revision|prepared plan (?:is )?(?:not found|unknown|expired)", re.I)
UNSICHER_WOERTER = ("timeout", "zeitueberschreitung", "zeitüberschreitung", "timed out", "connection", "verbindung",
                    "reset", "broken pipe", "10054")


def _einreichen(prepared_id: str) -> dict:
    """Genau diese gepruefte Fassung einreichen. Die request_id haengt fest an der prepared_id:
    Bei unsicherer Antwort (Zeitueberschreitung, Verbindung weg) wird mit derselben ID per
    get_submission nachgefragt statt neu eingereicht (laut Maestro-Doku Agent Access)."""
    request_id = f"submit-{prepared_id}"
    try:
        return mcp().aufruf("submit_authored_generation", {"prepared_id": prepared_id, "request_id": request_id})
    except MaestroFehler as e:
        if not any(w in str(e).lower() for w in UNSICHER_WOERTER):
            raise
        melden("Antwort von Maestro unsicher – frage mit derselben Auftrags-ID nach (get_submission) ...")
        time.sleep(3)
        return mcp().aufruf("get_submission", {"request_id": request_id})


def rendern(bestaetigte_id: str = "",zeit_ok="") -> None:
    projekt = AKTUELL
    if not projekt.get("prepared_id") or projekt.get("status") not in ("wartet_auf_ok", "rendert"):
        raise MaestroFehler("Kein freigegebener, gepruefter Plan vorhanden.")
    kontinuitaet.pruefe_freigabe(projekt,zeit_ok=zeit_ok)
    if bestaetigte_id != projekt["prepared_id"]:
        raise MaestroFehler("Die Einstellungen haben sich geändert, seit du sie bestätigt hast (anderer Stand als in der "
                            "Tabelle). Bitte Seite „Prüfen & Freigeben“ neu laden, Tabelle ansehen und erneut bestätigen.")
    melden("Gebe Grafikspeicher frei (Ollama entladen) ...")
    ollama().entladen()
    projekt["request_submit"] = f"submit-{projekt['prepared_id']}"
    planer.projekt_speichern(projekt)
    melden("Starte Rendern in Maestro ...")
    try:
        antwort = _einreichen(projekt["prepared_id"])
    except MaestroFehler as e:
        if not PLAN_WEG.search(str(e)):
            raise
        # v1.22.2: Maestro kennt den geprueften Plan nicht mehr (z. B. nach Neustart von Maestro).
        # Mit denselben Prompts und Einstellungen neu pruefen lassen – gerendert wird erst nach erneutem OK.
        melden("Maestro hatte den geprüften Plan nicht mehr (z. B. nach einem Neustart von Maestro). Lasse ihn mit denselben Einstellungen neu prüfen ...")
        from planung import erneut_pruefen
        erneut_pruefen([])
        raise MaestroFehler("Maestro hatte den geprüften Plan nicht mehr (z. B. nach einem Neustart von Maestro). Er ist jetzt mit "
                            "denselben Prompts und Einstellungen neu geprüft – bitte Häkchen setzen und noch einmal „Rendern starten“.") from None
    if projekt.pop("kette", None):   # die Clips eines nahtlosen Films gehören nicht in den neuen
        projekt.update(nachdreh={}, nachdreh_verlauf=[])
    for alt in ("verwaist", "abgebrochen", "job_ende"):   # v1.27.4: neuer Auftrag – Reste des alten nicht mitschleppen
        projekt.pop(alt, None)
    projekt.update(job_id=_job_id(antwort), job_antwort=antwort, job_start=time.time(), status="rendert")
    lernzeit.start_job(projekt["job_id"],lernzeit.projektzeit(projekt))
    preset = planer.preset_speichern(projekt)
    planer.projekt_speichern(projekt)
    melden(f"Render gestartet. Job: {projekt['job_id']}. Preset gespeichert: {preset.name}")
    protokoll.eintragen(projekt, "render", "Render gestartet", job_id=projekt["job_id"], prepared_id=projekt["prepared_id"],
                        modell=(projekt.get("einstellungen") or {}).get("model_type"),
                        aufloesung=(projekt.get("einstellungen") or {}).get("resolution"))


FERTIG_WOERTER = ("completed", "complete", "done", "finished", "success", "succeeded")
def test_abbrechen() -> dict:
    """Laufenden Testclip stoppen. Projekt und Freigabe bleiben unverändert."""
    pid = str(TEST.get("job_id") or "")
    if not pid or TEST.get("status") != "rendert":
        raise MaestroFehler("Es läuft gerade kein Rendern, das abgebrochen werden könnte.")
    op = schutz._op_id(mcp(), "api.post_director_pipeline_by_pid_stop")
    antwort = mcp().aufruf("execute_operation", {"operation_id": op, "path_params": {"pid": pid},
                                                 "request_id": planer.neue_request_id("stop")}, timeout=120)
    erg = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    if isinstance(erg, dict) and erg.get("cancelled") is False:
        raise MaestroFehler(f"Maestro hat nicht abgebrochen (Status: {erg.get('status') or 'unbekannt'}).")
    lernzeit.job(pid, False)
    TEST.update(status="fehler", fehler="Testclip auf Wunsch abgebrochen.", dauer_sek=round(time.time() - TEST["start"]))
    protokoll.eintragen(AKTUELL, "test", "Testlauf auf Wunsch abgebrochen", job_id=pid)
    return erg if isinstance(erg, dict) else {}


def abbrechen(projekt: dict) -> dict:
    """v1.27.1: laufendes Rendern in Maestro stoppen (Director-Pipeline 'stop', Scope generate).
    Fertige Clips bleiben in Maestros Ordner; danach kann neu geplant/geprueft und neu gerendert werden."""
    if projekt.get("kette"):
        import kette
        return kette.abbrechen()
    pid = str(projekt.get("job_id") or "")
    if not pid or projekt.get("status") != "rendert":
        raise MaestroFehler("Es läuft gerade kein Rendern, das abgebrochen werden könnte.")
    op = schutz._op_id(mcp(), "api.post_director_pipeline_by_pid_stop")
    antwort = mcp().aufruf("execute_operation", {"operation_id": op, "path_params": {"pid": pid},
                                                 "request_id": planer.neue_request_id("stop")}, timeout=120)
    erg = antwort.get("result", antwort) if isinstance(antwort, dict) else {}
    if isinstance(erg, dict) and erg.get("cancelled") is False:
        raise MaestroFehler(f"Maestro hat nicht abgebrochen (Status: {erg.get('status') or 'unbekannt'}).")
    lernzeit.job(projekt.get("job_id"),False)
    projekt.update(status="fehler", job_ende=time.time(), abgebrochen=True)
    protokoll.eintragen(projekt, "fehler", "Rendern auf Wunsch abgebrochen – fertige Clips bleiben erhalten.")
    planer.projekt_speichern(projekt)
    melden("⏹ Rendern abgebrochen. Fertige Clips bleiben erhalten; du kannst den Plan ändern und neu prüfen lassen.")
    return erg if isinstance(erg, dict) else {}


FEHLER_WOERTER = ("failed", "error", "cancelled", "canceled", "aborted", "crashed", "interrupted")
PIPELINE_OP = {"id": "api.get_director_pipelines_by_pid"}


def _pipeline_op_id() -> str:
    """Operation-ID fuer den Director-Pipeline-Status (kann einen Hash-Zusatz haben)."""
    if PIPELINE_OP.get("geprueft"):
        return PIPELINE_OP["id"]
    try:
        liste = json.dumps(mcp().aufruf("list_operations", {}), ensure_ascii=False)
        import re
        treffer = re.findall(r"api\.get_director_pipelines_by_pid(?:\.[0-9a-f]+)?", liste)
        if treffer:
            PIPELINE_OP["id"] = treffer[0]
    except MaestroFehler:
        pass
    PIPELINE_OP["geprueft"] = True
    return PIPELINE_OP["id"]


def _pipeline_status(pid: str) -> dict | None:
    try:
        antwort = mcp().aufruf("execute_operation", {"operation_id": _pipeline_op_id(),
                                                     "path_params": {"pid": pid}}, timeout=60)
    except MaestroFehler:
        return None
    zustand = antwort.get("result", antwort) if isinstance(antwort, dict) else None
    if not isinstance(zustand, dict) or "status" not in zustand:
        return None
    f = zustand.get("progress") if isinstance(zustand.get("progress"), dict) else {}
    return {
        "status": zustand.get("status"),
        "phase": zustand.get("phase"),
        "meldung": f.get("message"),
        "schritt": f.get("step"),
        "schritte_gesamt": f.get("total_steps"),
        "aktueller_clip": f.get("current_clip"),
        "clips_gesamt": f.get("total_clips") or len(zustand.get("clips") or []),
        "rest_clip_sek": f.get("clip_eta_seconds"),
        "rest_gesamt_sek": f.get("project_eta_seconds"),
        "eta_sicherheit": f.get("eta_confidence"),
        "fehler": zustand.get("error"),
        "fertig_um": zustand.get("completed_at"),
        "ausgaben": [str(x) for x in (zustand.get("output_files") or [])],
    }


# ------------------------------------------------------------ Testlauf (Probeclip)
TEST: dict = {}
SCHWANZ = re.compile(r"\s(?=(?:\S+ (?:and \S+ )?(?:each )?appears? exactly once|Vertical \d|Soundscape:|While talking,|Only the tagged|Only the written|No dialogue:))")


def prompt_kuerzen(prompt: str, dauer: float) -> tuple[str, list[str]]:
    """Shots entfernen, die nach der neuen Laenge beginnen. Rueckgabe (prompt, entfallene Dialoge)."""
    m = SCHWANZ.search(prompt)
    kopf, schwanz = (prompt[:m.start()], prompt[m.start():]) if m else (prompt, "")
    grenzen = [0, *(m.start() for m in planer.taktmarken(kopf)), len(kopf)]
    teile = [kopf[a:b] for a,b in zip(grenzen,grenzen[1:])]
    behalten, weg = [], []
    for t in teile:
        z = re.match(r"(?:\[Shot \d+\] )?At (\d+):(\d+(?:\.\d+)?)", t)
        if z and int(z.group(1)) * 60 + float(z.group(2)) >= dauer - 0.8:
            weg += re.findall(r"<d>(?:\[[^\]]*\])?\s*(.*?)</d>", t)
            continue
        behalten.append(t)
    return ("".join(behalten).rstrip() + " " + schwanz.strip()).strip(), weg


def einzelclip(haupt: dict, idx: int, dauer: float, aufl: str, refiner: bool, ohne_proben: bool = False) -> dict:
    """Einen Clip des Films als eigenes kleines Projekt mit Referenzbildern prüfen lassen. Rendert nichts.
    ohne_proben: keine Stimmproben mitschicken. H3 spricht sonst manchmal den Satz aus der Probe nach."""
    test = {"art": "kurzfilm", "briefing": haupt.get("briefing") or "", "szenen": haupt.get("szenen") or "",
            "bilder": haupt.get("bilder") or [], "modell": haupt.get("modell") or "", "aufloesung": aufl,
            "dauer": dauer, "format": haupt.get("format", "16:9"), "self_refiner": refiner, "seed": None}
    if haupt.get("max_shot_frames"):   # Test W: sonst teilt Maestro einen langen Dialogclip im Testlauf auf
        test["max_shot_frames"] = haupt["max_shot_frames"]
    if haupt.get("baukasten"):
        test["baukasten"] = haupt["baukasten"]
    test["gegenstaende"] = steckbrief.gegenstaende(haupt)   # ihre Bilder sind Referenzen wie im ganzen Film
    import aussen
    if aussen.im_prompt(haupt["prompts"][idx].get("video_prompt")):   # sonst zeigt H3 draußen den Innenraum
        test["bilder"] = [b for b in test["bilder"] if b.get("rolle") != "scene"]
        test["gegenstaende"] = []
    if ohne_proben:
        test["bilder"] = [{**b, "stimme": ""} for b in test["bilder"]]
    kontext = kontext_holen(test)
    tf = planer.fenster_aus_kontext(kontext)
    if len(tf) != 1:
        raise MaestroFehler("Der Testclip braucht genau ein Maestro-Zeitfenster. Bitte eine kleinere Auflösung oder einen kürzeren Clip wählen.")
    p = dict(haupt["prompts"][idx])
    if ohne_proben:
        p["video_prompt"] = re.sub(r" in the voice referenced from <Audio \d+>", "", p["video_prompt"])
    planer.bildfelder_anpassen(p, kontext)
    # v1.21.3: wie beim Nachdreh Steckbriefe, Ort und Nebenfiguren (mit Gruppen-Unschaerfe) frisch einsetzen –
    # sonst testet der Testlauf aeltere Projekte ohne die festen Beschreibungen
    if steckbrief.nebenfiguren_ohne_steckbrief(haupt):
        try:
            neu = steckbrief.nebenfiguren_ergaenzen(haupt, ollama(), melden)
            if neu:
                melden("Nebenfiguren bekommen ein festes Aussehen: " + ", ".join(neu))
        except Exception as e:
            melden(f"Nebenfiguren konnten nicht beschrieben werden ({e}).")
    vorher = p.get("video_prompt", "")
    p["video_prompt"] = steckbrief.alles_einfuegen(vorher, haupt)
    if idx > 0:   # v1.23.0: Haltungs-Uebergabe vom vorigen Clip
        p["video_prompt"] = steckbrief.uebergabe_einfuegen(p["video_prompt"], haupt["prompts"][idx - 1].get("video_prompt", ""), haupt, idx + 1)
    eingefuegt = p["video_prompt"] != vorher
    voll = float(haupt["fenster"][idx].get("end_seconds") or 0) - float(haupt["fenster"][idx].get("start_seconds") or 0)
    weg = []
    if dauer < voll - 0.3:
        p["video_prompt"], weg = prompt_kuerzen(p["video_prompt"], dauer)
    import prompt_sprache
    namen = planer.namen(haupt) + list(steckbrief.nebenfiguren(haupt))
    if prompt_sprache.pruefen(ollama(), p, namen):
        raise MaestroFehler(prompt_sprache.fehler_text(p["video_prompt"], namen, idx + 1))
    plan = planer.plan_bauen(kontext, tf, [p])
    vorbereitet = mcp().aufruf("prepare_authored_generation", {
        "context_id": kontext["context_id"], "plan": plan, "request_id": planer.neue_request_id("test-prepare")})
    return {"projekt": test, "kontext": kontext, "fenster": tf, "prompt": p, "plan": plan, "vorbereitet": vorbereitet,
            "weg": weg, "eingefuegt": eingefuegt}


def testlauf_vorbereiten(clip_nr: int, kurz: bool, aufl_wahl: str = "", self_refiner=None, seed=None, zeit_ok="") -> None:
    if TEST.get("status") == "wartet_auf_ok":
        TEST.clear()  # Ein fehlgeschlagener neuer Test darf keine alte Freigabe zurücklassen.
    haupt = AKTUELL
    prompts, fenster = haupt.get("prompts") or [], haupt.get("fenster") or []
    if not prompts or not fenster:
        raise MaestroFehler("Für einen Testlauf zuerst einen Plan erstellen.")
    idx = max(1, min(int(clip_nr), len(fenster))) - 1
    kontinuitaet.pruefe_freigabe(haupt,idx+1,zeit_ok)
    f = fenster[idx]
    voll = float(f.get("end_seconds") or 0) - float(f.get("start_seconds") or 0)
    dauer = round(min(voll, 5.0) if kurz else voll, 2)
    if dauer < voll and haupt.get("beats"):
        import handlung
        raise MaestroFehler(handlung.msg("Bestätigte Handlungen erfordern den vollständigen Clip.",
                                       "Confirmed actions require the full clip."))
    if dauer < voll and "<d>" in prompts[idx].get("video_prompt", "").lower():
        raise MaestroFehler("Dieser Clip enthält Dialog. Bitte „auf 5 s kürzen“ ausschalten, damit alle Zeilen vollständig bleiben.")
    aufl = aufl_wahl or aufloesung.test_aufloesung(haupt.get("format", "16:9"))
    refiner = bool(haupt.get("self_refiner")) if self_refiner is None else bool(self_refiner)
    seed = None   # Maestro 4.6.0: der Director setzt seed=-1 fest (director_pipeline.py) – ein fester Seed wirkt nicht
    melden(f"Testlauf: Clip {idx + 1}, {dauer:.1f} s, Auflösung {aufl} ...")
    schutz.maestro_pruefen(mcp(), melden, modell_warnen=False)
    e = einzelclip(haupt, idx, dauer, aufl, refiner)
    test, kontext, tf, p, plan, vorbereitet, weg, eingefuegt = (e[k] for k in (
        "projekt", "kontext", "fenster", "prompt", "plan", "vorbereitet", "weg", "eingefuegt"))
    import bausteine, drehbuch, prompt_sprache
    tabelle = [["Testlauf", f"Clip {idx + 1} von {len(fenster)}"], ["Länge", f"{dauer:.1f} s (Original {voll:.1f} s)"],
               ["Auflösung", f"{aufl} (Original {haupt.get('aufloesung') or 'Standard'})"],
               ["Self Refiner", "an" if refiner else "aus"],
               ["Seed", planer.director_seed(vorbereitet)]] + [
                   z for z in planer.einstellungen_tabelle(vorbereitet) if z[0] != "seed"]
    tabelle.extend([["Prompt (EN)", p["video_prompt"]], ["Deutsch", p["prompt_de"] or prompt_sprache.KEIN_DE]])
    if weg:
        tabelle.append(["Entfällt durch Kürzen", " / ".join(weg)])
    neben = steckbrief.nebenfiguren(haupt)
    if eingefuegt or neben:
        tabelle.insert(4, ["Feste Beschreibungen", "Steckbriefe, Ort" + (", Nebenfiguren: " + ", ".join(neben) if neben else "")
                           + (" – frisch eingesetzt" if eingefuegt else " – schon im Prompt")])
    TEST.clear()
    test["plan"]=plan
    test["dialog_plan"]={str(i+1):(haupt.get("dialog_plan") or {}).get(str(idx+1),[])[:p["video_prompt"].count("<d>")] for i in range(len(tf))}
    TEST.update(_zeit_ok=zeit_ok,status="wartet_auf_ok", prepared_id=vorbereitet.get("prepared_id"), tabelle=tabelle, clip=idx + 1,
                stimmstatus=drehbuch.stimmstatus(test),
                variante={"aufloesung": aufl, "self_refiner": refiner, "seed": seed, "dauer": dauer},
                prompt=p["video_prompt"], prompt_de=p["prompt_de"], warnungen=bausteine.ohne_fehlalarm(drehbuch.sprachwarnungen(haupt, p["video_prompt"]) + promptcheck.pruefen(p["video_prompt"], dauer, test["format"], planer.namen(haupt),
                                                       steckbrief.steckbriefe(haupt), **steckbrief.pruef_extras(haupt)), p["video_prompt"]),
                frames=sum(int(x.get("native_duration_frames") or x.get("duration_frames") or 0) for x in tf))
    TEST["_zeitprofil"] = lernzeit.video(dict(test,fenster=tf,frames=TEST["frames"],
                                         einstellungen=dict(planer.einstellungen_tabelle(vorbereitet)),
                                         modell=kontext.get("model_type") or test["modell"]))
    if not TEST["prepared_id"]:
        raise MaestroFehler("Maestro hat keine prepared_id für den Testlauf geliefert.")
    melden("Testlauf geprüft. Bitte Tabelle ansehen und „OK – Testclip rendern“ klicken.")


def testlauf_starten(bestaetigte_id: str = "") -> None:
    if TEST.get("status") != "wartet_auf_ok":
        raise MaestroFehler("Kein geprüfter Testlauf vorhanden.")
    if bestaetigte_id != TEST.get("prepared_id"):
        raise MaestroFehler("Der Testlauf wurde inzwischen neu geprüft. Bitte die angezeigten Einstellungen ansehen und erneut bestätigen.")
    if TEST.get("_zeit_ok"):
        kontinuitaet.pruefe_freigabe(AKTUELL,TEST["clip"],TEST["_zeit_ok"])
    schutz.maestro_pruefen(mcp(), melden, modell_warnen=False)
    ollama().entladen()
    antwort = _einreichen(TEST["prepared_id"])
    TEST.update(status="rendert", job_id=_job_id(antwort), start=time.time())
    lernzeit.start_job(TEST["job_id"], TEST.get("_zeitprofil"))
    melden(f"Testclip wird gerendert (Job {TEST['job_id']}).")
    protokoll.eintragen(AKTUELL, "test", "Testlauf gestartet", job_id=TEST["job_id"])


def testlauf_status() -> dict:
    if TEST.get("status") == "rendert" and TEST.get("job_id"):
        d = _pipeline_status(TEST["job_id"]) or mcp().aufruf("get_job", {"job_id": TEST["job_id"]}, timeout=60) or {}
        z = str(d.get("status") or "").lower()
        TEST["eta_maestro"] = d.get("rest_gesamt_sek")
        TEST["schritt"] = f"{d.get('schritt') or 0}/{d.get('schritte_gesamt') or '?'}" if d.get("schritte_gesamt") else ""
        if z in FERTIG_WOERTER:
            neu = galerie.neue_videos(CONFIG, TEST["start"])
            dauer = time.time() - TEST["start"]
            try:   # 2.4.1 Test M: Schaut niemand hin, zählt die Zeit bis zum fertigen Video und nicht bis zur nächsten Abfrage
                dauer = min(dauer, max(1.0, (galerie.ordner(CONFIG) / neu[-1]).stat().st_mtime - TEST["start"])) if neu else dauer
            except OSError:
                pass
            lernzeit.job(TEST["job_id"], True, dauer)
            TEST.update(status="fertig", video=neu[-1] if neu else "", dauer_sek=round(dauer))
            if TEST.get("frames") and not (TEST.get("variante") or {}).get("self_refiner"):
                planer.renderzeit_merken(TEST["dauer_sek"], TEST["frames"], (TEST.get("variante") or {}).get("aufloesung") or "", AKTUELL.get("modell") or "")     # Refiner-Laeufe verfaelschen die Grundschaetzung
            m = re.search(r"seed(\d+)", TEST.get("video") or "")
            AKTUELL.setdefault("testlaeufe", []).append({"clip": TEST.get("clip"), "video": TEST.get("video"), "dauer_sek": TEST["dauer_sek"],
                                                         "job_id": TEST.get("job_id"), "zeit": time.time(), **(TEST.get("variante") or {}),
                                                         "seed": int(m.group(1)) if m else None})
            protokoll.eintragen(AKTUELL, "test", f"Testlauf fertig nach {TEST['dauer_sek'] // 60} Min {TEST['dauer_sek'] % 60} s: "
                                f"{(TEST.get('variante') or {}).get('aufloesung')}, Self Refiner {'an' if (TEST.get('variante') or {}).get('self_refiner') else 'aus'}")
            if AKTUELL.get("name"):
                planer.projekt_speichern(AKTUELL)
        elif z in FEHLER_WOERTER:
            lernzeit.job(TEST["job_id"],False)
            TEST.update(status="fehler", fehler=str(d.get("fehler") or d.get("error") or z))
    aus = dict(TEST)
    profil = aus.pop("_zeitprofil",None)
    if aus.get("status")=="wartet_auf_ok" and profil:
        aus["zeitprognose"] = lernzeit.prognose(profil)
    elif aus.get("status")=="rendert":
        aus["zeitprognose"] = lernzeit.job(TEST.get("job_id"))
    aus["verlauf"] = AKTUELL.get("testlaeufe") or []
    if TEST.get("start"):
        aus["laeuft_sek"] = round((TEST.get("dauer_sek") or (time.time() - TEST["start"])))
    return aus


VERWAIST_WOERTER = ("no owned durable job receipt", "not owned by", "no owned")


def ist_verwaist(fehler) -> bool:
    """Maestro kennt den Auftrag fuer DIESEN Client nicht (z. B. nach Neuinstallation / neuem Client)."""
    return any(w in str(fehler).lower() for w in VERWAIST_WOERTER)


def fassungen(projekt: dict) -> dict:
    """{Clip-Nr: [{job_id, datei, status}]} – fertige Nachdreh-Fassungen, die noch im Ausgabeordner liegen."""
    import galerie
    ordner = galerie.ordner(CONFIG)
    aus: dict[int, list] = {}
    for v in projekt.get("nachdreh_verlauf") or []:
        if v.get("status") in ("fertig", "uebernommen") and v.get("dateien"):
            datei = v["dateien"][-1]
            if (ordner / datei).is_file():
                aus.setdefault(int(v.get("clip_index", 0)) + 1, []).append(
                    {"job_id": v.get("job_id"), "datei": datei, "status": v["status"],
                     "zeit": time.strftime("%d.%m. %H:%M", time.localtime(v.get("start") or 0)) if v.get("start") else ""})
    return aus


def _verwaist_status(projekt: dict) -> dict:
    """Status ohne Maestro: Projekt stammt aus einer frueheren Maestro-Installation bzw. einem alten Client."""
    import galerie
    import schnitt
    try:
        ausgaben = [c["video_filename"] for c in schnitt.lokale_clips(projekt, galerie.ordner(CONFIG))]
    except MaestroFehler:
        ausgaben = []
    clips = projekt.get("clips_anzeige") or []
    return {
        "status": "verwaist", "status_de": "fertig (frühere Maestro-Verbindung)", "projekt_status": "fertig",
        "verwaist": True, "phase_titel": "Aus einer früheren Maestro-Verbindung",
        "erklaerung": ("Dieses Projekt wurde mit einer früheren Maestro-Installation bzw. einem alten Client gerendert. "
                       "Die neue Verbindung darf den alten Auftrag nicht mehr abfragen oder nachdrehen. Alles andere geht "
                       "weiter über die Dateien: Clips ansehen, fertige Nachdreh-Fassungen übernehmen, neu "
                       "zusammenschneiden und exportieren."),
        "meldung_de": "", "fehler": None, "aktueller_clip": len(clips) or None, "clips_gesamt": len(clips),
        "schritt": 0, "schritte_gesamt": 0, "prozent": 100.0, "rest_clip": "", "rest_gesamt": "",
        "clips": clips, "laufzeit": "", "ausgaben": ausgaben, "fertige_clips": len(ausgaben),
        "fassungen": fassungen(projekt), "roh": {"hinweis": "kein Zugriff auf den alten Auftrag"},
    }


def _ende(projekt: dict, z: str, fertige: list) -> float:
    """Ende der Laufzeit: bei fertigen/fehlerhaften Auftraegen nicht bis jetzt weiterzaehlen (bis v1.18: '55 Std')."""
    if z not in FERTIG_WOERTER + FEHLER_WOERTER and projekt.get("status") not in ("fertig", "fehler"):
        return time.time()
    if projekt.get("job_ende"):
        return float(projekt["job_ende"])
    try:   # aeltere Projekte: Zeit der letzten Clip-Datei dieses Auftrags (nicht spaetere Exporte im selben Ordner)
        ordner = galerie.ordner(CONFIG)
        ende = max((ordner / Path(str(n)).name).stat().st_mtime for n in fertige) if fertige else time.time()
        projekt["job_ende"] = ende
        return ende
    except (OSError, ValueError):
        return time.time()


# Test V: Am 26.12.2026 blieb eine einzige Abfrage unbeantwortet (RAM zu 99 % voll). Der Ersatzweg get_job kennt Director-Aufträge
# nie, also galt der laufende Film als verwaist und „fertig“, obwohl Maestro noch fünf Clips rechnete.
AUSFALL: dict = {}
AUSFALL_GEDULD = 600   # s ohne Antwort, bevor ein junger Auftrag als verwaist gilt
HEILEN = {"zeit": 0.0}


def _jung(projekt: dict, stunden: float) -> bool:
    return 0 <= time.time() - float(projekt.get("job_start") or 0) < stunden * 3600


def _aussetzer(projekt: dict) -> bool:
    """Laufender Auftrag, der gerade nur nicht antwortet?"""
    if projekt.get("status") != "rendert" or not _jung(projekt, 24):
        return False
    if AUSFALL.get("job") != projekt["job_id"]:
        AUSFALL.update(job=projekt["job_id"], seit=time.time())
    return time.time() - AUSFALL["seit"] < AUSFALL_GEDULD


def _wieder_da(projekt: dict) -> bool:
    """Zu Unrecht verwaist? Höchstens einmal je Minute nachsehen und dann normal weitermachen."""
    if projekt.get("job_ende") or not _jung(projekt, 48) or time.time() - HEILEN["zeit"] < 60:
        return False
    HEILEN["zeit"] = time.time()
    if _pipeline_status(projekt["job_id"]) is None:
        return False
    projekt.pop("verwaist", None)
    if projekt.get("status") == "fertig":
        projekt["status"] = "rendert"   # fertig oder nicht entscheidet gleich die echte Antwort
    protokoll.eintragen(projekt, "info", "Maestro antwortet wieder, der Auftrag ist verbunden.")
    planer.projekt_speichern(projekt)
    return True


def job_status() -> dict:
    projekt = AKTUELL
    if projekt.get("kette"):
        import kette
        return kette.stand()
    if not projekt.get("job_id"):
        return {"status": "kein Job"}
    if projekt.get("verwaist") and not _wieder_da(projekt):
        return _verwaist_status(projekt)
    daten = _pipeline_status(projekt["job_id"])
    if daten is not None:
        AUSFALL.clear()
    if daten is None:  # kein Director-Pipeline -> normaler Job
        try:
            daten = mcp().aufruf("get_job", {"job_id": projekt["job_id"]}, timeout=60)
        except MaestroFehler as e:
            if not ist_verwaist(e):
                raise
            if _aussetzer(projekt):
                raise MaestroFehler("Maestro antwortet gerade nicht. Der Film rechnet weiter, der Assistent fragt gleich noch einmal.") from e
            projekt["verwaist"] = True
            if projekt.get("status") == "rendert":   # v1.28.1: neu geprueften Plan (wartet_auf_ok) nicht ueberschreiben
                projekt["status"] = "fertig"
            protokoll.eintragen(projekt, "info", "Maestro kennt den Auftrag für die neue Verbindung nicht mehr "
                                "(Neuinstallation/neuer Client). Weiter mit den Dateien im Ausgabeordner.")
            planer.projekt_speichern(projekt)
            return _verwaist_status(projekt)
    zustand = str((daten or {}).get("status") or (daten or {}).get("state") or "") if isinstance(daten, dict) else ""
    z = zustand.lower()
    if z in FERTIG_WOERTER and projekt.get("status") == "rendert":   # v1.28.1: nur ein laufender Render wird "fertig"
        projekt["status"] = "fertig"
        projekt["job_ende"] = time.time()
        dauer = time.time() - projekt.get("job_start", time.time())
        lernzeit.job(projekt["job_id"],True)
        planer.renderzeit_merken(dauer / (zeiten.refiner_faktor()[0] if projekt.get("self_refiner") else 1.0), projekt.get("frames", 0), (projekt.get("einstellungen") or {}).get("resolution") or projekt.get("aufloesung") or "",
                                  projekt.get("modell") or "")
        protokoll.eintragen(projekt, "render", f"Render fertig nach {deutsch.dauer(dauer)}", dauer_s=round(dauer),
                            frames=projekt.get("frames", 0))
        planer.projekt_speichern(projekt)
    elif z in FEHLER_WOERTER and projekt.get("status") == "rendert":   # v1.28.1
        lernzeit.job(projekt["job_id"],False)
        projekt["status"] = "fehler"
        projekt["job_ende"] = time.time()
        protokoll.eintragen(projekt, "fehler", "Render fehlgeschlagen: " + str((daten or {}).get("fehler") or (daten or {}).get("error") or z)
                            if isinstance(daten, dict) else "Render fehlgeschlagen: " + z)
        planer.projekt_speichern(projekt)
    d = daten if isinstance(daten, dict) else {}
    titel, erklaerung = deutsch.phase(d.get("phase") or (z if z in deutsch.PHASEN else ""))
    gesamt = int(d.get("clips_gesamt") or len(projekt.get("clips_anzeige") or []) or 0)
    aktuell = d.get("aktueller_clip")
    if not isinstance(aktuell, int):
        import re
        m = re.search(r"clip (\d+) of (\d+)", str(d.get("meldung") or ""), re.I)
        aktuell = int(m.group(1)) if m else None
    # Maestro meldet den Clip-Fortschritt nicht immer: fertige Clips im Ausgabeordner zaehlen
    neu = galerie.neue_videos(CONFIG, projekt.get("job_start", 0)) if projekt.get("job_start") else []
    fertige_clips = [n for n in neu if n not in (d.get("ausgaben") or [])][:gesamt] if gesamt else neu
    if not isinstance(aktuell, int) and gesamt:
        aktuell = gesamt if z in FERTIG_WOERTER else min(len(fertige_clips) + 1, gesamt)
    rest_eigen = None
    if fertige_clips and gesamt and z not in FERTIG_WOERTER:
        pro_clip = (time.time() - projekt["job_start"]) / len(fertige_clips)
        rest_eigen = pro_clip * (gesamt - len(fertige_clips))
    schritt, schritte = d.get("schritt") or 0, d.get("schritte_gesamt") or 0
    if z in FERTIG_WOERTER:
        prozent = 100.0
    elif gesamt and isinstance(aktuell, int) and aktuell >= 1:
        anteil = (schritt / schritte) if schritte else 0
        prozent = round(100 * ((aktuell - 1) + anteil) / gesamt, 1)
    else:
        prozent = None
    return {
        "status": zustand or "unbekannt", "status_de": deutsch.status(zustand),
        "projekt_status": projekt.get("status"),
        "phase_titel": titel, "erklaerung": erklaerung,
        "meldung_de": deutsch.meldung(d.get("meldung")), "meldung_original": d.get("meldung"),
        "fehler": d.get("fehler"),
        "aktueller_clip": aktuell, "clips_gesamt": gesamt,
        "schritt": schritt, "schritte_gesamt": schritte, "prozent": prozent,
        "vergangen_sek": max(0,time.time() - (projekt.get("job_start") or time.time())),
        "rest_sek": d.get("rest_gesamt_sek") or rest_eigen,
        "rest_clip": deutsch.dauer(d.get("rest_clip_sek")),
        "rest_gesamt": deutsch.dauer(d.get("rest_gesamt_sek")) or deutsch.dauer(rest_eigen),
        "zeitprognose": lernzeit.job(projekt["job_id"]) if projekt.get("status")=="rendert" else {},
        "eta_sicherheit": d.get("eta_sicherheit"),
        "clips": projekt.get("clips_anzeige") or [],
        "laufzeit": deutsch.dauer(_ende(projekt, z, [n for n in (d.get("ausgaben") or fertige_clips) if "multiclip" not in str(n)])
                                  - projekt.get("job_start", time.time())),
        "ausgaben": d.get("ausgaben") or fertige_clips,
        "fertige_clips": len(fertige_clips),
        "fassungen": fassungen(projekt),
        "roh": daten,
    }


def dateien_auflisten() -> dict:
    wurzel = Path(CONFIG["medien_ordner"])
    audio, bilder = [], []
    if wurzel.exists():
        for p in sorted(wurzel.rglob("*")):
            if len(audio) + len(bilder) > 2000:
                break
            if "_papierkorb" in p.parts:
                continue
            if p.suffix.lower() in planer.AUDIO_ENDUNGEN:
                audio.append(str(p))
            elif p.suffix.lower() in planer.BILD_ENDUNGEN:
                bilder.append(str(p))
    import bildgruppen
    return {"ordner": str(wurzel), "vorhanden": wurzel.exists(), "audio": audio, "bilder": bilder,
            "gruppen": bildgruppen.medien(wurzel, bilder)}


def verbinden() -> dict:
    m = mcp()
    m.stoppen()
    info = m.starten()
    status = m.aufruf("get_status")
    defaults = m.aufruf("get_creation_defaults")
    return {"server": info.get("serverInfo"), "status": status, "defaults": defaults,
            "ollama": ollama().erreichbar()}


# ------------------------------------------------------------ HTTP
