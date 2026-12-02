"""
V.O.R.I.O.N — Steam Kütüphane Tarayıcı & Oyun Güncelleme Yöneticisi
Kurulu Steam kütüphanelerini (`libraryfolders.vdf` ve `appmanifest_*.acf`)
tarayarak oyun adını AppID ile eşleştirir ve resmi `steam://` protokolüyle
oyunu güncelleme / doğrulama kuyruğuna alır (shell=False).
"""

from __future__ import annotations

import os
import re
import sys
import webbrowser
from pathlib import Path
from typing import Any


def _find_steam_root() -> Path | None:
    if sys.platform.startswith("win"):
        try:
            import winreg
            for hive, sub in (
                (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
            ):
                try:
                    with winreg.OpenKey(hive, sub) as k:
                        val, _ = winreg.QueryValueEx(k, "SteamPath")
                        if val and Path(val).exists():
                            return Path(val)
                except OSError:
                    continue
        except Exception:
            pass
        for cand in (
            Path(r"C:\Program Files (x86)\Steam"),
            Path(r"C:\Program Files\Steam"),
            Path(r"D:\Steam"),
        ):
            if cand.exists():
                return cand
    return None


def _get_library_folders(steam_root: Path | None = None) -> list[Path]:
    root = steam_root or _find_steam_root()
    if not root:
        return []
    libs = [root]
    vdf = root / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        try:
            txt = vdf.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                p = Path(m.group(1).replace("\\\\", "\\"))
                if p.exists() and p not in libs:
                    libs.append(p)
        except Exception:
            pass
    return libs


def list_installed_games(steam_root: Path | None = None) -> list[dict[str, str]]:
    """Tüm Steam kütüphanelerindeki kurulu oyunların {appid, name} listesini döndürür."""
    games: list[dict[str, str]] = []
    seen: set[str] = set()
    for lib in _get_library_folders(steam_root):
        sa = lib / "steamapps"
        if not sa.exists():
            continue
        for acf in sa.glob("appmanifest_*.acf"):
            try:
                txt = acf.read_text(encoding="utf-8", errors="ignore")
                aid_m = re.search(r'"appid"\s+"(\d+)"', txt)
                name_m = re.search(r'"name"\s+"([^"]+)"', txt)
                if aid_m and name_m:
                    aid = aid_m.group(1)
                    if aid not in seen:
                        seen.add(aid)
                        games.append({"appid": aid, "name": name_m.group(1).strip()})
            except Exception:
                continue
    return games


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9çğıöşü]", "", (s or "").lower())


def find_game(query: str, games: list[dict[str, str]] | None = None) -> dict[str, str] | None:
    """Türkçe ekleri ('rob run'ı', 'cs2 yi') temizleyerek en yakın Steam oyununu bulur."""
    raw = re.sub(r"['’](?:ı|i|u|ü|yı|yi|yu|yü)\b", "", str(query or "").strip(), flags=re.I)
    raw = re.sub(r"\s+(?:ı|i|u|ü)$", "", raw, flags=re.I).strip()
    qn = _norm(raw)
    if not qn:
        return None
    pool = games if games is not None else list_installed_games()
    # 1. Tam eşleşme
    for g in pool:
        if _norm(g["name"]) == qn:
            return g
    # 2. İçerme eşleşmesi
    for g in pool:
        gn = _norm(g["name"])
        if qn in gn or gn in qn:
            return g
    # 3. Kelime örtüşmesi
    q_words = [w for w in re.findall(r"[a-z0-9]+", raw.lower()) if len(w) >= 2]
    best = None
    best_score = 0
    for g in pool:
        gl = g["name"].lower()
        sc = sum(1 for w in q_words if w in gl)
        if sc > best_score:
            best_score = sc
            best = g
    return best if best_score > 0 else None


def update_steam_game(game_query: str) -> dict[str, Any]:
    """Steam'deki belirtilen oyunu güncelleme/doğrulama kuyruğuna alıp indirmeleri açar."""
    game = find_game(game_query)
    if not game:
        # Oyun bulunamadıysa yine de Steam İndirmeler sayfasını aç
        try:
            if sys.platform.startswith("win"):
                os.startfile("steam://open/downloads")
            else:
                webbrowser.open("steam://open/downloads")
        except Exception:
            pass
        return {
            "ok": False,
            "message": f"'{game_query}' Steam kütüphanende bulunamadı; Steam İndirmeler sayfasını açtım.",
        }

    appid = game["appid"]
    name = game["name"]
    uri = f"steam://validate/{appid}"
    try:
        if sys.platform.startswith("win"):
            os.startfile(uri)
            os.startfile("steam://open/downloads")
        else:
            webbrowser.open(uri)
        return {
            "ok": True,
            "appid": appid,
            "name": name,
            "message": f"🎮 Steam'de '{name}' (AppID {appid}) güncelleme/doğrulama başlatıldı ve İndirmeler açıldı.",
        }
    except Exception as exc:
        return {"ok": False, "message": f"Steam güncelleme komutu gönderilemedi: {exc}"}
