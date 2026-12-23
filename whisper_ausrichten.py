"""Eigenstaendiger Prozess: erkennt die gesungenen Woerter mit Zeitmarken (faster-whisper).

Aufruf: python whisper_ausrichten.py <audio> <liedtext.txt> <ausgabe.json> <modell> <geraet> <sprache>
Gibt Fortschritt zeilenweise als JSON auf stdout aus. Laeuft als eigener Prozess,
damit der Grafikspeicher danach sicher wieder frei ist.
"""
import glob
import json
import os
import sys
import time

import datenordner

GEFUNDENE_CUDA_QUELLE = ""


def cuda_bibliotheken_einbinden(maestro_app: str = "") -> str:
    """Macht cuBLAS/cuDNN-DLLs fuer ctranslate2 sichtbar (nur Windows noetig).
    1. pip-Pakete nvidia-cublas-cu12 / nvidia-cudnn-cu12 (empfohlen)
    2. Maestros eigene PyTorch-Installation (bringt dieselben DLLs mit)"""
    if os.name != "nt":
        return ""
    quellen = []
    for basis in dict.fromkeys((str(datenordner.ORDNER), str(datenordner.APP))):
        for ordner in glob.glob(os.path.join(basis, "cuda-libs", "nvidia", "*", "bin")):
            quellen.append(("cuda-libs (Maestro Assistent AI)", ordner))
    for basis in sys.path:
        for ordner in glob.glob(os.path.join(basis, "nvidia", "*", "bin")):
            quellen.append(("pip-Pakete (nvidia-*)", ordner))
    if maestro_app:
        for env in ("env", "env-sol"):
            ordner = os.path.join(maestro_app, env, "Lib", "site-packages", "torch", "lib")
            if os.path.isfile(os.path.join(ordner, "cublas64_12.dll")):
                quellen.append((f"Maestro ({env})", ordner))
    genutzt = []
    for name, ordner in quellen:
        try:
            os.add_dll_directory(ordner)
        except (OSError, AttributeError):
            continue
        os.environ["PATH"] = ordner + os.pathsep + os.environ.get("PATH", "")
        if name not in genutzt:
            genutzt.append(name)
    return ", ".join(genutzt)


def melden(**daten):
    print(json.dumps(daten, ensure_ascii=False), flush=True)


CUDA_WOERTER = ("cuda", "cublas", "cudnn", "cudart", "gpu", "device", "nvrtc")


def modell_pfad(modell):
    """Laedt das Modell als normale Dateien in den Programmordner (modelle/whisper/...).
    Der Hugging-Face-Zwischenspeicher nutzt sonst Verknuepfungen (Symlinks), die Windows
    ohne Admin-Rechte verweigert (WinError 1314)."""
    if os.path.isdir(modell):
        return modell
    from faster_whisper.utils import download_model
    ziel = os.path.join(str(datenordner.ORDNER), "modelle", "whisper", modell)
    fertig = os.path.join(ziel, "model.bin")
    if not os.path.isfile(fertig):
        melden(info=f"Lade Whisper-Modell '{modell}' herunter (einmalig, ca. 1,5 GB) ...")
    return download_model(modell, output_dir=ziel)


def laden(modell, geraet):
    from faster_whisper import WhisperModel
    pfad = modell_pfad(modell)
    if geraet in ("auto", "cuda"):
        try:
            return WhisperModel(pfad, device="cuda", compute_type="float16"), "cuda"
        except Exception as e:
            text = str(e).lower()
            if geraet == "cuda" or not any(w in text for w in CUDA_WOERTER):
                raise  # kein Grafikkarten-Problem -> ehrlich melden statt still auf CPU
            melden(info=f"Grafikkarte nicht nutzbar ({str(e)[:120]}), nutze CPU")
    return WhisperModel(pfad, device="cpu", compute_type="int8"), "cpu"


def erkennen(m, audio, liedtext, sprache, vad=False):
    segmente, info = m.transcribe(
        audio, language=None if sprache == "auto" else sprache,
        word_timestamps=True, vad_filter=vad, beam_size=5,
        initial_prompt=liedtext[:800] if liedtext else None,
        condition_on_previous_text=False,
    )
    dauer = info.duration or 1
    woerter = []
    for seg in segmente:
        for w in seg.words or []:
            woerter.append({"wort": w.word.strip(), "start": round(w.start, 2), "ende": round(w.end, 2)})
        melden(fortschritt=round(min(100, 100 * seg.end / dauer)))
    return woerter, info.language


def gpu_test(maestro_app):
    """Kurzer Test: laeuft Whisper auf der Grafikkarte?"""
    quelle = cuda_bibliotheken_einbinden(maestro_app)
    try:
        import numpy as np
        from faster_whisper import WhisperModel
        m = WhisperModel(modell_pfad("tiny"), device="cuda", compute_type="float16")
        list(m.transcribe(np.zeros(16000, dtype=np.float32))[0])
        melden(ok=True, geraet="cuda", quelle=quelle or "System (CUDA im PATH)")
    except Exception as e:
        melden(ok=False, fehler=str(e)[:300], quelle=quelle)


def main():
    if sys.argv[1] == "--test":
        gpu_test(sys.argv[2] if len(sys.argv) > 2 else "")
        return
    audio, text_datei, ausgabe, modell, geraet, sprache = sys.argv[1:7]
    maestro_app = sys.argv[7] if len(sys.argv) > 7 else ""
    if geraet != "cpu":
        quelle = cuda_bibliotheken_einbinden(maestro_app)
        if quelle:
            melden(info=f"CUDA-Bibliotheken gefunden: {quelle}")
    with open(text_datei, encoding="utf-8") as f:
        liedtext = f.read()
    start = time.time()
    melden(info=f"Starte Whisper ('{modell}') ...")
    m, benutzt = laden(modell, geraet)
    melden(info=f"Erkenne Gesang auf {benutzt.upper()} ...")
    try:
        woerter, sprache_erkannt = erkennen(m, audio, liedtext, sprache)
    except Exception as e:
        if benutzt != "cuda" or not any(w in str(e).lower() for w in CUDA_WOERTER):
            raise
        melden(info=f"Fehler auf der Grafikkarte ({str(e)[:120]}), wiederhole auf CPU ...")
        del m
        m, benutzt = laden(modell, "cpu")
        woerter, sprache_erkannt = erkennen(m, audio, liedtext, sprache)
    alternativen = []
    if len(woerter) < 0.5 * len(liedtext.split()):
        # Bei lauter Musik bleibt Whisper oft stumm: zweiter Durchgang mit Sprach-Erkennung (VAD)
        melden(info=f"Nur {len(woerter)} Woerter gehoert, zweiter Durchgang mit Gesangs-Erkennung ...")
        try:
            zweite, _ = erkennen(m, audio, liedtext, sprache, vad=True)
            alternativen.append(zweite)
        except Exception as e:
            melden(info=f"Zweiter Durchgang fehlgeschlagen: {str(e)[:120]}")
    with open(ausgabe, "w", encoding="utf-8") as f:
        json.dump({"woerter": woerter, "alternativen": alternativen, "sprache": sprache_erkannt, "geraet": benutzt,
                   "sekunden": round(time.time() - start, 1)}, f, ensure_ascii=False)
    melden(fertig=True, woerter=len(woerter))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        melden(fehler=str(e))
        sys.exit(1)
