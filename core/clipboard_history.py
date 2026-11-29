"""
V.O.R.I.O.N v2.0 — Akıllı Pano Geçmişi (Hassas Veri Filtreli — Son 20 Kayıt)
API anahtarları, JWT tokenlar, kredi kartları ve parola benzeri hassas dizeleri otomatik filtreler.
"""

from __future__ import annotations

import re
import threading
import time
from collections import deque
from typing import Optional

_SENSITIVE_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z\-_]{25,}"),                   # Google / Gemini API key
    re.compile(r"sk-[0-9A-Za-z]{20,}"),                       # OpenAI / Anthropic key
    re.compile(r"gh[pousr]_[0-9A-Za-z]{20,}"),                # GitHub token
    re.compile(r"eyJ[A-Za-z0-9\-_]+\.eyJ[A-Za-z0-9\-_]+\."),  # JWT token
    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),                   # Kredi kartı benzeri 13-19 rakam
    re.compile(r"(?i)(password|parola|sifre|secret|api[_-]?key)\s*[:=]\s*\S+"),
    re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----"),
)


def looks_sensitive(text: str) -> bool:
    s = (text or "").strip()
    if not s:
        return False
    return any(p.search(s) for p in _SENSITIVE_PATTERNS)


class SmartClipboardHistory:
    def __init__(self, maxlen: int = 20, filter_sensitive: bool = True):
        self.filter_sensitive = filter_sensitive
        self._items: deque[dict] = deque(maxlen=maxlen)
        self._lock = threading.Lock()
        self._running = False
        self._last_seen = ""

    def record(self, text: str) -> bool:
        clean = (text or "").strip()
        if not clean or len(clean) > 4000:
            return False
        if self.filter_sensitive and looks_sensitive(clean):
            return False
        with self._lock:
            if self._items and self._items[0]["text"] == clean:
                return False
            self._items.appendleft({
                "text": clean,
                "is_url": clean.startswith(("http://", "https://")),
                "ts": time.strftime("%H:%M:%S"),
            })
        return True

    def list_items(self) -> list[dict]:
        with self._lock:
            return list(self._items)

    def find_latest(self, kind: str = "any", keyword: str = "") -> Optional[str]:
        kw = (keyword or "").strip().lower()
        with self._lock:
            for item in self._items:
                if kind == "url" and not item["is_url"]:
                    continue
                if kw and kw not in item["text"].lower():
                    continue
                return item["text"]
        return None

    def start(self, interval_sec: float = 2.0):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._loop, args=(interval_sec,), daemon=True, name="ClipboardHistory").start()

    def stop(self):
        self._running = False

    def _loop(self, interval_sec: float):
        while self._running:
            try:
                import pyperclip
                val = pyperclip.paste() or ""
                if val and val != self._last_seen:
                    self._last_seen = val
                    self.record(val)
            except Exception:
                pass
            time.sleep(interval_sec)
