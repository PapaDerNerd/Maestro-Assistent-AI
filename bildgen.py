"""Bilder mit Maestro erzeugen (v1.29.0): Referenzbild fuer feste Gegenstaende/Nebenfiguren (image.generate) oder
Gegenstand ins Ortsbild einsetzen (image.edit). Laeuft ueber Agent Access wie das Rendern:
get_creation_context -> prepare_authored_generation -> submit_authored_generation -> get_job.

Teil des Maestro Assistenten."""
from __future__ import annotations

import lernzeit

import re
import shutil
import threading
import time
from pathlib import Path

import planer
from mcp_client import MaestroFehler

ZUSTAND: dict = {"laeuft": False, "art": "", "status": "", "meldung": "", "fehler": "", "datei": "", "ziel": "", "job_id": ""}
_SPERRE = threading.Lock()


def _ergebnis_finden(d: dict, ausgabe: Path) -> Path | None:
    namen = [str(f) for f in (d.get("output_files") or [])]
    erg = d.get("result") if isinstance(d.get("result"), dict) else {}
    for k in ("filename", "path", "output_path", "image_path"):
        if erg.get(k):
            namen.append(str(erg[k]))
    for n in namen:
        p = Path(n)
        if p.is_file():
            return p
    for n in namen:   # nur Dateiname -> im Maestro-Ausgabeordner suchen
        kurz = re.split(r"[\\/]", n)[-1]
        if kurz and ausgabe.is_dir():
            for p in ausgabe.rglob(kurz):
                if p.is_file():
                    return p
    return None


def ziel_ordner(projekt: dict, medien: str) -> Path:
    """Neben die Projektbilder (Ordner des ersten Bildes), sonst Medienordner/Bilder."""
    for b in projekt.get("bilder") or []:
        p = Path(str(b.get("pfad") or ""))
        if p.parent.is_dir():
            return p.parent
    return Path(medien) / "Bilder"


def freier_name(ordner: Path, name: str, endung: str) -> Path:
    basis = planer.sicherer_name(name) or "bild"
    p = ordner / f"{basis}{endung}"
    n = 2
    while p.exists():
        p = ordner / f"{basis}_{n}{endung}"
        n += 1
    return p


