"""Clip nahtlos an den vorigen anschließen: Das letzte Bild des vorigen Clips wird das exakte erste Bild.

Läuft über Maestros Workflow „video.frames“ (H3 mit Startbild) statt über Referenzbilder. Bestätigt am 23.12.2026 mit
dem Batman-Testfilm (Seed 344724248): Ersatzhand, Bildseiten und Teile am Boden blieben erhalten.
Gerendert wird erst nach Freigabe. Die fertige Fassung liegt im Nachdreh-Verlauf und ersetzt den Clip erst auf Wunsch.
Maestros Nachdreh-Budget (3 je Clip) wird nicht verbraucht."""
from __future__ import annotations

import base64
import math
import re
import subprocess
import time
from pathlib import Path

import handlung
import planer
import steckbrief
import stil
from mcp_client import MaestroFehler

ANKER = "For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced."
# Start- und Endbild (FL2VA im Leitfaden von MiniMax)
ANKER_ENDE = ("How the reference pictures align with the target video — Picture 1 (from Shot 1) aligns with the 0.00-second mark of the "
              "target video; Picture 2 (from Shot {}) aligns with the {:.2f}-second mark of the target video.")
FPS, MIN_BILDER, SCHRITT, MAX_BILDER = 24, 124, 17, 345   # H3 rendert nur 124 + 17k Bilder
MAX_WOERTER = 340   # rund 480 Text-Token, mehr verarbeitet H3 im Startbild-Modus nicht
KAMERA = (("The view pulls back smoothly to a wide shot", "The camera pulls out with large amplitude at slow speed to a wide shot"),
          ("The view moves smoothly closer", "The camera pushes in with small amplitude at slow speed"),
          ("The view tilts smoothly upward", "The camera tilts up at slow speed"),
          ("The view tilts smoothly downward", "The camera tilts down at slow speed"))
# Ausschnitt und Staffelung gibt das Startbild vor
WEG = re.compile(r"(?:The very first frame already shows|Stagger the characters in depth|Use the empty |Static locked-off camera|"
                 r"(?:Wide|Medium|Close)[\w -]* framing)[^.]*\.\s*")


def bilder(dauer: float) -> int:
    k = max(0, math.ceil((round(dauer * FPS) - MIN_BILDER) / SCHRITT))
    return MIN_BILDER + k * SCHRITT


def letztes_bild(ffmpeg: str, clip: dict, ziel: Path) -> Path:
    """Letztes im Film sichtbares Bild. Ist die Datei länger als ihr Platz im Film, zählt der Platz."""
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.unlink(missing_ok=True)
    dauer = clip.get("dauer")
    if dauer:
        ab = max(0.0, dauer - 1)
        vor = ["-ss", f"{ab:.3f}", "-t", f"{dauer - ab - .25 / FPS:.3f}"]
    else:
        vor = ["-sseof", "-1"]
    r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-y", *vor, "-i", str(clip["datei"]), "-update", "1", str(ziel)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    if r.returncode or not ziel.is_file():
        raise MaestroFehler(handlung.msg("Das letzte Bild des vorigen Clips ließ sich nicht lesen.",
                                         "Could not read the last frame of the previous clip."))
    return ziel


def erstes_bild(ffmpeg: str, clip: dict, ziel: Path) -> Path:
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.unlink(missing_ok=True)
    r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-y", "-i", str(clip["datei"]), "-frames:v", "1", str(ziel)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    if r.returncode or not ziel.is_file():
        raise MaestroFehler(handlung.msg("Das erste Bild des Clips ließ sich nicht lesen.", "Could not read the first frame of the clip."))
    return ziel


def _feld(prompt: str, marke: str) -> str:
    m = re.search(re.escape(marke) + r"\s*(.*?)\.\s", prompt)
    return m[1].strip() if m else ""


