"""
V.O.R.I.O.N — Zamanlanmış Rutinler (Otomasyon Kural Motoru)
Saat veya sistem olayına bağlı (örn. her gün 23:00 İndirilenleri düzenle,
pil %20 altına düşünce arka plan görevlerini duraklat, Pazartesi sabahı özet)
kuralları yönetir ve tetikler.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any, Callable

from paths import data_path

ROUTINES_FILE = data_path("memory", "scheduled_routines.json")

DEFAULT_ROUTINES: list[dict[str, Any]] = [
    {"id": "nightly_downloads", "name": "Gece İndirilenleri Düzenle", "trigger": "time", "time": "23:00", "action": "organize_downloads", "enabled": False},
    {"id": "low_battery_guard", "name": "Düşük Pil Koruması (<%20)", "trigger": "battery_low", "threshold": 20, "action": "power_save", "enabled": True},
    {"id": "monday_brief", "name": "Pazartesi Haftalık Özet", "trigger": "weekday_time", "weekday": 0, "time": "09:00", "action": "morning_brief", "enabled": True},
]


def load_routines(path: Path | None = None) -> list[dict[str, Any]]:
    p = path or ROUTINES_FILE
    try:
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, list) and d:
                return d
    except Exception:
        pass
    return [dict(r) for r in DEFAULT_ROUTINES]


def save_routines(routines: list[dict[str, Any]], path: Path | None = None) -> None:
    p = path or ROUTINES_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(routines, ensure_ascii=False, indent=2), encoding="utf-8")


def add_routine(name: str, trigger: str, action: str, *, time_str: str = "", threshold: int = 20, weekday: int | None = None, path: Path | None = None) -> dict[str, Any]:
    routines = load_routines(path)
    rec: dict[str, Any] = {
        "id": f"rt_{len(routines) + 1}_{abs(hash(name)) % 9999}",
        "name": name.strip(),
        "trigger": trigger,
        "action": action,
        "enabled": True,
    }
    if time_str:
        rec["time"] = time_str
    if trigger == "battery_low":
        rec["threshold"] = int(threshold)
    if weekday is not None:
        rec["weekday"] = int(weekday)
    routines.append(rec)
    save_routines(routines, path)
    return rec


def evaluate_due_routines(
    *,
    now: datetime.datetime | None = None,
    battery_percent: int | None = None,
    plugged_in: bool = True,
    path: Path | None = None,
    on_trigger: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Şu anki saat/pil durumuna göre tetiklenmesi gereken etkin rutinleri döndürür."""
    dt = now or datetime.datetime.now()
    hhmm = dt.strftime("%H:%M")
    triggered: list[dict[str, Any]] = []
    for r in load_routines(path):
        if not r.get("enabled", True):
            continue
        trig = r.get("trigger")
        hit = False
        if trig == "time" and r.get("time") == hhmm:
            hit = True
        elif trig == "weekday_time" and r.get("weekday") == dt.weekday() and r.get("time") == hhmm:
            hit = True
        elif trig == "battery_low" and battery_percent is not None and (not plugged_in) and battery_percent <= int(r.get("threshold", 20)):
            hit = True
        if hit:
            triggered.append(r)
            if callable(on_trigger):
                try:
                    on_trigger(r)
                except Exception:
                    pass
    return triggered
