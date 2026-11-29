"""
V.O.R.I.O.N — Özel Makrolar (Rutine Bağlı Çoklu Komutlar)
Tek bir sesli veya yazılı komutla birden fazla uygulamayı, web sitesini ve medya aksiyonunu başlatır.
"""

from __future__ import annotations

import json
import webbrowser
from pathlib import Path

from actions.media import control_media
from actions.open_app import open_app
from paths import data_path

MACROS_PATH = data_path("config", "macros.json")

DEFAULT_MACROS = {
    "çalışma modu": {
        "aliases": ["çalışma modunu başlat", "calisma modu", "ders modu", "kodlama modu"],
        "steps": [
            {"type": "app", "value": "vscode"},
            {"type": "url", "value": "https://aistudio.google.com/"},
            {"type": "media", "value": "play"},
        ],
        "description": "VS Code'u açar, çalışma sayfasını başlatır ve müziği devam ettirir.",
    },
    "oyun modu": {
        "aliases": ["oyun modunu başlat", "oyun modunu aç", "gaming mode"],
        "steps": [
            {"type": "app", "value": "discord"},
            {"type": "app", "value": "spotify"},
        ],
        "description": "Discord ve Spotify'ı açar.",
    },
    "günaydın": {
        "aliases": ["günaydın rutini", "gunaydin"],
        "steps": [
            {"type": "url", "value": "https://calendar.google.com/"},
            {"type": "media", "value": "play"},
        ],
        "description": "Google Takvim'i açar ve müziği başlatır.",
    },
}


def load_macros() -> dict:
    macros = dict(DEFAULT_MACROS)
    try:
        if MACROS_PATH.exists():
            raw = json.loads(MACROS_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                macros.update(raw)
    except Exception:
        pass
    return macros


def save_macro(name: str, steps: list[dict], description: str = "", aliases: list[str] | None = None) -> str:
    key = (name or "").strip().lower()
    if not key:
        return "Makro adı belirtilmedi."
    macros = load_macros()
    macros[key] = {
        "aliases": aliases or [key],
        "steps": steps or [],
        "description": description or f"{name} rutini",
    }
    MACROS_PATH.parent.mkdir(parents=True, exist_ok=True)
    MACROS_PATH.write_text(json.dumps(macros, indent=2, ensure_ascii=False), encoding="utf-8")
    return f"'{name}' makrosu kaydedildi ({len(steps or [])} adım)."


def list_macros() -> str:
    macros = load_macros()
    lines = [f"- {k}: {v.get('description', '')}" for k, v in macros.items()]
    return "Kayıtlı makrolar:\n" + "\n".join(lines)


def run_macro(query: str) -> str | None:
    low = (query or "").strip().lower()
    if not low:
        return None
    macros = load_macros()
    matched_key = None
    for k, data in macros.items():
        if k in low or any(a.lower() in low for a in (data.get("aliases") or [])):
            matched_key = k
            break
    if not matched_key:
        return None
    steps = macros[matched_key].get("steps") or []
    results = []
    for step in steps:
        stype = str(step.get("type", "")).lower()
        val = str(step.get("value", "")).strip()
        if stype == "app" and val:
            results.append(open_app(val))
        elif stype == "url" and val:
            webbrowser.open(val)
            results.append(f"Sayfa açıldı: {val}")
        elif stype == "media" and val:
            results.append(control_media(val))
    return f"'{matched_key}' makrosu çalıştırıldı: " + " | ".join(results)