def startbild_prompt(projekt: dict, ci: int) -> str:
    """Den fertigen Clip-Prompt in MiniMax' Format für ein Startbild umschreiben. Dialog und Handlung bleiben wörtlich."""
    prompt = steckbrief.alles_einfuegen(projekt["prompts"][ci]["video_prompt"], projekt)
    aussehen = steckbrief.steckbriefe(projekt)
    neben, stimmen = _feld(prompt, steckbrief.MARKE_NEBEN), _feld(prompt, steckbrief.MARKE_STIMMEN)
    look = _feld(prompt, stil.MARKE_STIL)
    text = steckbrief._alten_satz_weg(prompt)
    text = re.sub(r"^\s*\[Shot 1\]\s*(?:At 00:00\.000,)?\s*", "", text)
    geraeusch = re.search(r"\s*Soundscape:\s*([^;]*?);?\s*no music\.", text)
    text = re.sub(r"\s*Soundscape:.*?no music\.(?:\s*Only the tagged lines[^.]*\.)?", "", text)
    text = WEG.sub("", text)
    # Ohne ausdrückliches Ende wanderte ein stehender Gast mit nach oben (Batman-Test, 23.12.2026)
    for n in steckbrief.nebenfiguren(projekt):
        if (m := re.search(rf"(?<![\w-]){re.escape(n)} stands ([^.]+)\.", text)) and "Final state:" in text:
            text = text.replace("Final state:", f"{n} stays {m[1]} until the last frame. Final state:", 1)
    text = re.sub(r"At \d\d:\d\d\.\d{3}, without a cut,\s*(\w)", lambda m: m[1].upper(), text)   # Zeitmarken stehen hier nur für Schnitte
    text = re.sub(r" in the voice referenced from <Audio \d+>", "", text)
    text = re.sub(r"<Subject \d+>\s*", "", text)
    for alt, neu in KAMERA:
        text = text.replace(alt, neu)
    vorher = steckbrief._alten_satz_weg(steckbrief._start_weg(projekt["prompts"][ci - 1]["video_prompt"])) if ci else ""
    alle = [n for n in planer.namen(projekt) if steckbrief._kommt_vor(n, text)]
    figuren = [n for n in alle if not vorher or steckbrief._kommt_vor(n, vorher)]
    spaeter = [f"{n} = {aussehen[n]}" for n in alle if n not in figuren and aussehen.get(n)]   # im Startbild noch nicht zu sehen
    # Name und die auffälligsten Merkmale, den Rest zeigt das Startbild
    wer = "; ".join(f"{n} is the {', '.join(t.strip() for t in re.split(r'[,;]', aussehen[n])[:3])}" if aussehen.get(n) else n
                    for n in figuren)
    kopf = [look[:1].upper() + look[1:] + "." if look else "",
            "The scene continues from <Picture 1>, preserving every character, their clothing, their positions, the props and the location."]
    if wer:
        kopf.append(f"In <Picture 1>, {wer}.")
    if neben:
        spaeter += [t for t in neben.split("; ") if not t.startswith("only ")]
    if spaeter:
        kopf.append(f"Appearing later: {'; '.join(spaeter)}.")
    if stimmen:
        kopf.append(f"{steckbrief.MARKE_STIMMEN.split(' (')[0]}: {stimmen}.")
    # Ohne diese Sätze sprach die Figur, die sich zuerst bewegt, den ersten Satz der anderen mit (Batman-Test, 23.12.2026)
    erster = re.search(r"([^\s.,;]+(?: [^\s.,;]+)?) \(S\d+\) [^<]*<d>", text)
    if erster:
        sprecher = next((n for n in sorted(alle + list(steckbrief.nebenfiguren(projekt)), key=len, reverse=True)
                         if erster[1].lower().endswith(n.lower())), "")
        if sprecher:
            stumm = [n for n in alle if n != sprecher]
            kopf.append(f"{sprecher} speaks the first words of the clip."
                        + (f" Until then {' and '.join(stumm)} {'acts' if len(stumm) == 1 else 'act'} silently with a closed mouth." if stumm else ""))
        kopf.append("Every tagged line is spoken exactly once, only by its named speaker, and nothing else is spoken.")
    koerper = " ".join(t for t in kopf if t) + " " + text.strip()
    if "[Shot 2]" not in koerper:
        koerper += " The whole clip is one continuous shot."
    ton = (geraeusch[1].strip(" .") if geraeusch else "") or "Subtle natural ambience of the location"
    return (f"{ANKER}\n\nintegrated_multimodal_description: [Shot 1] {re.sub(r'  +', ' ', koerper).strip()}\n\n"
            f"overall_soundscape: {ton}.\n\nnon_diegetic_music: N/A")


