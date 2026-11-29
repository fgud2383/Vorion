"""
V.O.R.I.O.N — Modüler Eklenti (Plugin) Mimarisi
`plugins/` klasöründeki bağımsız Python eklentilerini otomatik keşfeder ve araçlarını kaydeder.
Her eklenti şu arayüzü sunabilir:
  PLUGIN_META = {"name": "...", "version": "1.0", "description": "..."}
  def register(registry): registry.add_tool(name, handler, description="...")
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Callable

from paths import data_path, resource_path


class PluginRegistry:
    def __init__(self):
        self.plugins: list[dict[str, Any]] = []
        self.tools: dict[str, Callable[..., str]] = {}

    def add_tool(self, name: str, handler: Callable[..., str], description: str = ""):
        self.tools[name] = handler

    def load_all(self) -> list[dict[str, Any]]:
        self.plugins.clear()
        self.tools.clear()
        dirs = [resource_path("plugins"), data_path("plugins")]
        seen: set[str] = set()
        for pdir in dirs:
            if not pdir.exists() or not pdir.is_dir():
                continue
            for py_file in sorted(pdir.glob("*.py")):
                if py_file.name.startswith("_") or py_file.stem in seen:
                    continue
                seen.add(py_file.stem)
                try:
                    spec = importlib.util.spec_from_file_location(f"vorion_plugin_{py_file.stem}", py_file)
                    if not spec or not spec.loader:
                        continue
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    meta = getattr(mod, "PLUGIN_META", {"name": py_file.stem, "version": "1.0", "description": ""})
                    if hasattr(mod, "register") and callable(mod.register):
                        mod.register(self)
                    self.plugins.append(dict(meta))
                except Exception as exc:
                    self.plugins.append({"name": py_file.stem, "error": str(exc)})
        return self.plugins

    def call_tool(self, name: str, args: dict) -> str | None:
        fn = self.tools.get(name)
        if not fn:
            return None
        try:
            return str(fn(**(args or {})))
        except Exception as exc:
            return f"Eklenti hatası ({name}): {exc}"


plugin_registry = PluginRegistry()