def _lauf(mcp, art: str, prompt: str, quelle: str, ziel: Path, ausgabe: Path, melden, modell: str = "") -> None:
    try:
        refs = []
        if quelle:
            ref = planer.hochladen(mcp, Path(quelle), melden)
            refs.append({"id": "quelle", "type": "image", "role": "the source image to edit", "image_intent": "identity",
                         "label": Path(quelle).stem, "asset": ref})
        workflow = "image.edit" if quelle else "image.generate"
        import werkstatt
        format_wie_quelle = werkstatt.zielaufloesung(werkstatt.bildgroesse(Path(quelle))) if quelle else None
        ZUSTAND.update(status="kontext", meldung=f"Maestro bereitet das Bildmodell vor: {modell}" if modell else "Maestro wählt das Bildmodell …")
        try:
            kontext = mcp.aufruf("get_creation_context", {"body": {"workflow": workflow, "brief": prompt, "references": refs,
                                                                        **({"params": planer.bildvorlagen(modell=modell)} if refs else {}),
                                                                        **({"model_type": modell} if modell else {}),
                                                                        **({"resolution": format_wie_quelle} if format_wie_quelle else {})}})
        except MaestroFehler as e:
            if modell:
                raise werkstatt.modell_fehler(modell, e) from e
            raise MaestroFehler((f"Maestro kann gerade keine Bilder bearbeiten (ist ein Bildmodell wie FLUX.2 Klein in Maestro installiert?): {str(e)[:300]}"
                                 if quelle else
                                 f"Maestro kann gerade keine Bilder erzeugen (ist ein Bildmodell wie FLUX.2 Klein in Maestro installiert?): {str(e)[:300]}")) from e
        ZUSTAND.update(status="pruefen", meldung="Maestro prüft den Auftrag …")
        vorbereitet = mcp.aufruf("prepare_authored_generation", {
            "context_id": kontext["context_id"], "plan": {"context_id": kontext["context_id"], "prompt": prompt},
            "request_id": planer.neue_request_id("bild-prepare")})
        pid = (vorbereitet or {}).get("prepared_id")
        if not pid:
            raise MaestroFehler("Maestro hat keine prepared_id geliefert.")
        antwort = mcp.aufruf("submit_authored_generation", {"prepared_id": pid, "request_id": planer.neue_request_id("bild")})
        job = (antwort or {}).get("job_id") or ((antwort or {}).get("result") or {}).get("job_id")
        if not job:
            raise MaestroFehler("Maestro hat das Bild nicht gestartet.")
        lernzeit.start_job(job,lernzeit.bildprofil(workflow,kontext,vorbereitet,dict(references=refs)))
        ZUSTAND.update(status="rendert", meldung="Bild wird erzeugt …", job_id=job)
        ende = time.time() + 1800
        while time.time() < ende:
            time.sleep(3)
            d = mcp.aufruf("get_job", {"job_id": job}, timeout=60) or {}
            st = str(d.get("status") or "").lower()
            if d.get("progress") is not None:
                ZUSTAND["meldung"] = f"Bild wird erzeugt … {d.get('progress')}"
            if st in ("completed", "done", "finished", "succeeded"):
                datei = _ergebnis_finden(d, ausgabe)
                if not datei:
                    raise MaestroFehler("Bild fertig, aber die Datei wurde im Maestro-Ausgabeordner nicht gefunden.")
                ziel.parent.mkdir(parents=True, exist_ok=True)
                ziel = freier_name(ziel.parent, ziel.stem, datei.suffix or ".png")
                shutil.copy2(datei, ziel)
                ZUSTAND.update(status="fertig", meldung=f"Fertig: {ziel.name}", datei=str(ziel))
                return
            if st in ("failed", "error", "cancelled", "canceled"):
                raise MaestroFehler("Maestro: " + str(d.get("error") or d.get("message") or st)[:300])
        raise MaestroFehler("Das Bild hat zu lange gedauert (30 Minuten).")
    except Exception as e:   # Thread: Fehler sichtbar machen, nicht verschlucken
        ZUSTAND.update(status="fehler", fehler=str(e)[:600], meldung="")
    finally:
        lernzeit.job(ZUSTAND.get("job_id"),ZUSTAND.get("status")=="fertig")
        ZUSTAND["laeuft"] = False


def starten(mcp, art: str, prompt: str, quelle: str, ziel: Path, ausgabe: Path, melden=print, name: str = "", modell: str = "") -> bool:
    with _SPERRE:
        if ZUSTAND["laeuft"]:
            return False
        ZUSTAND.update(laeuft=True, art=art, status="start", meldung="Starte …", fehler="", datei="", ziel=str(ziel), job_id="",
                       name=name, quelle=quelle)
    threading.Thread(target=_lauf, args=(mcp, art, prompt, quelle, ziel, ausgabe, melden, modell), daemon=True).start()
    return True


def ortsbild_prompt(g: dict, ort_text: str = "") -> str:
    """Prompt fuer image.edit: Gegenstand an seiner festen Stelle ins Ortsbild setzen, sonst nichts aendern."""
    import steckbrief as sb
    haltung = g.get("haltung") or sb.HALTUNG_STANDARD.get(sb.ding_hauptwort(g), "")
    lage = g.get("lage") or "in a fitting, clearly visible place"
    # v1.29.1: Maestros Bildmodelle nutzen das Bild als Referenz, nicht als Vorlage zum Uebermalen – "Edit this photo:
    # add …" ergab eine ganz neue Tagesszene. Besser: das Zielbild komplett beschreiben (Ort-Steckbrief + Gegenstand).
    ort = re.sub(r"[.]+\s+", "; ", (ort_text or "").rstrip(". "))
    return ("The exact same photo as the reference image, unchanged" + (f": {ort}" if ort else "")
            + f". Only one addition: {('a ' + sb._kern(g['aussehen']))}"
            + (f", {haltung}" if haltung else "")
            + f", which {lage if re.match(r'(?:stands?|is|sits?|hangs?|lies)', lage) else 'stands ' + lage}"
            + ". Same camera angle, same framing, same lighting and time of day, no people added, no text.")
