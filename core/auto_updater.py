"""
V.O.R.I.O.N — Otomatik Güncelleme (GitHub Releases Auto-Updater)
Açılışta GitHub Releases API üzerinden yeni sürüm kontrolü yapar ve indirip kurulumu başlatabilir.
"""

from __future__ import annotations

import json
import os
import ssl
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

APP_VERSION = "2.0.0"
GITHUB_REPO = "fgud2383/Vorion"


def _parse_ver(v: str) -> tuple[int, ...]:
    clean = (v or "0.0.0").strip().lstrip("vV")
    parts = []
    for tok in clean.split("."):
        num = "".join(ch for ch in tok if ch.isdigit())
        parts.append(int(num) if num else 0)
    return tuple(parts or [0])


def _fetch_json(url: str, timeout: int = 10) -> dict:
    for ctx in (None, ssl._create_unverified_context()):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": f"VORION/{APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            continue
    return {}


def check_for_updates() -> dict:
    """Yeni sürüm varsa bilgilerini döndürür."""
    data = _fetch_json(f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest")
    if not data:
        return {"available": False, "current": APP_VERSION, "latest": APP_VERSION}
    tag = str(data.get("tag_name") or APP_VERSION)
    is_newer = _parse_ver(tag) > _parse_ver(APP_VERSION)
    asset_url = ""
    target_ext = ".dmg" if sys.platform == "darwin" else ".exe"
    for asset in (data.get("assets") or []):
        name = str(asset.get("name") or "")
        if name.lower().endswith(target_ext):
            asset_url = str(asset.get("browser_download_url") or "")
            break
    return {
        "available": is_newer,
        "current": APP_VERSION,
        "latest": tag.lstrip("vV"),
        "release_url": str(data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases"),
        "download_url": asset_url,
        "notes": str(data.get("body") or "")[:400],
    }


def download_and_launch_installer(download_url: str) -> tuple[bool, str]:
    if not download_url:
        return False, "İndirme bağlantısı bulunamadı."
    ext = ".dmg" if sys.platform == "darwin" else ".exe"
    dst = Path(tempfile.gettempdir()) / f"VORION-Update{ext}"
    for ctx in (None, ssl._create_unverified_context()):
        try:
            req = urllib.request.Request(download_url, headers={"User-Agent": f"VORION/{APP_VERSION}"})
            with urllib.request.urlopen(req, timeout=120, context=ctx) as resp, open(dst, "wb") as out:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
            if sys.platform.startswith("win"):
                os.startfile(str(dst))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(dst)])
            return True, f"Güncelleme indirildi ve başlatıldı: {dst.name}"
        except Exception:
            continue
    return False, "Güncelleme indirilemedi."
