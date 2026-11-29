"""
V.O.R.I.O.N — Aktif Pencere & Mod Farkındalığı
Açık olan uygulamaya göre otomatik olarak Oyun Modu, Odak Modu veya Normal Mod algılar.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Optional

GAME_KEYWORDS = (
    "valorant", "counter-strike", "cs2", "league of legends", "fortnite",
    "minecraft", "elden ring", "gta", "grand theft auto", "cyberpunk",
    "steam", "epic games", "rocket league", "apex legends", "overwatch",
    "call of duty", "warzone", "pubg", "dota", "rust", "fifa", "fc 24", "fc 25",
)

FOCUS_KEYWORDS = (
    "visual studio code", "vscode", "pycharm", "cursor", "intellij", "xcode",
    "android studio", "sublime text", "notepad++", "word", "excel", "powerpoint",
    "notion", "obsidian", "acrobat", "pdf", "overleaf", "jupyter", "matlab",
)


def classify_window_mode(title: str) -> str:
    low = (title or "").strip().lower()
    if not low:
        return "NORMAL"
    if any(k in low for k in GAME_KEYWORDS):
        return "GAMING"
    if any(k in low for k in FOCUS_KEYWORDS):
        return "FOCUS"
    return "NORMAL"


class ContextModeMonitor:
    def __init__(
        self,
        get_window_title: Callable[[], str],
        on_mode_change: Optional[Callable[[str, str], None]] = None,
        interval_sec: float = 4.0,
    ):
        self._get_title = get_window_title
        self._on_mode_change = on_mode_change
        self._interval = max(2.0, float(interval_sec))
        self._running = False
        self.current_mode = "NORMAL"
        self.enabled = True

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._loop, daemon=True, name="ContextModeMonitor").start()

    def stop(self):
        self._running = False

    def _loop(self):
        while self._running:
            try:
                if self.enabled:
                    title = self._get_title() or ""
                    new_mode = classify_window_mode(title)
                    if new_mode != self.current_mode:
                        self.current_mode = new_mode
                        if self._on_mode_change:
                            self._on_mode_change(new_mode, title)
            except Exception:
                pass
            time.sleep(self._interval)