def endbild_prompt(projekt: dict, ci: int, n: int) -> str:
    """Wie startbild_prompt, der Clip landet aber genau auf einem zweiten Bild. So passt der folgende Clip weiter."""
    t = startbild_prompt(projekt, ci)
    shots = [int(x) for x in re.findall(r"\[Shot (\d+)\]", t.removeprefix(ANKER))]
    t = t.replace(ANKER, ANKER_ENDE.format(max(shots or [1]), n / FPS), 1)
    t = t.replace("The scene continues from <Picture 1>, preserving", "The scene starts exactly on <Picture 1>, preserving", 1)
    return t.replace("\n\noverall_soundscape:", " The movement settles gradually and the clip ends exactly on <Picture 2>.\n\noverall_soundscape:", 1)


def alle_namen(projekt: dict, prompt: str = "") -> list[str]:
    """Wie bei der Prüfung vor der Freigabe: Besetzung, Nebenfiguren und Sprecher. Namen gelten nie als deutsche Wörter."""
    return (planer.namen(projekt) + list(steckbrief.nebenfiguren(projekt))
            + re.findall(r"([\w'-]+)\s+\(S\d+\)\s+(?:says|exclaims|whispers)", prompt))


def pruefe_prompt(projekt: dict, ci: int, prompt: str) -> str:
    """Der Text ist frei bearbeitbar. Startbild-Zeile und Dialog müssen erhalten bleiben."""
    import prompt_sprache
    prompt = (prompt or "").replace("\r\n", "\n").strip()
    if not prompt.startswith((ANKER, ANKER_ENDE.split("{}")[0])) or "integrated_multimodal_description:" not in prompt:
        raise ValueError(handlung.msg("Die erste Zeile mit <Picture 1> und die Feldnamen müssen stehen bleiben.",
                                      "Keep the first line with <Picture 1> and the field names."))
    soll = re.findall(r"<d>.*?</d>", projekt["prompts"][ci]["video_prompt"], re.S)
    if re.findall(r"<d>.*?</d>", prompt, re.S) != soll:
        raise ValueError(handlung.msg("Der gesprochene Text muss unverändert bleiben.", "Keep the spoken lines unchanged."))
    namen = alle_namen(projekt, prompt)
    if prompt_sprache.deutsch(re.sub(r"<d>.*?</d>", ". ", prompt, flags=re.S), namen):
        raise ValueError(prompt_sprache.fehler_text(prompt, namen, ci + 1))
    return prompt


def moeglich(projekt: dict, ci: int, erster: bool = False) -> None:
    if projekt.get("art") != "kurzfilm":
        raise ValueError(handlung.msg("Nahtlos anschließen geht nur bei Kurzfilmen, denn der Song steuert hier keine Lippen.",
                                      "Seamless clips work for short films only, because a song cannot drive the lips here."))
    if not projekt.get("job_id"):
        raise ValueError(handlung.msg("Dieses Projekt wurde noch nicht gerendert.", "This project has not been rendered yet."))
    if not (0 if erster else 1) <= ci < len(projekt.get("prompts") or []):
        raise ValueError(handlung.msg("Dieser Clip hat keinen Vorgänger.", "This clip has no previous clip."))
    if (projekt.get("nachdreh") or {}).get("status") == "rendert" or projekt.get("_reihe"):
        raise ValueError(handlung.msg("Es läuft schon ein Nachdreh.", "A retake is already running."))


def vorschlag(projekt: dict, ci: int, clips: list[dict], ffmpeg: str, dauer: float) -> dict:
    moeglich(projekt, ci)
    n = bilder(dauer)
    if n > MAX_BILDER:
        raise ValueError(handlung.msg("Der Clip ist zu lang für ein Startbild (höchstens 14 Sekunden).",
                                      "The clip is too long for a start image (14 seconds at most)."))
    vor = next(c for c in clips if c["nr"] == ci)
    bild = letztes_bild(ffmpeg, vor, planer.PROJEKTE / planer.sicherer_name(projekt["name"]) / f"startbild_clip{ci + 1}.png")
    prompt = startbild_prompt(projekt, ci)
    projekt["_nahtlos"] = dict(clip_index=ci, bild=str(bild), bilder=n, vor=Path(vor["datei"]).name,
                               alt=next((Path(c["datei"]).name for c in clips if c["nr"] == ci + 1), ""))
    ohne_probe = [b["label"] for b in projekt.get("bilder") or [] if b.get("stimme") and f"{b.get('label')} (S" in prompt]
    return dict(clip=ci + 1, prompt=prompt, bild="data:image/png;base64," + base64.b64encode(bild.read_bytes()).decode(),
                sekunden=round(n / FPS, 1), stimmproben=ohne_probe, lang=len(prompt.split()) > MAX_WOERTER)


