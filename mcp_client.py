"""Schlanker MCP-Client (STDIO, JSON-RPC 2.0) fuer Maestro Agent Access.

Keine Zusatzpakete noetig. Startet Maestros eigenen Local-MCP-Prozess
(app/env-agent/Scripts/python.exe app/maestro_mcp.py --client <ID>) und
spricht zeilenweise JSON mit ihm.
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path


LEITUNG_ZU = "Die Verbindung zu Maestro wurde gerade neu aufgebaut – bitte den Schritt noch einmal versuchen."

class MaestroFehler(Exception):
    """Fehlermeldung, die Maestro selbst zurueckgegeben hat."""


class MCPClient:
    def __init__(self, app_ordner: str, client_id: str, log_datei: Path | None = None):
        self.app_ordner = Path(app_ordner)
        self.client_id = client_id.strip()
        self.log_datei = log_datei
        self.proc: subprocess.Popen | None = None
        self._next_id = 1
        self._pending: dict[int, dict] = {}
        self._cond = threading.Condition()
        self._schreib_lock = threading.Lock()
        self.server_info: dict = {}

    # ---------- Start / Stopp ----------
    def _befehl(self) -> list[str]:
        if os.name == "nt":
            py = self.app_ordner / "env-agent" / "Scripts" / "python.exe"
        else:
            py = self.app_ordner / "env-agent" / "bin" / "python"
        skript = self.app_ordner / "maestro_mcp.py"
        if not py.exists():
            raise MaestroFehler(f"Python von Maestro Agent Access nicht gefunden: {py}\n"
                                "Ist Agent Access in Pinokio eingerichtet (Menue 'Set up Agent Access')?")
        if not skript.exists():
            raise MaestroFehler(f"maestro_mcp.py nicht gefunden in {self.app_ordner}")
        if not self.client_id:
            raise MaestroFehler("Keine Client-ID eingetragen (Einstellungen).")
        return [str(py), str(skript), "--client", self.client_id]

    def laeuft(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def starten(self, timeout: float = 60) -> dict:
        if self.laeuft():
            return self.server_info
        flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        self.proc = subprocess.Popen(
            self._befehl(), cwd=str(self.app_ordner),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=flags,
        )
        threading.Thread(target=self._lese_stdout, daemon=True).start()
        threading.Thread(target=self._lese_stderr, daemon=True).start()
        from zustand import VERSION
        antwort = self._anfrage("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "Maestro Assistent AI", "version": VERSION},
        }, timeout=timeout)
        self._senden({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.server_info = antwort
        return antwort

    def stoppen(self) -> None:
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=5)
            except Exception:
                self.proc.kill()
        self.proc = None

    # ---------- Transport ----------
    def _log(self, text: str) -> None:
        if not self.log_datei:
            return
        try:
            with open(self.log_datei, "a", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text.rstrip() + "\n")
        except OSError:
            pass

    def _senden(self, nachricht: dict) -> None:
        if not self.laeuft():
            raise MaestroFehler("Verbindung zu Maestro ist nicht aktiv.")
        daten = (json.dumps(nachricht, ensure_ascii=False) + "\n").encode("utf-8")
        with self._schreib_lock:
            try:
                self.proc.stdin.write(daten)
                self.proc.stdin.flush()
            except (ValueError, OSError) as e:   # v1.23.2: Leitung gerade geschlossen (Neuverbinden lief parallel)
                raise MaestroFehler(LEITUNG_ZU) from e

    def _lese_stderr(self) -> None:
        for zeile in iter(self.proc.stderr.readline, b""):
            self._log("[maestro] " + zeile.decode("utf-8", "replace"))

    def _lese_stdout(self) -> None:
        proc = self.proc
        for zeile in iter(proc.stdout.readline, b""):
            text = zeile.decode("utf-8", "replace").strip()
            if not text:
                continue
            try:
                msg = json.loads(text)
            except json.JSONDecodeError:
                self._log("[unlesbar] " + text[:500])
                continue
            if "id" in msg and ("result" in msg or "error" in msg):
                with self._cond:
                    self._pending[msg["id"]] = msg
                    self._cond.notify_all()
            elif "id" in msg and "method" in msg:
                # Anfrage vom Server (z. B. ping): hoeflich beantworten.
                antwort = {"jsonrpc": "2.0", "id": msg["id"]}
                if msg["method"] == "ping":
                    antwort["result"] = {}
                else:
                    antwort["error"] = {"code": -32601, "message": "nicht unterstuetzt"}
                try:
                    self._senden(antwort)
                except Exception:
                    pass
            # Benachrichtigungen werden ignoriert.
        with self._cond:
            self._cond.notify_all()

    def _anfrage(self, methode: str, params: dict, timeout: float = 600) -> dict:
        with self._cond:
            rid = self._next_id
            self._next_id += 1
        self._senden({"jsonrpc": "2.0", "id": rid, "method": methode, "params": params})
        ende = time.time() + timeout
        with self._cond:
            while rid not in self._pending:
                if not self.laeuft():
                    raise MaestroFehler("Der Maestro-MCP-Prozess wurde beendet. Details in logs/mcp.log")
                rest = ende - time.time()
                if rest <= 0:
                    raise MaestroFehler(f"Zeitueberschreitung bei '{methode}'.")
                self._cond.wait(min(rest, 1.0))
            msg = self._pending.pop(rid)
        if "error" in msg:
            raise MaestroFehler(msg["error"].get("message", str(msg["error"])))
        return msg.get("result", {})

    # ---------- Werkzeuge ----------
    def werkzeuge(self) -> list[dict]:
        return self._anfrage("tools/list", {}).get("tools", [])

    def aufruf(self, name: str, argumente: dict | None = None, timeout: float = 600):
        """Ruft ein Maestro-Werkzeug auf und gibt das JSON-Ergebnis zurueck."""
        self.starten()
        try:
            res = self._anfrage("tools/call", {"name": name, "arguments": argumente or {}}, timeout=timeout)
        except MaestroFehler as e:
            if str(e) != LEITUNG_ZU:
                raise
            time.sleep(1.5)            # v1.23.2: einmal neu verbinden und wiederholen
            self.stoppen()
            self.starten()
            res = self._anfrage("tools/call", {"name": name, "arguments": argumente or {}}, timeout=timeout)
        texte = [c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"]
        bilder = [c for c in res.get("content", []) if c.get("type") == "image"]
        if res.get("isError"):
            grund = "\n".join(texte)
            if "Maestro is stopped or not ready" in grund:
                import handlung
                grund = handlung.msg("Maestro läuft noch nicht. Bitte in Pinokio starten und warten, bis die Oberfläche da ist.",
                                     "Maestro is not running yet. Please start it in Pinokio and wait until its page is open.")
            raise MaestroFehler(grund or "Unbekannter Fehler von Maestro")
        daten = None
        if texte:
            try:
                daten = json.loads(texte[0])
            except (json.JSONDecodeError, TypeError):
                daten = "\n".join(texte)
        if daten is None and "structuredContent" in res:
            daten = res["structuredContent"]
        if bilder and isinstance(daten, dict):
            daten["_bilder"] = [{"mime": b.get("mimeType"), "data": b.get("data")} for b in bilder]
        return daten
