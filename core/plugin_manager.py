"""
V.O.R.I.O.N v2.1.0 — İzin Manifestolu Modüler Eklenti (Plugin) Mimarisi
- Her eklenti için `manifest.json` içinde açık `permissions` beyanı zorunludur
  (örn: ["serial_port"], ["clipboard"], ["network"], ["files"], ["notifications"]).
- İzni olmayan bir yetenek çağrılırsa PermissionError fırlatılır ve security_audit.log'a yazılır.
- Safe Mode aktifken harici eklentiler yüklenmez.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any, Callable

from core.security_crypto import AuditLogger
from paths import data_path, resource_path

KNOWN_PERMISSIONS = frozenset({
    "serial_port",
    "clipboard",
    "network",
    "files",
    "notifications",
})


class PluginPermissionError(PermissionError):
    """Eklentinin manifest.json içinde beyan edilmemiş bir izni kullanma girişimi."""


class PluginContext:
    """Eklentilere verilen yetenek-denetimli (capability-checked) bağlam."""

    def __init__(self, registry: "PluginRegistry", plugin_name: str, permissions: set[str]):
        self._registry = registry
        self.plugin_name = plugin_name
        self.permissions = frozenset(permissions)

    def require_permission(self, perm: str):
        if perm not in self.permissions:
            self._registry.audit.write(
                "PLUGIN_DENY",
                action_id=self.plugin_name,
                status="REJECTED",
                detail=f"İzinsiz yetenek çağrısı: {perm}",
            )
            raise PluginPermissionError(
                f"Güvenlik: '{self.plugin_name}' eklentisinin '{perm}' izni manifest.json içinde tanımlı değil."
            )

    def add_tool(self, name: str, handler: Callable[..., str], required_permission: str | None = None, description: str = ""):
        def _wrapped(**kwargs):
            if required_permission:
                self.require_permission(required_permission)
            return handler(**kwargs)
        self._registry.tools[name] = _wrapped


class PluginRegistry:
    def __init__(self, audit_logger: AuditLogger | None = None):
        self.plugins: list[dict[str, Any]] = []
        self.tools: dict[str, Callable[..., str]] = {}
        self.audit = audit_logger or AuditLogger()
        self.safe_mode = False

    def add_tool(self, name: str, handler: Callable[..., str], description: str = ""):
        self.tools[name] = handler

    @staticmethod
    def _load_manifest(py_file: Path) -> dict[str, Any] | None:
        candidates = [
            py_file.parent / "manifest.json",
            py_file.with_name(f"{py_file.stem}.manifest.json"),
        ]
        for mf in candidates:
            if mf.exists() and mf.is_file():
                try:
                    data = json.loads(mf.read_text(encoding="utf-8"))
                    if isinstance(data, dict) and isinstance(data.get("permissions"), list):
                        return data
                except Exception:
                    return None
        return None

    def load_all(
        self,
        *,
        extra_dirs: list[Path] | None = None,
        safe_mode: bool = False,
        disabled_plugins: list[str] | None = None,
        watchdog=None,
    ) -> list[dict[str, Any]]:
        self.plugins.clear()
        self.tools.clear()
        self.safe_mode = bool(safe_mode)
        if self.safe_mode:
            return []

        disabled = set(disabled_plugins or [])
        dirs = extra_dirs if extra_dirs is not None else [resource_path("plugins"), data_path("plugins")]
        seen: set[str] = set()

        for pdir in dirs:
            if not pdir.exists() or not pdir.is_dir():
                continue
            entries: list[Path] = list(sorted(pdir.glob("*.py"))) + list(sorted(pdir.glob("*/plugin.py")))
            for py_file in entries:
                if py_file.name.startswith("_"):
                    continue
                pname = py_file.parent.name if py_file.name == "plugin.py" else py_file.stem
                if pname in seen or pname in disabled:
                    continue
                seen.add(pname)

                manifest = self._load_manifest(py_file)
                if not manifest:
                    self.audit.write("PLUGIN_DENY", action_id=pname, status="REJECTED", detail="manifest.json eksik veya geçersiz")
                    self.plugins.append({"name": pname, "status": "rejected", "error": "manifest.json (permissions) zorunludur."})
                    continue

                raw_perms = [str(x).strip() for x in manifest.get("permissions", [])]
                invalid_perms = [x for x in raw_perms if x not in KNOWN_PERMISSIONS]
                if invalid_perms:
                    self.audit.write("PLUGIN_DENY", action_id=pname, status="REJECTED", detail=f"Bilinmeyen izin: {invalid_perms}")
                    self.plugins.append({"name": pname, "status": "rejected", "error": f"Geçersiz izinler: {invalid_perms}"})
                    continue

                try:
                    if watchdog:
                        watchdog.record_loading_plugin(pname)
                    spec = importlib.util.spec_from_file_location(f"vorion_plugin_{pname}", py_file)
                    if not spec or not spec.loader:
                        continue
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    ctx = PluginContext(self, pname, set(raw_perms))
                    if hasattr(mod, "register") and callable(mod.register):
                        mod.register(ctx)
                    meta = {
                        "name": str(manifest.get("name") or pname),
                        "version": str(manifest.get("version") or "1.0"),
                        "permissions": raw_perms,
                        "status": "loaded",
                    }
                    self.plugins.append(meta)
                except Exception as exc:
                    self.audit.write("PLUGIN_ERR", action_id=pname, status="FAILED", detail=str(exc))
                    self.plugins.append({"name": pname, "status": "error", "error": str(exc)})
        return self.plugins

    def call_tool(self, name: str, args: dict) -> str | None:
        fn = self.tools.get(name)
        if not fn:
            return None
        try:
            return str(fn(**(args or {})))
        except PluginPermissionError as pe:
            return str(pe)
        except Exception as exc:
            return f"Eklenti hatası ({name}): {exc}"


plugin_registry = PluginRegistry()