def modell_fuer(mcp, projekt: dict) -> str:
    """Installiertes Modell für Startbilder, passend zum Modell des Films. Leer, wenn keines da ist."""
    modell = str((projekt.get("einstellungen") or {}).get("model_type") or projekt.get("modell") or "")
    frei = {m.get("model_type") for m in (mcp.aufruf("get_creation_defaults", timeout=60) or {}).get("models") or []
            if m.get("is_downloaded") and "video.frames" in (m.get("workflows") or [])}
    # Das Gegenstück zum Referenzmodell nutzt bei H3 Fused dieselbe Datei. Test Z9: Fehlt es (Pika Flex), geht H3 Fused.
    return next((m for m in (modell.replace("_ref2va", "", 1), modell, *(("minimax_h3_fused_turbo",) if "_h3" in modell else ())) if m and m in frei), "")


def zerlegt(kontext: dict, anzahl: int) -> str:
    """Grund, wenn Maestro den Clip trotz Fensterlänge in Abschnitte teilt (zu wenig Grafikspeicher für diese Länge), sonst leer."""
    zeit = kontext.get("timeline") if isinstance(kontext, dict) and isinstance(kontext.get("timeline"), dict) else {}
    fenster = zeit.get("window_count")
    if not isinstance(fenster, int) or fenster < 2:
        return ""
    grenze = zeit.get("window_frames")
    s = f"{anzahl / FPS:.1f}"
    bis = f"{grenze / FPS:.1f}" if isinstance(grenze, int) else ""
    return handlung.msg(f"{s} s sind für einen nahtlosen Clip auf dieser Grafikkarte und in dieser Auflösung zu lang"
                        + (f", Maestro schafft hier {bis} s am Stück" if bis else "") + ". Bitte in Schritt 2 bei „Clip-Länge“ „Passend zum Dialog“ "
                        "oder eine kleinere Auflösung wählen und neu planen, oder „Wie bisher“ rendern.",
                        f"{s} s is too long for a seamless clip on this graphics card at this resolution"
                        + (f"; Maestro manages {bis} s in one piece here" if bis else "") + ". Choose “Match the dialogue” for the clip length "
                        "in step 2 or a smaller resolution and plan again, or render “As before”.")


def laenge_pruefen(mcp, projekt: dict, anzahl: int) -> str:
    """Vor dem ersten Clip fragen, ob Maestro diese Länge am Stück schafft. Rendert nichts. Fragen ohne Antwort halten nichts auf."""
    body = {"workflow": "video.frames", "brief": "Length check", "duration_seconds": anzahl / FPS, "params": {"sliding_window_size": anzahl}}
    if modell := modell_fuer(mcp, projekt):
        body["model_type"] = modell
    aufl = str((projekt.get("einstellungen") or {}).get("resolution") or "")
    if re.fullmatch(r"\d{3,4}x\d{3,4}", aufl):
        body["resolution"] = aufl
    try:
        return zerlegt(mcp.aufruf("get_creation_context", {"body": body}, timeout=120), anzahl)
    except MaestroFehler:
        return ""


