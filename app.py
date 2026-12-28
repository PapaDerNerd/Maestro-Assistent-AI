"""Maestro Assistent AI - lokale Oberflaeche und Steuerung.

Start: START.bat (oder: python app.py). Oeffnet http://127.0.0.1:8766

Aufbau (seit v1.9.0):
  app.py              HTTP-Server, verteilt Anfragen an die Routen-Module
  zustand.py          Version, Einstellungen, Verbindungen, Hintergrund-Aufgabe, aktuelles Projekt
  planung.py          Planen und Pruefen (Kontext, Prompts, prepare)
  render.py           Rendern, Status, Testlauf
  nachbearbeitung.py  Nachdreh-Verlauf, eigenes Zusammenschneiden
  umgebung.py         Whisper finden
  protokoll.py        Protokoll pro Projekt
  aktualisieren.py    Update-Knopf (ZIP einspielen mit Sicherung)
  routen_*.py         HTTP-Routen nach Bereichen
  tests/              automatische Tests (TESTS.bat)
"""
from __future__ import annotations

import lernzeit

import json
import sys
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import datenordner
import galerie
import protokoll
import routen_galerie
import routen_nachdreh
import routen_projekt
import routen_system
import zustand
from mcp_client import MaestroFehler
from ollama_client import OllamaFehler
import hmac

from zustand import CONFIG, LOGS, STATIC, TOKEN, VERSION

ROUTEN = [routen_system, routen_projekt, routen_nachdreh, routen_galerie]


