"""
V.O.R.I.O.N — Sessiz Otomatik Güncelleme Kontrolcüsü (v4.2)
GitHub Releases API + Limitsiz Atom XML yedeği üzerinden yeni sürüm kontrolü yapar;
yalnızca hedef kurulum dosyası (.exe/.dmg) yayında olduğunda bildirim üretir.
"""

from __future__ import annotations

import sys
from typing import Any

from core import auto_updater

GITHUB_RELEASES_API = f"https://api.github.com/repos/{auto_updater.GITHUB_REPO}/releases?per_page=10"
GITHUB_LATEST_RELEASE_API = GITHUB_RELEASES_API


def _parse_version(ver: str) -> tuple[int, ...]:
    return auto_updater._parse_ver(ver)


def _fetch_latest_json(timeout: float = 8.0) -> dict[str, Any]:
    """Demo (prerelease) dahil en yüksek sürümlü GitHub sürümünü getirir (API + Atom XML yedekli)."""
    return auto_updater._fetch_latest_release_entry()


def check_latest(current_version: str) -> dict[str, Any]:
    """GitHub Releases API (veya 403 hız sınırında Atom XML) üzerinden en yeni hazır sürümü kontrol eder."""
    try:
        data = _fetch_latest_json(timeout=8.0)
        latest = str(data.get("tag_name") or "").strip().lstrip("vV")
        title = str(data.get("name") or f"V.O.R.I.O.N v{latest}").strip()
        html_url = str(data.get("html_url") or f"https://github.com/{auto_updater.GITHUB_REPO}/releases").strip()
        notes = str(data.get("body") or "").strip()[:1800]

        win_url = ""
        apk_url = ""
        dmg_url = ""
        sums_url = ""
        win_name = ""
        dmg_name = ""
        for asset in data.get("assets") or []:
            name = str(asset.get("name") or "")
            dl = str(asset.get("browser_download_url") or "")
            low = name.lower()
            if name == "SHA256SUMS.txt":
                sums_url = dl
            elif low.endswith(".exe"):
                win_url = dl
                win_name = name
            elif low.endswith(".apk"):
                apk_url = dl
            elif low.endswith(".dmg"):
                dmg_url = dl
                dmg_name = name

        has_platform_binary = bool(dmg_url) if sys.platform == "darwin" else bool(win_url)
        update_available = (
            bool(latest)
            and _parse_version(latest) > _parse_version(current_version)
            and has_platform_binary
        )
        return {
            "ok": True,
            "update_available": update_available,
            "current": str(current_version or ""),
            "latest": latest or str(current_version or ""),
            "title": title,
            "prerelease": bool(data.get("prerelease", False)),
            "url": html_url,
            "download_url_windows": win_url or html_url,
            "download_url_android": apk_url or html_url,
            "download_url_macos": dmg_url or html_url,
            "asset_name_windows": win_name,
            "asset_name_macos": dmg_name,
            "sha256sums_url": sums_url,
            "notes": notes,
        }
    except Exception as exc:
        return {
            "ok": False,
            "update_available": False,
            "current": str(current_version or ""),
            "latest": str(current_version or ""),
            "url": f"https://github.com/{auto_updater.GITHUB_REPO}/releases",
            "download_url_windows": "",
            "notes": "",
            "error": str(exc),
        }
