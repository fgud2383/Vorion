"""
V.O.R.I.O.N v2.1.0 — Aynı Odada Çift Uyanma (Dual Wake-Word) Önleyici
PC'nin son 2 dakika içinde aktif kullanılıp kullanılmadığını (fare/klavye hareketi)
ölçer. PC çevrimiçi ve aktifken Android tarafı sesli uyandırmayı otomatik pasife alır;
PC kilitlendiğinde/boşta kaldığında veya kapandığında Android devralır.
"""

from __future__ import annotations

import ctypes
import subprocess
import sys
from ctypes import wintypes

DEFAULT_ACTIVE_THRESHOLD_SEC = 120.0


class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD),
    ]


def get_pc_idle_seconds() -> float:
    """Son fare/klavye hareketinden bu yana geçen saniye süresini döndürür."""
    if sys.platform.startswith("win"):
        try:
            lii = _LASTINPUTINFO()
            lii.cbSize = ctypes.sizeof(_LASTINPUTINFO)
            if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
                tick = ctypes.windll.kernel32.GetTickCount()
                elapsed_ms = (tick - lii.dwTime) & 0xFFFFFFFF
                return elapsed_ms / 1000.0
        except Exception:
            return 0.0
    elif sys.platform == "darwin":
        try:
            out = subprocess.check_output(
                ["ioreg", "-c", "IOHIDSystem"], text=True, timeout=2
            )
            for line in out.splitlines():
                if "HIDIdleTime" in line and "=" in line:
                    ns = int(line.split("=")[-1].strip())
                    return ns / 1_000_000_000.0
        except Exception:
            return 0.0
    return 0.0


def is_pc_actively_used(threshold_sec: float = DEFAULT_ACTIVE_THRESHOLD_SEC, idle_override: float | None = None) -> bool:
    idle = idle_override if idle_override is not None else get_pc_idle_seconds()
    return idle < float(threshold_sec)


def should_android_suppress_wake_word(pc_online: bool, pc_active_recently: bool, pc_locked: bool = False) -> bool:
    """True dönerse Android sesli uyandırmayı pasife almalıdır (çift uyanma önleme)."""
    return bool(pc_online and pc_active_recently and not pc_locked)
