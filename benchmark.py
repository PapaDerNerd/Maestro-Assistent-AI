"""Benchmark mit Bericht (seit v1.19.0).

Misst auf dem eigenen Rechner, was die Zeitschaetzungen bestimmt:
  A  ein 10-s-Clip mit H3 Fused 4-Step in 960x544, ohne Self Refiner
  B  derselbe Clip mit Self Refiner
  C  FlashVSR 2x auf 1080p fuer das Video aus A (ein Abschnitt)
  D  ffmpeg-Export 1080p mit Lautheit -14 LUFS

Gerendert wird wie beim Testlauf erst nach ausdruecklichem OK (prepare -> Tabelle -> OK -> submit).
Seit v1.19.3 fliessen die Benchmark-Clips NICHT mehr in die Renderzeit-Statistik der Musikvideos (der schlichte
Studio-Clip rendert schneller als echte Szenen); genutzt werden nur das Verhaeltnis B/A als Self-Refiner-Aufschlag
und die FlashVSR-Zeit. Daraus entsteht ein kurzer
Bericht zum Kopieren: Hardware und Zeiten, ohne Pfade, Namen oder Projektinhalte.
"""
from __future__ import annotations

import datenordner
import json
import platform
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import aufloesung
import export
import galerie
import planer
import planung
import render
import schutz
import zeiten
from mcp_client import MaestroFehler
from zustand import CONFIG, VERSION, mcp, melden, ollama

DATEI = datenordner.ORDNER / "daten" / "benchmark.json"
MODELL = "minimax_h3_ref2va_fused_turbo"     # H3 Fused 4-Step (Standard des Assistenten)
AUFLOESUNG = "960x544"
DAUER = 10.0
PROMPT = ("[Shot 1] Medium shot of {name} standing in a bright, simple studio with a plain light-grey wall, "
          "smiling and slowly turning the head from left to right while softly nodding to a calm beat; the camera "
          "slowly pushes in. Soft even daylight, natural colours. Final state: {name} stands in the studio facing "
          "the camera, smiling.")
BRIEFING = "Benchmark: one person in a simple bright studio, calm natural movement, no other people."

BENCH: dict = {}    # Zustand des laufenden/letzten Benchmarks


# --------------------------------------------------------------------------- Hardware
def _befehl(args: list[str], timeout: float = 8) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return (r.stdout or "").strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _ram_gb() -> float:
    try:   # Windows
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return round(m.ullTotalPhys / 1024 ** 3, 1)
    except Exception:
        pass
    try:   # Linux (Tests)
        for z in Path("/proc/meminfo").read_text().splitlines():
            if z.startswith("MemTotal:"):
                return round(int(z.split()[1]) / 1024 ** 2, 1)
    except OSError:
        pass
    return float(CONFIG.get("ram_gb") or 0)


def maestro_version() -> str:
    """Steht in Maestro.git\\VERSION (eine Ebene ueber dem App-Ordner)."""
    try:
        return (Path(CONFIG.get("maestro_app_ordner", "")).parent / "VERSION").read_text(encoding="utf-8").strip()[:20]
    except OSError:
        return "unbekannt"


def hardware() -> dict:
    gpu = _befehl(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
    g = [x.strip() for x in gpu.splitlines()[0].split(",")] if gpu else []
    cpu = _befehl(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]) or platform.processor()
    return {"gpu": g[0] if g else "unbekannt", "vram_gb": round(float(g[1]) / 1024, 1) if len(g) > 1 and g[1].replace(".", "").isdigit()
            else float(CONFIG.get("vram_gb") or 0), "treiber": g[2] if len(g) > 2 else "",
            "cpu": " ".join(cpu.split())[:80] or "unbekannt", "ram_gb": _ram_gb(),
            "system": f"{platform.system()} {platform.release()}", "maestro": maestro_version(), "assistent": VERSION}


# --------------------------------------------------------------------------- Ablauf
def _referenz(pfad: str = "") -> dict:
    """Referenzbild: gewaehltes Bild, sonst das erste Bild aus dem Medienordner (bevorzugt mit 'charakter' im Pfad)."""
    if pfad and Path(pfad).is_file():
        p = Path(pfad)
    else:
        bilder = render.dateien_auflisten().get("bilder") or []
        bilder.sort(key=lambda b: (0 if "charakter" in b.lower() else 1, b.lower()))
        if not bilder:
            raise MaestroFehler("Für den Benchmark wird ein Bild einer Person gebraucht – im Medienordner ist keins.")
        p = Path(bilder[0])
    return {"pfad": str(p), "label": "Benchmark Person", "rolle": "character"}


