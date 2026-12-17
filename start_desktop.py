"""Start the desktop from the extracted archive with Python -I -S."""
import sys
from pathlib import Path


def start():
    if sys.version_info < (3, 11):  # noqa: UP036 - check before package import
        sys.exit("Python 3.11 oder neuer erforderlich.")
    try:
        import tkinter
    except ImportError as exc:
        sys.exit(f"Tcl/Tk fehlt in {sys.executable}. Bitte Python mit Tcl/Tk installieren. {exc}")

    source = Path(__file__).resolve().parent / "src"
    if not (source / "maestro_assistent_ai" / "ui" / "__main__.py").is_file():
        sys.exit("Programmdateien fehlen. Bitte das ZIP komplett in einen neuen Ordner entpacken.")
    sys.path.insert(0, str(source))
    from maestro_assistent_ai.ui.__main__ import main

    try:
        main()
    except tkinter.TclError as exc:
        sys.exit(f"Fehler beim Öffnen des Fensters: {exc}")


if __name__ == "__main__":
    start()