def vorbereiten(mcp, projekt: dict, prompt: str, melden=print) -> dict:
    n = projekt.get("_nahtlos")
    if not n:
        raise ValueError(handlung.msg("Bitte den Clip zuerst auswählen.", "Please choose the clip first."))
    moeglich(projekt, n["clip_index"], bool(n.get("ende")))
    prompt = pruefe_prompt(projekt, n["clip_index"], prompt)
    e = projekt.get("einstellungen") or {}
    # 2 = ein Prompt mit Absätzen. Ohne diese Angabe rendert Maestro nur die erste Zeile, also ohne jede Handlung
    # (Testclip vom 23.12.2026, Seed 940076495). Maestros eigene Oberfläche setzt den Wert selbst.
    body = {"workflow": "video.frames", "brief": prompt, "duration_seconds": n["bilder"] / FPS,
            # 2.4.1: Ohne die Fensterlänge zerlegt Maestro Clips über 10,1 s in zwei Abschnitte und lehnt den Plan ab
            "params": {"multi_prompts_gen_type": 2, "sliding_window_size": n["bilder"]},
            "references": [{"id": "startbild", "type": "image", "role": "first frame",
                            "asset": planer.hochladen(mcp, Path(n["bild"]), melden)}]}
    if n.get("ende"):   # Maestro nimmt das erste Bild als Start und das letzte als Ende
        body["references"].append({"id": "endbild", "type": "image", "role": "last frame", "asset": planer.hochladen(mcp, Path(n["ende"]), melden)})
    if modell := modell_fuer(mcp, projekt):
        body["model_type"] = modell
    if re.fullmatch(r"\d{3,4}x\d{3,4}", str(e.get("resolution") or "")):
        body["resolution"] = e["resolution"]
    kontext = mcp.aufruf("get_creation_context", {"body": body}, timeout=120)
    if not isinstance(kontext, dict) or not kontext.get("context_id"):
        raise MaestroFehler("Unerwartete Antwort von Maestro: " + str(kontext)[:400])
    if grund := zerlegt(kontext, n["bilder"]):
        raise MaestroFehler(grund)
    fertig = mcp.aufruf("prepare_authored_generation", {
        "context_id": kontext["context_id"], "plan": {"context_id": kontext["context_id"], "prompt": prompt},
        "request_id": planer.neue_request_id("nahtlos-prepare")}, timeout=120)
    if not (fertig or {}).get("prepared_id"):
        raise MaestroFehler("Maestro hat keine prepared_id geliefert.")
    werte = planer._flach(fertig)
    art = [str(v) for k, v in werte.items() if k.rsplit(".", 1)[-1] == "multi_prompts_gen_type" and v is not None]
    text = [str(v) for k, v in werte.items() if k.rsplit(".", 1)[-1] == "prompt" and v]
    if set(art) - {"2"} or any(t.startswith(prompt.split("\n")[0]) and len(t) < len(prompt) * .6 for t in text):
        raise MaestroFehler(handlung.msg("Maestro würde den Prompt nicht vollständig übernehmen. Es wurde nichts gerendert.",
                                         "Maestro would not use the complete prompt. Nothing was rendered."))
    n.update(prepared_id=fertig["prepared_id"], prompt=prompt)
    # Zeilentitel übersetzt die Oberfläche
    return dict(prepared_id=fertig["prepared_id"], modell=kontext.get("model_type") or "",
                tabelle=[["Clip", str(n["clip_index"] + 1)], ["Startbild", n["vor"]]] + planer.einstellungen_tabelle(fertig))


def starten(mcp, projekt: dict, bestaetigt: str, entladen) -> dict:
    import schutz
    import werkstatt
    n = projekt.get("_nahtlos") or {}
    if not bestaetigt or bestaetigt != n.get("prepared_id"):
        raise ValueError(handlung.msg("Freigabe veraltet. Bitte erneut prüfen lassen.", "Approval expired. Please check again."))
    moeglich(projekt, n["clip_index"], bool(n.get("ende")))
    lage = schutz.maestro_lage(mcp)
    if lage["auftraege"] or lage["belegt"]:
        raise ValueError(handlung.msg("Maestro arbeitet gerade. Bitte warten, bis der laufende Auftrag fertig ist.",
                                      "Maestro is busy. Please wait until the current job has finished."))
    try:
        entladen()
    except Exception:
        pass
    job = werkstatt._job_id(mcp.aufruf("submit_authored_generation", {
        "prepared_id": n["prepared_id"], "request_id": f"submit-{n['prepared_id']}"}, timeout=120))
    if not job:
        raise MaestroFehler("Maestro hat keine Job-ID geliefert.")
    projekt["nachdreh"] = dict(job_id=job, clip_index=n["clip_index"], art="startbild", status="rendert", start=time.time(),
                               problem="Nahtlos an den vorigen Clip angeschlossen", prompt=n["prompt"],
                               vorher_datei=n.get("alt") or "", anschluss_an=n["vor"])
    projekt.setdefault("nachdreh_verlauf", []).append(dict(projekt["nachdreh"]))
    projekt.pop("_nahtlos", None)
    return projekt["nachdreh"]