def _vorbereiten(bild: dict, refiner: bool) -> dict:
    test = {"art": "kurzfilm", "briefing": BRIEFING, "szenen": "", "bilder": [bild], "modell": MODELL,
            "aufloesung": AUFLOESUNG, "dauer": DAUER, "format": "16:9", "self_refiner": refiner}
    kontext = planung.kontext_holen(test)
    fenster = planer.fenster_aus_kontext(kontext)
    prompt = {"video_prompt": PROMPT.format(name=bild["label"])}
    plan = planer.plan_bauen(kontext, fenster, [prompt] * len(fenster))
    v = mcp().aufruf("prepare_authored_generation", {"context_id": kontext["context_id"], "plan": plan,
                                                     "request_id": planer.neue_request_id("bench-prepare")})
    if not v.get("prepared_id"):
        raise MaestroFehler("Maestro hat keine prepared_id für den Benchmark geliefert.")
    frames = sum(int(f.get("native_duration_frames") or f.get("duration_frames") or 0) for f in fenster)
    return {"prepared_id": v["prepared_id"], "tabelle": planer.einstellungen_tabelle(v), "frames": frames,
            "fenster": len(fenster), "zeit": time.time()}


def pruefen(bild_pfad: str = "") -> None:
    """Beide Render-Varianten bei Maestro vorbereiten (rendert nichts) und die Tabelle fuer die Freigabe bauen."""
    schutz.maestro_pruefen(mcp(), melden, modell_warnen=False)
    bild = _referenz(bild_pfad)
    melden("Benchmark: Maestro bereitet Clip A (ohne Self Refiner) vor …")
    a = _vorbereiten(bild, False)
    melden("Benchmark: Maestro bereitet Clip B (mit Self Refiner) vor …")
    b = _vorbereiten(bild, True)
    hw = hardware()
    schaetz_a = planer.renderzeit_schaetzen([{"native_duration_frames": a["frames"]}])
    flash = zeiten.text("flashvsr2", DAUER)
    # wie im restlichen Assistenten die Werte aus den Einstellungen nehmen: Windows meldet z. B. 31,8 statt 32 GB,
    # dann rutscht die Ampel eine RAM-Stufe tiefer (v1.19.0 zeigte bei 960x544 faelschlich Rot)
    ampel = aufloesung.ampel(AUFLOESUNG, MODELL, float(CONFIG.get("vram_gb") or hw["vram_gb"] or 8),
                             float(CONFIG.get("ram_gb") or round(hw["ram_gb"]) or 32))
    tabelle = [["A", f"Clip {DAUER:.0f} s, H3 Fused 4-Step, {AUFLOESUNG}, ohne Self Refiner – {schaetz_a}"],
               ["B", "derselbe Clip mit Self Refiner – ca. " + f"{zeiten.refiner_faktor()[0]:.2f}".replace(".", ",") + " × A"],
               ["C", f"FlashVSR 2× → 1080p für das Video aus A – {flash}"],
               ["D", "ffmpeg-Export 1080p mit Lautheit −14 LUFS – unter 1 Min"],
               ["Referenzbild", Path(bild["pfad"]).name],
               ["Prompt", PROMPT.format(name=bild["label"])],
               ["Seed", "zufällig (Maestros Director würfelt ihn selbst)"],
               ["VRAM-Risiko", f"{ampel[0]} – {ampel[1]}"],
               ["Gesamt", "grob 30–40 Minuten; Maestro ist so lange belegt"]]
    BENCH.clear()
    BENCH.update(status="wartet_auf_ok", a=a, b=b, bild=bild, hardware=hw, tabelle=tabelle,
                 maestro_tabelle=a["tabelle"], ampel=ampel[0], prepared_ids=[a["prepared_id"], b["prepared_id"]])
    melden("Benchmark vorbereitet. Bitte Tabelle ansehen und mit OK starten.")


class _Messung:
    """Misst waehrend eines Tests alle 10 s RAM/VRAM ueber Maestros get_status (eigener Thread, seit v1.19.3
    je Test getrennt, damit man sieht, ob A, B oder C den Speicher fuellt)."""

    def __init__(self, name: str):
        self.name, self.stop = name.lower(), threading.Event()
        self.ram, self.vram = 0.0, 0.0

    def _einmal(self) -> None:
        try:
            st = mcp().aufruf("get_status", timeout=15) or {}
            self.ram = max(self.ram, float(((st.get("ram") or {}).get("percent")) or 0))
            self.vram = max(self.vram, float(((st.get("gpu") or {}).get("vram_used_gb")) or 0))
        except Exception:
            pass

    def _schleife(self) -> None:
        while not self.stop.wait(10):
            self._einmal()

    def __enter__(self):
        self._einmal()
        self.t = threading.Thread(target=self._schleife, daemon=True)
        self.t.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self._einmal()
        je = BENCH.setdefault("spitze", {})
        je[self.name] = {"ram": round(self.ram), "vram": round(self.vram, 1)}
        BENCH["ram_max"] = max(BENCH.get("ram_max", 0), self.ram)
        BENCH["vram_max"] = max(BENCH.get("vram_max", 0), self.vram)
        return False


