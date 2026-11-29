"""
V.O.R.I.O.N v2.0 — JSON Tabanlı Değiştirilebilir Tema Motoru
`themes/*.json` dosyalarından Siberpunk, Minimal Karanlık, Retro Terminal ve Obsidian Amber temalarını yükler.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app_config import get_app_config_value, save_app_config
from paths import resource_path

DEFAULT_THEMES: dict[str, dict[str, Any]] = {
    "obsidian_amber": {
        "name": "Obsidian Amber (Varsayılan)",
        "bg": "#050608",
        "panel": "#0A0C10",
        "card": "#0D1016",
        "border": "#1D212B",
        "primary": "#F5A11C",
        "accent": "#FFC857",
        "text": "#F3F4F6",
        "subtext": "#8B93A5",
    },
    "cyberpunk_neon": {
        "name": "Siberpunk Neon",
        "bg": "#070412",
        "panel": "#100824",
        "card": "#160B30",
        "border": "#311B5E",
        "primary": "#FF2E93",
        "accent": "#00F5FF",
        "text": "#F8FAFC",
        "subtext": "#A78BFA",
    },
    "minimal_dark": {
        "name": "Minimal Karanlık",
        "bg": "#0B0B0D",
        "panel": "#121216",
        "card": "#18181D",
        "border": "#27272F",
        "primary": "#E5E7EB",
        "accent": "#9CA3AF",
        "text": "#F9FAFB",
        "subtext": "#71717A",
    },
    "retro_terminal": {
        "name": "Retro Terminal",
        "bg": "#030A04",
        "panel": "#061408",
        "card": "#091D0C",
        "border": "#14421C",
        "primary": "#22C55E",
        "accent": "#4ADE80",
        "text": "#DCFCE7",
        "subtext": "#4D7C5A",
    },
}


def list_themes() -> dict[str, dict[str, Any]]:
    themes = {k: dict(v) for k, v in DEFAULT_THEMES.items()}
    tdir = resource_path("themes")
    if tdir.exists() and tdir.is_dir():
        for jf in sorted(tdir.glob("*.json")):
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(data, dict) and "bg" in data and "primary" in data:
                    themes[jf.stem] = data
            except Exception:
                pass
    return themes


def get_active_theme() -> tuple[str, dict[str, Any]]:
    themes = list_themes()
    key = str(get_app_config_value("ui_theme", "obsidian_amber") or "obsidian_amber").strip()
    if key not in themes:
        key = "obsidian_amber"
    return key, themes[key]


def set_active_theme(theme_key: str) -> tuple[bool, str]:
    themes = list_themes()
    if theme_key not in themes:
        return False, f"Tema bulunamadı: {theme_key}"
    save_app_config({"ui_theme": theme_key})
    return True, f"Tema kaydedildi: {themes[theme_key].get('name', theme_key)} (yeniden açılışta tam uygulanır)."
