"""
V.O.R.I.O.N — Çalışma Alanları (Workspaces) & Akıllı Pencere Yerleşimi
- Profiller: Okul, Proje/Atölye, Kişisel (her biri kendi teması, Mini RAG klasörleri,
  hafıza etiketi ve not profiliyle kaydedilir).
- "Çalışma düzenini kur": Windows Win32 API (ctypes.windll.user32) ile açık pencereleri
  ekranın sol/sağ/çeyrek bölgelerine güvenli şekilde yerleştirir (shell=False).
"""

from __future__ import annotations

import ctypes
import sys
from typing import Any

from app_config import get_app_config_value, save_app_config

DEFAULT_WORKSPACES: dict[str, dict[str, Any]] = {
    "okul": {
        "name": "Okul & Ders",
        "theme": "sepia",
        "expert_mode": "study_coach",
        "rag_folders": ["Documents", "Desktop"],
        "apps": ["code", "chrome", "msedge"],
    },
    "proje": {
        "name": "Proje / Atölye",
        "theme": "obsidian",
        "expert_mode": "engineering",
        "rag_folders": ["Documents"],
        "apps": ["code", "windowsterminal", "chrome"],
    },
    "kisisel": {
        "name": "Kişisel",
        "theme": "amoled",
        "expert_mode": "auto",
        "rag_folders": ["Documents"],
        "apps": ["chrome", "spotify"],
    },
}


def list_workspaces() -> dict[str, dict[str, Any]]:
    custom = get_app_config_value("workspaces_custom", {}) or {}
    merged = {k: dict(v) for k, v in DEFAULT_WORKSPACES.items()}
    if isinstance(custom, dict):
        for k, v in custom.items():
            if isinstance(v, dict):
                merged[k] = {**merged.get(k, {}), **v}
    return merged


def get_active_workspace() -> dict[str, Any]:
    wid = str(get_app_config_value("active_workspace", "kisisel") or "kisisel").lower()
    ws = list_workspaces()
    if wid not in ws:
        wid = "kisisel"
    return {"id": wid, **ws[wid]}


def switch_workspace(workspace_id: str) -> dict[str, Any]:
    wid = str(workspace_id or "").strip().lower()
    alias = {"okul": "okul", "ders": "okul", "school": "okul", "proje": "proje", "atölye": "proje", "atolye": "proje", "kişisel": "kisisel", "kisisel": "kisisel"}
    wid = alias.get(wid, wid)
    ws = list_workspaces()
    if wid not in ws:
        return {"ok": False, "error": f"Bilinmeyen çalışma alanı: {workspace_id}. (okul, proje, kisisel)"}
    profile = ws[wid]
    save_app_config({
        "active_workspace": wid,
        "desktop_theme": profile.get("theme", "obsidian"),
        "expert_mode": profile.get("expert_mode", "auto"),
    })
    return {"ok": True, "id": wid, "profile": profile, "message": f"Çalışma alanı → {profile['name']} (Tema: {profile.get('theme')})"}


def arrange_workspace_windows(layout: str = "split") -> dict[str, Any]:
    """
    Açık üst-düzey uygulama pencerelerini ekranın sol/sağ veya çeyrek bölgelerine yerleştirir.
    layout: 'split' (2 pencere sol/sağ) | 'quad' (4 pencere çeyrek)
    """
    if not sys.platform.startswith("win"):
        return {"ok": False, "message": "Akıllı pencere yerleşimi şu an yalnızca Windows'ta desteklenir."}
    try:
        user32 = ctypes.windll.user32
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1) - 48  # görev çubuğu payı
        hwnds: list[tuple[int, str]] = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def _enum_cb(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
            if title and title not in ("Program Manager", "Settings") and "V.O.R.I.O.N" not in title:
                hwnds.append((hwnd, title))
            return True

        user32.EnumWindows(_enum_cb, 0)
        if not hwnds:
            return {"ok": False, "message": "Yerleştirilecek açık uygulama penceresi bulunamadı."}

        if layout == "quad" and len(hwnds) >= 3:
            boxes = [
                (0, 0, sw // 2, sh // 2),
                (sw // 2, 0, sw // 2, sh // 2),
                (0, sh // 2, sw // 2, sh // 2),
                (sw // 2, sh // 2, sw // 2, sh // 2),
            ]
        else:
            boxes = [
                (0, 0, sw // 2, sh),
                (sw // 2, 0, sw // 2, sh),
            ]

        arranged = []
        for (hwnd, title), (x, y, w, h) in zip(hwnds[: len(boxes)], boxes):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.MoveWindow(hwnd, int(x), int(y), int(w), int(h), True)
            arranged.append(title[:40])

        return {"ok": True, "arranged": arranged, "message": f"✓ {len(arranged)} pencere çalışma düzenine yerleştirildi."}
    except Exception as exc:
        return {"ok": False, "message": f"Pencere yerleşimi başarısız: {exc}"}