class Server(ThreadingHTTPServer):
    """Unter Windows erlaubt SO_REUSEADDR zwei Server auf demselben Port. Dann antwortet weiter das alte Fenster (25.12.2026)."""
    allow_reuse_address = sys.platform != "win32"

    def handle_error(self, request, client_address):
        """Seite neu geladen oder geschlossen, bevor die Antwort da war (WinError 10053): kein Fehler, also keine Meldung."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, daten, code=200):
        lernzeit.ende(code == 200 and not (isinstance(daten,dict) and (daten.get("fehler") or daten.get("ok") is False)))
        roh = json.dumps(daten, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def _body(self) -> dict:
        laenge = int(self.headers.get("Content-Length") or 0)
        if not laenge:
            return {}
        roh = self.rfile.read(laenge)          # immer komplett lesen – sonst bricht Windows die Verbindung ab
        try:
            daten = json.loads(roh.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return {}
        return daten if isinstance(daten, dict) else {}

    def _datei(self, pfad: Path):
        if not pfad.is_file():
            self.send_error(404)
            return
        typen = {".html": "text/html", ".js": "application/javascript", ".css": "text/css",
                 ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
                 ".svg": "image/svg+xml", ".ico": "image/x-icon"}
        roh = pfad.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", typen.get(pfad.suffix.lower(), "application/octet-stream") + "; charset=utf-8"
                         if pfad.suffix in (".html", ".js", ".css") else typen.get(pfad.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(roh)))
        self.end_headers()
        self.wfile.write(roh)

    def _seite(self):
        """index.html mit dem Token dieses Starts."""
        roh = (STATIC / "index.html").read_text(encoding="utf-8").replace(
            "<head>", f'<head>\n<meta name="ma-token" content="{TOKEN}">', 1).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(roh)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(roh)

    def _medien(self, pfad: Path, download: bool):
        groesse = pfad.stat().st_size
        start, ende = 0, groesse - 1
        bereich = self.headers.get("Range", "")
        teil = bereich.startswith("bytes=")
        if teil:
            a, _, b = bereich[6:].split(",")[0].partition("-")
            if a:
                start = int(a)
                ende = int(b) if b else ende
            else:
                start = max(0, groesse - int(b))
            ende = min(ende, groesse - 1)
            if start > ende:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{groesse}")
                self.end_headers()
                return
        self.send_response(206 if teil else 200)
        self.send_header("Content-Type", galerie.MIME.get(pfad.suffix.lower(), "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(ende - start + 1))
        if teil:
            self.send_header("Content-Range", f"bytes {start}-{ende}/{groesse}")
        if download:
            from urllib.parse import quote
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(pfad.name)}")
        self.end_headers()
        try:
            with open(pfad, "rb") as f:
                f.seek(start)
                rest = ende - start + 1
                while rest > 0:
                    stueck = f.read(min(1024 * 1024, rest))
                    if not stueck:
                        break
                    self.wfile.write(stueck)
                    rest -= len(stueck)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass  # Browser hat abgebrochen (z. B. beim Spulen)

    def _erlaubt(self, methode: str, url) -> str:
        """v1.31.0: Schutz der lokalen Oberflaeche. Rueckgabe: '' = erlaubt, sonst Grund.
        - Host muss 127.0.0.1/localhost mit unserem Port sein (gegen DNS-Rebinding)
        - POST nur mit dem Token dieses Starts im Header X-MA-Token (fremde Webseiten kennen es nicht und koennen
          den Header nicht ohne Vorab-Anfrage setzen, die der Server nicht beantwortet)
        - Origin, falls mitgeschickt, muss die eigene Adresse sein"""
        port = self.server.server_address[1]
        erlaubt = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if (self.headers.get("Host") or "").lower() not in erlaubt:
            return "host"
        if methode != "post":
            return ""
        herkunft = (self.headers.get("Origin") or "").lower()
        if herkunft and herkunft not in {"http://" + e for e in erlaubt}:
            return "origin"
        if not hmac.compare_digest(self.headers.get("X-MA-Token") or "", TOKEN):
            return "token"
        return ""

    def _verteilen(self, methode: str):
        url = urlparse(self.path)
        grund = self._erlaubt(methode, url)
        if grund:
            if methode == "post":   # Daten lesen, sonst bricht Windows die Verbindung ab
                laenge = int(self.headers.get("Content-Length") or 0)
                if 0 < laenge <= 300 * 1024 * 1024:
                    self.rfile.read(laenge)
            return self._json({"fehler": "Anfrage abgelehnt (nur über die Seite des Assistenten erlaubt).", "grund": grund}, 403)
        try:
            if methode == "get" and url.path == "/api/token":   # nur gleiche Herkunft kann die Antwort lesen
                return self._json({"token": TOKEN})
            if methode == "get" and url.path == "/":
                return self._seite()
            if methode == "get" and url.path.startswith("/static/"):
                ziel = (STATIC / url.path[len("/static/"):]).resolve()
                if STATIC.resolve() in ziel.parents:
                    return self._datei(ziel)
                return self.send_error(403)
            body = None
            if methode == "post":
                # Der ZIP-Upload liest seine Daten selbst; alle anderen Anfragen werden immer vollständig gelesen
                body = {} if url.path in ("/api/update", "/api/import") else self._body()
                lernzeit.anfang(url.path,body,self.headers.get("X-Arbeit",""))
            for modul in ROUTEN:
                funktion = getattr(modul, methode, None)
                if funktion is None:
                    continue
                antwort = funktion(self, url) if methode == "get" else funktion(self, url, body)
                if antwort is not modul.NICHT:
                    return antwort
            self.send_error(404)
        except (MaestroFehler, OllamaFehler) as e:
            protokoll.eintragen(zustand.AKTUELL, "fehler", f"{self.path}: {e}")
            self._json({"fehler": str(e)}, 500)
        except Exception as e:   # nie ohne Antwort abbrechen (sonst zeigt der Browser nur "Failed to fetch")
            with open(LOGS / "fehler.log", "a", encoding="utf-8") as f:
                f.write(f"{self.command} {self.path}\n{traceback.format_exc()}\n")
            protokoll.eintragen(zustand.AKTUELL, "fehler", f"{self.path}: unerwarteter Fehler {e}",
                                details=traceback.format_exc()[-3000:])
            try:
                self._json({"fehler": f"Unerwarteter Fehler: {e} (Details in logs/fehler.log)"}, 500)
            except OSError:
                pass

        finally:
            lernzeit.ende(False)

    def do_GET(self):
        self._verteilen("get")

    def do_POST(self):
        self._verteilen("post")


def main():
    if datenordner.FEHLT:
        print(f"Dein Datenordner ist nicht erreichbar: {datenordner.FEHLT}\n"
              "Ist das Laufwerk angeschlossen? Der Assistent startet nicht, damit keine zweiten Daten entstehen.\n"
              f"Willst du ihn nicht mehr benutzen, loesche diese Datei: {datenordner.ZEIGER}\n\n"
              "Your data folder is not available (see path above). Connect the drive, or delete the file named above.")
        sys.exit(1)
    port = int(CONFIG.get("port", 8766))
    server = None
    versuche = 40 if "--neustart" in sys.argv else 1   # nach einem Update: warten, bis die alte Version beendet ist
    for _ in range(versuche):
        try:
            server = Server(("127.0.0.1", port), Handler)
            break
        except OSError:
            if versuche > 1:
                time.sleep(0.5)
    if server is None:
        print("Es laeuft schon ein Maestro Assistent AI (oder ein anderes Programm auf Port " + str(port) + ").\n"
              "Bitte das alte schwarze Fenster schliessen und dann neu starten.\n\n"
              "Maestro Assistent AI is already running. Close the old black window and start again.")
        sys.exit(1)
    print(f"Maestro Assistent AI {VERSION} laeuft: http://127.0.0.1:{port}  (Fenster offen lassen, Strg+C beendet)")
    print(f"Daten: {datenordner.ORDNER}")
    if "--kein-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        zustand.mcp_stoppen()


if __name__ == "__main__":
    main()
