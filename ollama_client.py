"""Minimaler Ollama-Zugriff (nur Standardbibliothek)."""
from __future__ import annotations

import sprache

import json
import re
import urllib.error
import urllib.request


class OllamaFehler(Exception):
    pass


class OllamaAntwortFehler(OllamaFehler):
    """Erneuter Versuch bei fehlerhafter Ausgabe, nicht bei Verbindungsfehlern."""


class Ollama:
    def __init__(self, url: str, modell: str):
        self.url = url.rstrip("/")
        self.modell = modell

    def _post(self, pfad: str, daten: dict, timeout: float = 600) -> dict:
        req = urllib.request.Request(
            self.url + pfad, data=json.dumps(daten).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                antwort = json.loads(r.read().decode("utf-8"))
            if pfad in ("/api/chat","/api/generate") and daten.get("keep_alive") != 0:
                import lernzeit
                lernzeit.modell_aktiv(self.modell)
            return antwort
        except urllib.error.URLError as e:
            raise OllamaFehler(f"Ollama nicht erreichbar ({self.url}): {e}") from e

    def erreichbar(self) -> bool:
        try:
            with urllib.request.urlopen(self.url + "/api/tags", timeout=5) as r:
                return r.status == 200
        except Exception:
            return False

    def json_chat(self, system: str, nutzer: str, schema: dict, temperatur: float = 0.7,
                  max_ausgabe: int = 1024, *, denken: bool = False) -> dict:
        """Fragt das Modell und erzwingt eine JSON-Antwort nach Schema."""
        antwort = self._post("/api/chat", {
            "model": self.modell,
            "messages": [{"role": "system", "content": sprache.fuer_ki(system)},
                         {"role": "user", "content": sprache.fuer_ki(nutzer)}],
            "format": schema,
            "stream": False,
            "think": denken,
            "options": {"temperature": temperatur, "num_ctx": 8192, "num_predict": max_ausgabe},
            "keep_alive": "10m",
        })
        if antwort.get("done_reason") == "length":
            raise OllamaAntwortFehler("Ollama output truncated." if sprache.englisch()
                                      else "Ollama hat die Ausgabe am Tokenlimit abgeschnitten.")
        text = antwort.get("message", {}).get("content", "")
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", text, flags=re.S)
            if m:
                return json.loads(m.group(0))
            raise OllamaAntwortFehler("Invalid JSON from Ollama." if sprache.englisch() else "Ungültiges JSON von Ollama.")

    def bild_json_chat(self, system: str, nutzer: str, bilder_b64: list[str], schema: dict,
                       temperatur: float = 0.2, max_ausgabe: int = 600) -> dict:
        """Wie json_chat, aber mit Bildern (nur fuer Bildmodelle wie qwen3-vl)."""
        antwort = self._post("/api/chat", {
            "model": self.modell,
            "messages": [{"role": "system", "content": sprache.fuer_ki(system)},
                         {"role": "user", "content": sprache.fuer_ki(nutzer), "images": bilder_b64}],
            "format": schema,
            "stream": False,
            "think": False,
            "options": {"temperature": temperatur, "num_ctx": 8192, "num_predict": max_ausgabe},
            "keep_alive": "2m",
        })
        text = antwort.get("message", {}).get("content", "")
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Einleitung oder Markdown-Zaun tolerieren, unvollständiges JSON nie erraten.
            start = text.find("{")
            if start >= 0:
                try:
                    return json.JSONDecoder().raw_decode(text[start:])[0]
                except json.JSONDecodeError:
                    pass
            raise OllamaAntwortFehler("Das Bildmodell hat kein gueltiges JSON geliefert: " + (text[:160] + " …" if len(text) > 160 else text))

    def modell_info(self) -> dict:
        """{'installiert': bool, 'sehen': bool|None} fuer self.modell."""
        try:
            with urllib.request.urlopen(self.url + "/api/tags", timeout=10) as r:
                namen = [m.get("name", "") for m in json.loads(r.read().decode("utf-8")).get("models", [])]
        except Exception as e:
            raise OllamaFehler(f"Ollama nicht erreichbar ({self.url}): {e}") from e
        gesucht = self.modell if ":" in self.modell else self.modell + ":latest"
        if gesucht not in namen:
            return {"installiert": False, "sehen": None}
        try:
            info = self._post("/api/show", {"model": self.modell}, timeout=30)
            faehig = info.get("capabilities")
            return {"installiert": True, "sehen": ("vision" in faehig) if isinstance(faehig, list) else None}
        except OllamaFehler:
            return {"installiert": True, "sehen": None}

    def vorladen(self) -> None:
        """Modell in den Speicher laden (ohne etwas zu erzeugen)."""
        self._post("/api/generate", {"model": self.modell, "keep_alive": "10m",
                                     "options": {"num_ctx": 8192}}, timeout=300)

    def entladen(self) -> None:
        """Gibt den Grafikspeicher frei, bevor Maestro rendert."""
        try:
            self._post("/api/generate", {"model": self.modell, "keep_alive": 0}, timeout=30)
        except OllamaFehler:
            pass  # Ollama laeuft nicht -> nichts zu entladen
