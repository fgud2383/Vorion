"""
V.O.R.I.O.N — MCP (Model Context Protocol) İstemci Altyapısı (v2.5.0)
Masaüstü sürümünde kullanıcıların JSON yapılandırmasıyla harici MCP sunucularını
(yerel dosya sistemi, GitHub, takvim vb.) stdio JSON-RPC 2.0 üzerinden bağlamasını sağlar.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from paths import data_path

DEFAULT_MCP_CONFIG: dict[str, Any] = {
    "servers": {
        "filesystem_ornek": {
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
            "env": {},
            "enabled": False,
        }
    }
}

_LOCK = threading.RLock()
_CLIENTS: dict[str, "_StdioMcpSession"] = {}


def _config_path() -> Path:
    return data_path("config", "mcp_servers.json")


def load_config() -> dict[str, Any]:
    path = _config_path()
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("servers"), dict):
                return data
    except Exception:
        pass
    return json.loads(json.dumps(DEFAULT_MCP_CONFIG))


def save_config(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict) or not isinstance(cfg.get("servers"), dict):
        return {"ok": False, "error": "Geçersiz MCP yapılandırması: üst düzeyde 'servers' sözlüğü olmalı."}
    for name, entry in cfg["servers"].items():
        if not isinstance(entry, dict) or not str(entry.get("command") or "").strip():
            return {"ok": False, "error": f"'{name}' sunucusu için geçerli bir 'command' alanı gerekli."}
        if "args" in entry and not isinstance(entry["args"], list):
            return {"ok": False, "error": f"'{name}' için 'args' bir liste olmalıdır."}
        if "env" in entry and not isinstance(entry["env"], dict):
            return {"ok": False, "error": f"'{name}' için 'env' bir sözlük olmalıdır."}
    try:
        path = _config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        stop_all()
        return {"ok": True, "path": str(path), "count": len(cfg["servers"])}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def list_servers() -> list[dict[str, Any]]:
    cfg = load_config()
    out: list[dict[str, Any]] = []
    for name, entry in (cfg.get("servers") or {}).items():
        if not isinstance(entry, dict):
            continue
        out.append({
            "name": name,
            "command": str(entry.get("command") or ""),
            "args": list(entry.get("args") or []),
            "enabled": bool(entry.get("enabled", True)),
            "running": name in _CLIENTS and _CLIENTS[name].is_alive(),
        })
    return out


class _StdioMcpSession:
    def __init__(self, name: str, command: str, args: list[str], env: dict[str, str]):
        self.name = name
        self.command = command
        self.args = [str(a) for a in (args or [])]
        self.env = {str(k): str(v) for k, v in (env or {}).items()}
        self._proc: subprocess.Popen | None = None
        self._rpc_id = 0
        self._io_lock = threading.Lock()
        self._initialized = False

    def is_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self) -> None:
        if self.is_alive():
            return
        full_env = dict(os.environ)
        full_env.update(self.env)
        creation = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self._proc = subprocess.Popen(
            [self.command, *self.args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=full_env,
            creationflags=creation,
        )
        self._initialized = False

    def _read_line_timeout(self, timeout: float) -> str:
        assert self._proc and self._proc.stdout
        holder: dict[str, Any] = {"line": ""}

        def _r():
            try:
                holder["line"] = self._proc.stdout.readline()
            except Exception:
                holder["line"] = ""

        t = threading.Thread(target=_r, daemon=True)
        t.start()
        t.join(timeout)
        if t.is_alive():
            raise TimeoutError(f"MCP sunucusu yanıt vermedi ({timeout:.1f}s)")
        return holder["line"]

    def request(self, method: str, params: dict[str, Any] | None = None, timeout: float = 10.0) -> dict[str, Any]:
        with self._io_lock:
            self.start()
            assert self._proc and self._proc.stdin
            if not self._initialized and method != "initialize":
                self._initialized = True
                self._send_and_recv("initialize", {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "VORION", "version": "2.5.1"},
                }, timeout=timeout)
                try:
                    notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
                    self._proc.stdin.write(notif)
                    self._proc.stdin.flush()
                except Exception:
                    pass
            return self._send_and_recv(method, params or {}, timeout=timeout)

    def _send_and_recv(self, method: str, params: dict[str, Any], timeout: float) -> dict[str, Any]:
        assert self._proc and self._proc.stdin
        self._rpc_id += 1
        req_id = self._rpc_id
        payload = json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}) + "\n"
        self._proc.stdin.write(payload)
        self._proc.stdin.flush()

        for _ in range(25):
            line = self._read_line_timeout(timeout)
            if not line:
                raise RuntimeError("MCP sunucusu bağlantıyı kapattı.")
            line = line.strip()
            if not line.startswith("{"):
                continue
            msg = json.loads(line)
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(str(msg["error"]))
                return msg.get("result") or {}
        raise TimeoutError("MCP yanıt eşleşmesi bulunamadı.")

    def stop(self) -> None:
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=2)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
        self._initialized = False


def _get_session(name: str) -> tuple[_StdioMcpSession | None, str]:
    cfg = load_config()
    entry = (cfg.get("servers") or {}).get(name)
    if not isinstance(entry, dict):
        return None, f"'{name}' adlı MCP sunucusu bulunamadı."
    if not entry.get("enabled", True):
        return None, f"'{name}' MCP sunucusu devre dışı (enabled: false)."
    with _LOCK:
        sess = _CLIENTS.get(name)
        if not sess:
            sess = _StdioMcpSession(
                name=name,
                command=str(entry.get("command") or ""),
                args=list(entry.get("args") or []),
                env=dict(entry.get("env") or {}),
            )
            _CLIENTS[name] = sess
        return sess, ""


def list_tools(name: str) -> dict[str, Any]:
    sess, err = _get_session(name)
    if err or not sess:
        return {"ok": False, "tools": [], "error": err}
    try:
        res = sess.request("tools/list", {}, timeout=10.0)
        return {"ok": True, "tools": list(res.get("tools") or [])}
    except Exception as exc:
        return {"ok": False, "tools": [], "error": str(exc)}


def call_tool(name: str, tool: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    sess, err = _get_session(name)
    if err or not sess:
        return {"ok": False, "content": "", "error": err}
    try:
        res = sess.request("tools/call", {"name": tool, "arguments": arguments or {}}, timeout=15.0)
        return {"ok": True, "content": res.get("content", res)}
    except Exception as exc:
        return {"ok": False, "content": "", "error": str(exc)}


def stop_all() -> None:
    with _LOCK:
        for sess in list(_CLIENTS.values()):
            try:
                sess.stop()
            except Exception:
                pass
        _CLIENTS.clear()
