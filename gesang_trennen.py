"""Eigenständiger Prozess: trennt Gesang und Begleitung und misst ihre Lautstärke über die Zeit.

Aufruf mit Maestros Python: python gesang_trennen.py <audio> <ausgabe.json> <maestro_app> <geraet auto|cuda|cpu>
Nutzt audio-separator und das RoFormer-Modell, die Maestro mitbringt. Maestro selbst wird nicht verändert.
Eigener Prozess, damit der Grafikspeicher danach sicher wieder frei ist."""
import json
import logging
import os
import shutil
import sys
import tempfile
import time
import traceback

SCHRITT = 0.25
MODELL = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"


def melden(**daten):
    print(json.dumps(daten, ensure_ascii=False), flush=True)


def pegel(pfad):
    """Lautstärke je Viertelsekunde in dB."""
    import numpy as np
    import soundfile as sf
    werte = []
    with sf.SoundFile(pfad) as f:
        block = int(f.samplerate * SCHRITT)
        while True:
            x = f.read(block, dtype="float32", always_2d=True)
            if not len(x):
                break
            werte.append(round(float(10 * np.log10(float((x ** 2).mean()) + 1e-9)), 1))
    return werte


def trennen(audio, maestro_app, ziel):
    from audio_separator.separator import Separator
    if not shutil.which("ffmpeg"):   # nur eine Versionsabfrage; WAV und MP3 liest und schreibt die Trennung ohne ffmpeg
        Separator.check_ffmpeg_installed = lambda self: None
    sep = Separator(log_level=logging.ERROR, output_dir=ziel, output_format="WAV", model_file_dir=os.path.join(maestro_app, "ckpts", "roformer"))
    sep.load_model(MODELL)
    sep.separate(audio, {"Vocals": "stimme", "Instrumental": "begleitung"})
    return [os.path.join(ziel, n + ".wav") for n in ("stimme", "begleitung")]


def main():
    audio, ausgabe, maestro_app, geraet = sys.argv[1:5]
    if geraet == "cpu":
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    beginn = time.time()
    try:
        import torch
        auf = "cuda" if torch.cuda.is_available() else "cpu"
        with tempfile.TemporaryDirectory(prefix="maestro-assistent-") as ordner:
            stimme, begleitung = (pegel(p) for p in trennen(os.path.abspath(audio), maestro_app, ordner))
        if not stimme:
            raise RuntimeError("leeres Ergebnis")
        daten = {"schritt": SCHRITT, "stimme": stimme, "begleitung": begleitung, "sekunden": round(time.time() - beginn, 1), "geraet": auf}
        teil = ausgabe + ".teil"
        with open(teil, "w", encoding="utf-8") as f:
            json.dump(daten, f)
        os.replace(teil, ausgabe)
        melden(fertig=True)
    except Exception as e:   # noqa: BLE001 - die Ursache geht als Text an den Assistenten
        melden(fehler=f"{type(e).__name__}: {e}"[:400], spur=traceback.format_exc()[-3000:])
        sys.exit(1)


if __name__ == "__main__":
    main()