def _warten(job_id: str, start: float, grenze: float) -> str:
    """Wartet auf den Render-Job und liefert das neue Video (ohne 'multiclip')."""
    while True:
        time.sleep(10)
        d = render._pipeline_status(job_id) or {}
        z = str(d.get("status") or "").lower()
        if z in render.FERTIG_WOERTER:
            neu = [n for n in galerie.neue_videos(CONFIG, start) if "multiclip" not in n.lower()]
            if not neu:
                raise MaestroFehler("Render fertig, aber kein neues Video im Ausgabeordner gefunden.")
            return neu[-1]
        if z in render.FEHLER_WOERTER:
            raise MaestroFehler("Render fehlgeschlagen: " + str(d.get("fehler") or d.get("error") or z))
        if time.time() > grenze:
            raise MaestroFehler("Der Benchmark-Clip dauert ungewöhnlich lange (über 1 Stunde) – bitte in Maestro nachsehen.")


def _render(name: str, teil: dict, refiner: bool) -> tuple[str, float]:
    if time.time() - teil["zeit"] > 20 * 60:    # Vorbereitung zu alt -> mit denselben Einstellungen neu vorbereiten
        melden(f"Benchmark {name}: Vorbereitung ist älter als 20 Minuten, bereite mit denselben Einstellungen neu vor …")
        teil.update(_vorbereiten(BENCH["bild"], refiner))
    schutz.maestro_pruefen(mcp(), melden, modell_warnen=False)
    start = time.time()
    antwort = render._einreichen(teil["prepared_id"])
    job = render._job_id(antwort)
    melden(f"Benchmark {name}: Maestro rendert ({'mit' if refiner else 'ohne'} Self Refiner) …")
    with _Messung(name):
        video = _warten(job, start, start + 3600)
    dauer = time.time() - start
    melden(f"Benchmark {name}: fertig nach {zeiten.dauer_text(dauer)} ({video})")
    return video, dauer


def starten(bestaetigt_ids: list[str]) -> None:
    """Laeuft im Hintergrund nach dem OK."""
    if BENCH.get("status") != "wartet_auf_ok":
        raise MaestroFehler("Kein vorbereiteter Benchmark. Bitte zuerst „Benchmark prüfen“.")
    if list(bestaetigt_ids or []) != BENCH.get("prepared_ids"):
        raise MaestroFehler("Der Benchmark wurde inzwischen neu vorbereitet. Bitte die Tabelle ansehen und erneut bestätigen.")
    BENCH.update(status="laeuft", start=time.time(), ram_max=0, vram_max=0, ergebnisse={}, spitze={})
    try:
        try:
            st = mcp().aufruf("get_status", timeout=15) or {}
            m = st.get("model")
            BENCH["modell_geladen"] = bool(m.get("loaded")) if isinstance(m, dict) else None
        except Exception:
            BENCH["modell_geladen"] = None
        try:
            ollama().entladen()
        except Exception:
            pass
        erg = BENCH["ergebnisse"]
        video_a, erg["a"] = _render("A", BENCH["a"], False)
        _, erg["b"] = _render("B", BENCH["b"], True)
        melden("Benchmark C: FlashVSR 2× → 1080p …")
        t = time.time()
        with _Messung("C"):
            hoch = export.hochskalieren(mcp(), video_a, "flashvsr2", melden, video_sek=DAUER)
        erg["c"] = time.time() - t
        melden(f"Benchmark C: fertig nach {zeiten.dauer_text(erg['c'])}")
        melden("Benchmark D: ffmpeg-Export 1080p …")
        t = time.time()
        export.exportieren(CONFIG, {"name": "Benchmark"}, galerie.ordner(CONFIG),
                           {"quelle": hoch, "format": "original", "hochskalieren": "aus", "lautheit": True,
                            "vorschaubild": False}, mcp=mcp(), melden=melden)
        erg["d"] = time.time() - t
        BENCH["status"] = "fertig"
        eintrag = {"datum": datetime.now().strftime("%d.%m.%Y %H:%M"), "hardware": BENCH["hardware"],
                   "sek": {k: round(v) for k, v in erg.items()}, "ram_max": round(BENCH.get("ram_max", 0)),
                   "vram_max": round(BENCH.get("vram_max", 0), 1), "spitze": BENCH.get("spitze") or {}, "modell_geladen": BENCH.get("modell_geladen")}
        alle = planer._json_laden(DATEI, [])
        alle.append(eintrag)
        planer._json_speichern(DATEI, alle[-20:], indent=1)   # v1.31.0: sicher speichern
        BENCH["bericht"] = bericht(eintrag)
        melden("Benchmark fertig. Der Bericht steht unter Einstellungen → Benchmark.")
    except Exception:
        BENCH["status"] = "fehler"
        raise


