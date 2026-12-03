"""
V.O.R.I.O.N — Sessiz Otomatik Güncelleme Kontrolcüsü (v2.5.0)
GitHub Releases API üzerinden yeni sürüm kontrolü yapar; arayüzü bloklamaz.
"""

from __future__ import annotations

import json
import ssl
import urllib.request
from typing import Any

GITHUB_RELEASES_API = "https://api.github.com/repos/fgud2383/Vorion/releases?per_page=10"
GITHUB_LATEST_RELEASE_API = GITHUB_RELEASES_API


def _parse_version(ver: str) -> tuple[int, ...]:
    clean = str(ver or "0.0.0").strip().lstrip("vV")
    nums: list[int] = []
    for part in clean.split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:4])


def _fetch_latest_json(timeout: float = 6.0) -> dict[str, Any]:
    """Demo (prerelease) dahil en yüksek sürümlü taslak-olmayan GitHub sürümünü getirir."""
    req = urllib.request.Request(
        GITHUB_RELEASES_API,
        headers={
            "User-Agent": "VORION-UpdateChecker/3.6",
            "Accept": "application/vnd.github+json",
        },
    )
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        parsed = json.loads(resp.read(1_000_000).decode("utf-8", errors="replace"))
    if isinstance(parsed, dict):
        return parsed
    if isinstance(parsed, list):
        candidates = [r for r in parsed if isinstance(r, dict) and not r.get("draft")]
        if candidates:
            candidates.sort(key=lambda r: _parse_version(str(r.get("tag_name") or "")), reverse=True)
            return candidates[0]
    return {}


def check_latest(current_version: str) -> dict[str, Any]:
    """GitHub Releases API üzerinden (Demo sürümler dahil) en yeni sürümü kontrol eder."""
    try:
        data = _fetch_latest_json(timeout=6.0)
        latest = str(data.get("tag_name") or "").strip().lstrip("vV")
        title = str(data.get("name") or f"V.O.R.I.O.N v{latest}").strip()
        html_url = str(data.get("html_url") or "https://github.com/fgud2383/Vorion/releases").strip()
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

        update_available = bool(latest) and _parse_version(latest) > _parse_version(current_version)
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
            "url": "https://github.com/fgud2383/Vorion/releases",
            "download_url_windows": "",
            "notes": "",
            "error": str(exc),
        }
