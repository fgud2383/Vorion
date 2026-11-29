"""
Kaynak (resource) ve kalicı veri (data) dizinlerini ayiran ortak modul.

PyInstaller ile tek-dosya .exe olarak paketlenince uygulama her acilista
kendini gecici bir klasore acar (sys._MEIPASS) — o klasor kapanista silinir.
Bu yuzden hafiza / sifreli kayitlar / api anahtari gibi KALICI olmasi gereken
veriler oraya degil, Windows'ta %LOCALAPPDATA%\\VORION klasorune yazilir.
Kaynaklar (fontlar, ikonlar, sfx, prompt.txt) ise MEIPASS icinden okunur.

Gelistirme ortaminda (setup.bat / BASLAT.bat ile calisirken) hicbir sey
degismez: hem kaynaklar hem veri proje klasorunun icinde kalir.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_dir() -> Path:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return _PROJECT_ROOT


def _migrate_legacy(old: Path, new: Path) -> None:
    """Eski JARVIS klasorundeki hafiza / API anahtari yeni VORION klasorune tasinir."""
    try:
        if old.exists() and not new.exists():
            try:
                old.rename(new)
            except OSError:
                shutil.copytree(old, new)
    except Exception:
        pass


def app_data_dir() -> Path:
    if is_frozen():
        if sys.platform.startswith("win"):
            base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home())
            d = Path(base) / "VORION"
            legacy = Path(base) / "JARVIS"
        elif sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support"
            d = base / "VORION"
            legacy = base / "JARVIS"
        else:
            d = Path.home() / ".vorion"
            legacy = Path.home() / ".jarvis"
        _migrate_legacy(legacy, d)
    else:
        d = _PROJECT_ROOT
    d.mkdir(parents=True, exist_ok=True)
    return d


def resource_path(*parts: str) -> Path:
    return resource_dir().joinpath(*parts)


def data_path(*parts: str) -> Path:
    return app_data_dir().joinpath(*parts)