def _mmss(sek) -> str:
    if sek is None:
        return "–"
    sek = int(round(sek))
    return f"{sek // 60}:{sek % 60:02d} min"


def bericht(e: dict) -> str:
    """Kurzer Text zum Kopieren – nur Hardware und Zeiten, keine Pfade, Namen oder Projektinhalte."""
    h, s = e["hardware"], e["sek"]
    ram = e.get("ram_max") or 0
    zeilen = [
        f"Maestro Assistent AI Benchmark ({e['datum']}, Assistent {h.get('assistent')}, Maestro {h.get('maestro')})",
        f"GPU: {h.get('gpu')} ({h.get('vram_gb')} GB VRAM)" + (f", Treiber {h['treiber']}" if h.get("treiber") else ""),
        f"CPU: {h.get('cpu')} · RAM {h.get('ram_gb')} GB · {h.get('system')}",
        f"Modell: H3 Fused 4-Step, {AUFLOESUNG}, Clip {DAUER:.0f} s"
        + ({True: " (Modell war schon geladen)", False: " (inkl. Laden des Modells)"}.get(e.get("modell_geladen"), "")),
        f"A Clip ohne Self Refiner: {_mmss(s.get('a'))}",
        f"B Clip mit Self Refiner:  {_mmss(s.get('b'))}",
        f"C FlashVSR 2× → 1080p ({DAUER:.0f} s Video): {_mmss(s.get('c'))}",
        f"D Export 1080p (ffmpeg, −14 LUFS): {_mmss(s.get('d'))}",
        f"Spitze: RAM {ram} %" + (" (voll – Windows lagert aus)" if ram >= 95 else "") + f", VRAM {e.get('vram_max')} GB",
    ]
    je = e.get("spitze") or {}
    if je:
        zeilen.append("Spitze je Test: " + " · ".join(f"{k.upper()} RAM {v.get('ram')} % / VRAM {v.get('vram')} GB"
                                                       for k, v in sorted(je.items())))
    if s.get("a") and s.get("b"):
        zeilen.append(f"Self Refiner: +{round((s['b'] / s['a'] - 1) * 100)} %")
    return "\n".join(zeilen)


def stats_bereinigen() -> int:
    """v1.19.0–1.19.2 hat Clip A in die Musikvideo-Renderstatistik geschrieben. Diese Eintraege entfernen
    (Zeitfenster des jeweiligen Benchmarks). Laeuft einmal je Benchmark-Eintrag."""
    alle = planer._json_laden(DATEI, [])
    offen = [e for e in alle if not e.get("stats_bereinigt") and (e.get("sek") or {}).get("a")]
    if not offen:
        return 0
    stats = planer._json_laden(planer.STATS_DATEI, [])
    fenster = []
    for e in offen:
        try:
            ende = datetime.strptime(e["datum"], "%d.%m.%Y %H:%M").timestamp() + 60
        except (KeyError, ValueError):
            continue
        fenster.append((ende - sum((e.get("sek") or {}).values()) - 180, ende))
        e["stats_bereinigt"] = True

    def im_fenster(st) -> bool:
        try:
            t = datetime.fromisoformat(st["datum"]).timestamp()
        except (KeyError, ValueError, TypeError):
            return False
        return any(a <= t <= b for a, b in fenster)

    rest = [st for st in stats if not im_fenster(st)]
    entfernt = len(stats) - len(rest)
    if entfernt:
        planer._json_speichern(planer.STATS_DATEI, rest)
    planer._json_speichern(DATEI, alle, indent=1)
    return entfernt


def stand() -> dict:
    try:
        n = stats_bereinigen()
        if n:
            melden(f"Benchmark-Clip aus der Musikvideo-Renderstatistik entfernt ({n} Eintrag).")
    except Exception:
        pass
    aus = {k: v for k, v in BENCH.items() if k not in ("a", "b", "bild")}
    if BENCH.get("start") and BENCH.get("status") == "laeuft":
        aus["laeuft_seit"] = zeiten.dauer_text(time.time() - BENCH["start"])
    verlauf = planer._json_laden(DATEI, [])
    aus["verlauf"] = [{"datum": e["datum"], "gpu": e["hardware"].get("gpu"), "sek": e["sek"], "ram_max": e.get("ram_max"),
                       "spitze": e.get("spitze") or {}, "bericht": bericht(e)} for e in reversed(verlauf)]
    return aus
