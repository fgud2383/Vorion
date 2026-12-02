"""
V.O.R.I.O.N — Proaktif Günlük Özet (Morning Brief, v2.5.0)
Günün ders/görev planını, yaklaşan sınav geri sayımlarını ve önemli notları
~30 saniyelik sesli/yazılı özet kartı olarak derler.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

from app_config import get_app_config_value
from paths import data_path


def _load_json_list(path: Path) -> list[Any]:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return []


def _format_exam_countdowns(exam_dates: list[dict[str, Any]], today: datetime.date) -> list[str]:
    out: list[str] = []
    for item in exam_dates or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        raw_date = str(item.get("date") or "").strip()
        if not name or not raw_date:
            continue
        try:
            dt = datetime.date.fromisoformat(raw_date[:10])
            days = (dt - today).days
            if days < 0:
                continue
            if days == 0:
                out.append(f"🎯 {name} sınavı BUGÜN!")
            elif days == 1:
                out.append(f"🎯 {name} sınavına yarın (1 gün kaldı).")
            else:
                out.append(f"📅 {name} sınavına {days} gün kaldı ({raw_date[:10]}).")
        except Exception:
            continue
    return out


def build_morning_brief(today: datetime.date | None = None) -> dict[str, Any]:
    """~30 saniyelik proaktif günlük özet kartı ve konuşma metni üretir."""
    now = datetime.datetime.now()
    cur_date = today or now.date()
    hour = now.hour
    greeting = "Günaydın" if hour < 12 else ("İyi günler" if hour < 18 else "İyi akşamlar")

    reminders = _load_json_list(data_path("memory", "ui_reminders.json"))
    notes = _load_json_list(data_path("memory", "quick_notes.json"))
    exam_dates = get_app_config_value("exam_dates", []) or []

    items: list[str] = []

    exam_lines = _format_exam_countdowns(exam_dates, cur_date)
    items.extend(exam_lines[:3])

    active_rems = []
    for r in reminders:
        if isinstance(r, dict):
            if r.get("done"):
                continue
            txt = str(r.get("text") or r.get("title") or "").strip()
            tm = str(r.get("time") or "").strip()
            if txt:
                active_rems.append(f"⏰ {txt}" + (f" ({tm})" if tm else ""))
        elif isinstance(r, str) and r.strip():
            active_rems.append(f"⏰ {r.strip()}")
    items.extend(active_rems[:3])

    recent_notes = []
    for n in notes[:3]:
        txt = str(n.get("text") if isinstance(n, dict) else n or "").strip()
        if txt:
            recent_notes.append(f"📝 {txt[:90]}")
    items.extend(recent_notes[:2])

    # Aralıklı Tekrar (SM-2) zamanı gelen bilgi kartları
    due_cards = []
    try:
        from services import spaced_repetition
        due_cards = spaced_repetition.get_due_cards(limit=5)
        if due_cards:
            items.append(f"🃏 Tekrar zamanı gelen {len(due_cards)} bilgi kartın var (örn. {due_cards[0].get('front', '')[:48]})")
    except Exception:
        due_cards = []

    # Yaklaşan abonelik yenilemeleri (1 gün önce / bugün)
    try:
        from services import finance_tracker
        for sub in finance_tracker.upcoming_subscriptions(cur_date)[:3]:
            items.append(f"💳 {sub['name']} aboneliği {sub['when']} yenileniyor!")
    except Exception:
        pass

    if not items:
        items.append("✨ Bugün için kayıtlı acil görev veya sınav görünmüyor. Yeni bir çalışma hedefi belirleyebilirsin.")

    spoken_parts = [f"{greeting}! Bugün {cur_date.strftime('%d.%m.%Y')}."]
    if exam_lines:
        spoken_parts.append("Yaklaşan sınavlar: " + " ".join(e.lstrip("🎯📅 ").strip() for e in exam_lines[:2]))
    if due_cards:
        spoken_parts.append(f"Aralıklı tekrar zamanı gelen {len(due_cards)} bilgi kartın hazır.")
    if active_rems:
        spoken_parts.append(f"Bekleyen {len(active_rems)} anımsatıcın var: " + ", ".join(r.lstrip("⏰ ").strip() for r in active_rems[:2]) + ".")
    if recent_notes:
        spoken_parts.append("Önemli notun: " + recent_notes[0].lstrip("📝 ").strip() + ".")
    if not (exam_lines or active_rems or recent_notes or due_cards):
        spoken_parts.append("Programın şimdilik sakin görünüyor. Hazırsan bugünkü ilk hedefle başlayalım.")

    brief_text = " ".join(spoken_parts)[:520]
    return {
        "ok": True,
        "title": f"☀️ {greeting} — Günlük Özet ({cur_date.strftime('%d.%m.%Y')})",
        "text": brief_text,
        "items": items,
        "date": cur_date.isoformat(),
    }
