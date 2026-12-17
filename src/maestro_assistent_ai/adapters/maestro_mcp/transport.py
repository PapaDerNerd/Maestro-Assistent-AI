"""Small JSON-RPC 2.0 transport for a local MCP STDIO server.

This module deliberately knows nothing about Maestro operations or rendering.
It starts only the exact owner-provided command and correlates responses by ID.
"""

from __future__ import annotations

import json
import subprocess
import threading
import time
from itertools import count
from typing import Any

from .config import McpProcessConfig


class McpTransportError(RuntimeError):
    """Transport, process, timeout, or JSON-RPC error."""


class StdioMcpTransport:
    def __init__(self, config: McpProcessConfig) -> None:
        self.config = config
        self._process: subprocess.Popen[str] | None = None
        self._ids = count(1)
        self._pending: dict[int, dict[str, Any]] = {}
        self._condition = threading.Condition()
        self._write_lock = threading.Lock()
        self._reader: threading.Thread | None = None
        self._stderr_reader: threading.Thread | None = None
        self._closed = False

    @property
    def running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def start(self) -> None:
        if self.running:
            return
        if self._closed:
            raise McpTransportError("Diese MCP-Verbindung wurde bereits geschlossen.")
        try:
            self._process = subprocess.Popen(
                list(self.config.command),
                cwd=str(self.config.working_directory) if self.config.working_directory else None,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                shell=False,
            )
        except (OSError, ValueError) as exc:
            raise McpTransportError(
                f"Maestro Local MCP konnte nicht gestartet werden: {exc}"
            ) from exc

        self._reader = threading.Thread(
            target=self._read_stdout, name="maestro-mcp-stdout", daemon=True
        )
        self._stderr_reader = threading.Thread(
            target=self._drain_stderr, name="maestro-mcp-stderr", daemon=True
        )
        self._reader.start()
        self._stderr_reader.start()

    def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        self.start()
        process = self._process
        if process is None:
            raise McpTransportError("MCP-Prozess ist nicht verfügbar.")

        request_id = next(self._ids)
        message: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
        }
        if params is not None:
            message["params"] = params

        payload = json.dumps(message, ensure_ascii=False, separators=(",", ":"))
        try:
            with self._write_lock:
                if process.poll() is not None or process.stdin is None:
                    raise McpTransportError("Maestro MCP wurde beendet.")
                process.stdin.write(payload + "\n")
                process.stdin.flush()
        except (OSError, ValueError) as exc:
            raise McpTransportError("Schreiben zum Maestro MCP ist fehlgeschlagen.") from exc

        limit = timeout if timeout is not None else self.config.request_timeout
        deadline = time.monotonic() + limit
        with self._condition:
            while request_id not in self._pending:
                if process.poll() is not None:
                    raise McpTransportError(
                        f"Maestro MCP wurde beendet (Exit-Code {process.returncode})."
                    )
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise McpTransportError(f"Zeitüberschreitung bei MCP-Methode '{method}'.")
                self._condition.wait(min(remaining, 0.5))
            response = self._pending.pop(request_id)

        if "error" in response:
            error = response["error"]
            raise McpTransportError(
                f"MCP-Fehler {error.get('code', '')}: {error.get('message', 'Unbekannter Fehler')}"
            )
        result = response.get("result", {})
        if not isinstance(result, dict):
            raise McpTransportError("MCP lieferte kein gültiges Ergebnisobjekt.")
        return result

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        self.start()
        process = self._process
        if process is None or process.poll() is not None or process.stdin is None:
            raise McpTransportError("Maestro MCP ist nicht aktiv.")
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        payload = json.dumps(message, ensure_ascii=False, separators=(",", ":"))
        try:
            with self._write_lock:
                process.stdin.write(payload + "\n")
                process.stdin.flush()
        except (OSError, ValueError) as exc:
            raise McpTransportError("MCP-Benachrichtigung konnte nicht gesendet werden.") from exc

    def _read_stdout(self) -> None:
        process = self._process
        if process is None or process.stdout is None:
            return
        for line in process.stdout:
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(message, dict):
                continue
            if message.get("jsonrpc") != "2.0":
                continue
            if "id" in message and ("result" in message or "error" in message):
                request_id = message["id"]
                if isinstance(request_id, int):
                    with self._condition:
                        self._pending[request_id] = message
                        self._condition.notify_all()
            elif "id" in message and "method" in message:
                # MCP servers may ping the client. Answer ping, reject unknown requests.
                method = message.get("method")
                response: dict[str, Any] = {"jsonrpc": "2.0", "id": message["id"]}
                if method == "ping":
                    response["result"] = {}
                else:
                    response["error"] = {"code": -32601, "message": "Method not supported"}
                try:
                    with self._write_lock:
                        if process.stdin and process.poll() is None:
                            process.stdin.write(json.dumps(response) + "\n")
                            process.stdin.flush()
                except (OSError, ValueError):
                    pass
        with self._condition:
            self._condition.notify_all()

    def _drain_stderr(self) -> None:
        process = self._process
        if process is None or process.stderr is None:
            return
        # Drain stderr to prevent the child process from blocking. Do not persist
        # it automatically: upstream diagnostics may contain private local paths.
        for _line in process.stderr:
            pass

    def close(self) -> None:
        self._closed = True
        process = self._process
        if process is None:
            return
        try:
            if process.stdin:
                process.stdin.close()
            process.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)
        self._process = None
        with self._condition:
            self._condition.notify_all()

    def __enter__(self) -> StdioMcpTransport:
        self.start()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
