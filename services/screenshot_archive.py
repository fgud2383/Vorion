"""
V.O.R.I.O.N — Görsel Ekran Görüntüsü Arşivi & Semantik Arama
Önemli ekran görüntülerini otomatik kısa Türkçe açıklama ve anahtar etiketlerle
yerel arşive (data/screenshot_archive) kaydeder; doğal dil sorgusuyla
("Geçen ay aldığım devre şeması ekran görüntüsünü aç") en ilgili görseli bulur.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from app_config import get_app_config_value
from paths import data_path

ARCHIVE_DIR = data_path("screenshot_archive")
INDEX_FILE = ARCHIVE_DIR / "index.json"


def _load_index(index_path: Path | None = None) -> list[dict[str, Any]]:
    p = index_path or INDEX_FILE
    try:
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, list):
                return d
    except Exception:
        pass
    return []


def _save_index(items: list[dict[str, Any]], index_path: Path | None = None) -> None:
    p = index_path or INDEX_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def _describe_image_with_gemini(jpg_bytes: bytes) -> tuple[str, list[str]]:
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        return "Ekran görüntüsü", ["ekran"]
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        prompt = (
            "Bu ekran görüntüsünü tek cümleyle Türkçe özetle ve 5 adet virgülle ayrılmış arama etiketi ver. "
            'Yalnızca JSON döndür: {"description":"...","tags":["...","..."]}'
        )
        resp = client.models.generate_content(
            model="models/gemini-2.5-flash-lite",
            contents=[types.Part.from_text(text=prompt), types.Part.from_bytes(data=jpg_bytes, mime_type="image/jpeg")],
        )
        raw = (getattr(resp, "text", None) or "").strip()
        m = re.search(r"\{.*\}", raw, flags=re.S)
        if m:
            obj = json.loads(m.group(0))
            return str(obj.get("description") or "Ekran görüntüsü"), [str(t).lower() for t in (obj.get("tags") or [])]
    except Exception:
        pass
    return "Ekran görüntüsü", ["ekran"]


def archive_screenshot(
    jpg_bytes: bytes,
    *,
    description: str = "",
    tags: list[str] | None = None,
    archive_dir: Path | None = None,
    use_ai: bool = True,
) -> dict[str, Any]:
    """Ekran görüntüsünü yerel arşive kaydedip semantik dizine ekler."""
    adir = archive_dir or ARCHIVE_DIR
    adir.mkdir(parents=True, exist_ok=True)
    idx_file = adir / "index.json"
    ts = int(time.time())
    fname = f"shot_{time.strftime('%Y%m%d_%H%M%S')}_{ts % 1000}.jpg"
    fpath = adir / fname
    fpath.write_bytes(jpg_bytes)

    desc = description.strip()
    tlist = [str(t).strip().lower() for t in (tags or []) if str(t).strip()]
    if not desc and use_ai:
        desc, ai_tags = _describe_image_with_gemini(jpg_bytes)
        tlist = list(dict.fromkeys(tlist + ai_tags))
    if not desc:
        desc = f"Ekran görüntüsü ({time.strftime('%d.%m.%Y %H:%M')})"

    rec = {
        "id": f"shot_{ts}",
        "filename": fname,
        "path": str(fpath),
        "description": desc,
        "tags": tlist,
        "created_at": ts,
        "date": time.strftime("%Y-%m-%d %H:%M"),
    }
    items = _load_index(idx_file)
    items.insert(0, rec)
    _save_index(items[:300], idx_file)
    return {"ok": True, "record": rec, "message": f"📸 Ekran görüntüsü arşivlendi: {desc[:60]}"}


def search_screenshots(query: str, *, limit: int = 5, archive_dir: Path | None = None) -> list[dict[str, Any]]:
    """Açıklama ve etiketler üzerinde Türkçe semantik/anahtar kelime eşleştirme yapar."""
    adir = archive_dir or ARCHIVE_DIR
    items = _load_index(adir / "index.json")
    q_tokens = [w for w in re.findall(r"[a-zçğıöşü0-9]+", str(query or "").lower()) if len(w) >= 2]
    if not q_tokens:
        return items[:limit]

    scored: list[tuple[int, dict[str, Any]]] = []
    for it in items:
        hay = (str(it.get("description") or "") + " " + " ".join(it.get("tags") or []) + " " + str(it.get("date") or "")).lower()
        score = sum(3 if tok in (it.get("tags") or []) else (2 if tok in hay else 0) for tok in q_tokens)
        if score > 0:
            scored.append((score, it))
    scored.sort(key=lambda x: (-x[0], -int(x[1].get("created_at") or 0)))
    return [it for _, it in scored[: max(1, int(limit))]]
