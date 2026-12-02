"""
V.O.R.I.O.N — Voice-to-Action (Dağınık Sesli/Yazılı Notu Görevlere Parçalama)
Uzun/dağınık bir mesajı analiz ederek içindeki:
  - Randevuları / toplantıları -> Takvim (calendar)
  - Hatırlatmaları / zamanlayıcıları -> Hatırlatıcılar (ui_reminders.json)
  - Diğer fikir / bilgi maddelerini -> Hızlı Notlar (quick_notes.json)
kartlarına otomatik olarak dağıtır.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from app_config import get_app_config_value
from paths import data_path


def _split_heuristic(raw_text: str) -> dict[str, list[dict[str, str]]]:
    """İnternet/API yokken kural tabanlı hızlı Türkçe ayrıştırma yapar."""
    calendar_items: list[dict[str, str]] = []
    reminders: list[dict[str, str]] = []
    notes: list[dict[str, str]] = []

    parts = [s.strip(" -•\t") for s in re.split(r"[\n;]+|\.\s+|\bve\s+(?=(?:yarın|bugün|saat|hatırlat|not\s+al))", raw_text, flags=re.I) if s.strip()]
    for seg in parts:
        low = seg.lower()
        tm_m = re.search(r"(\d{1,2}[:.]\d{2})", seg)
        tm = tm_m.group(1).replace(".", ":") if tm_m else ""
        if any(k in low for k in ("randevu", "toplantı", "toplanti", "sınav", "sinav", "buluşma", "bulusma", "ders var")):
            calendar_items.append({"title": seg[:100], "time": tm})
        elif any(k in low for k in ("hatırlat", "hatirlat", "unutma", "alarm", "zamanlayıcı", "sonra", "yarın", "yarin", "öde", "ode")):
            reminders.append({"text": seg[:120], "time": tm, "done": False})
        else:
            notes.append({"text": seg[:160], "ts": time.strftime("%d.%m %H:%M")})
    return {"calendar": calendar_items, "reminders": reminders, "notes": notes}


def parse_and_distribute(
    raw_text: str,
    *,
    use_ai: bool = True,
    reminders_path: Path | None = None,
    notes_path: Path | None = None,
) -> dict[str, Any]:
    """Dağınık notu parçalayıp Takvim, Hatırlatıcılar ve Hızlı Notlar'a kaydeder."""
    txt = str(raw_text or "").strip()
    if not txt:
        return {"ok": False, "error": "Dağıtılacak metin boş."}

    parsed = None
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip() if use_ai else ""
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = (
                "Aşağıdaki dağınık Türkçe sesli notu SADECE geçerli JSON olarak parçala:\n"
                '{"calendar":[{"title":"...","time":"HH:MM veya boş"}],'
                '"reminders":[{"text":"...","time":"HH:MM veya boş"}],'
                '"notes":[{"text":"..."}]}\n\nNot:\n' + txt[:3000]
            )
            resp = client.models.generate_content(model="models/gemini-2.5-flash-lite", contents=prompt)
            body = (getattr(resp, "text", None) or "").strip()
            m = re.search(r"\{.*\}", body, flags=re.S)
            if m:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict):
                    parsed = {
                        "calendar": list(obj.get("calendar") or []),
                        "reminders": list(obj.get("reminders") or []),
                        "notes": list(obj.get("notes") or []),
                    }
        except Exception:
            parsed = None

    if parsed is None:
        parsed = _split_heuristic(txt)

    rem_file = reminders_path or data_path("memory", "ui_reminders.json")
    note_file = notes_path or data_path("memory", "quick_notes.json")
    rem_file.parent.mkdir(parents=True, exist_ok=True)
    note_file.parent.mkdir(parents=True, exist_ok=True)

    # Hatırlatıcılar + Takvim öğelerini ui_reminders.json'a kaydet
    try:
        existing_rems = json.loads(rem_file.read_text(encoding="utf-8")) if rem_file.exists() else []
        if not isinstance(existing_rems, list):
            existing_rems = []
    except Exception:
        existing_rems = []
    for c in parsed["calendar"]:
        existing_rems.append({"text": f"📅 {c.get('title', '')}", "time": c.get("time", ""), "done": False})
    for r in parsed["reminders"]:
        existing_rems.append({"text": str(r.get("text") or ""), "time": r.get("time", ""), "done": False})
    rem_file.write_text(json.dumps(existing_rems[-100:], ensure_ascii=False, indent=2), encoding="utf-8")

    # Hızlı Notları quick_notes.json'a kaydet
    try:
        existing_notes = json.loads(note_file.read_text(encoding="utf-8")) if note_file.exists() else []
        if not isinstance(existing_notes, list):
            existing_notes = []
    except Exception:
        existing_notes = []
    for n in parsed["notes"]:
        existing_notes.insert(0, {"text": str(n.get("text") or ""), "ts": time.strftime("%d.%m %H:%M")})
    note_file.write_text(json.dumps(existing_notes[:100], ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "ok": True,
        "calendar_count": len(parsed["calendar"]),
        "reminders_count": len(parsed["reminders"]),
        "notes_count": len(parsed["notes"]),
        "items": parsed,
        "message": (
            f"✓ Dağıtıldı: {len(parsed['calendar'])} Takvim, "
            f"{len(parsed['reminders'])} Hatırlatıcı, {len(parsed['notes'])} Not."
        ),
    }
