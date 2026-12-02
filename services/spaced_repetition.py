"""
V.O.R.I.O.N — Aralıklı Tekrar Motoru (Spaced Repetition · SM-2 Algoritması)
Ders Stüdyosu'ndaki 3D bilgi kartlarına 'Kolay' / 'Orta' / 'Zor' puanı verildikçe
her kartın unutma eğrisini hesaplar ve zamanı gelen kartları ertesi günkü
Proaktif Günlük Özet kartında otomatik olarak öne çıkarır.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from paths import data_path

SR_FILE = data_path("memory", "spaced_repetition.json")

# SM-2 kalite eşlemesi: Zor=2, Orta=4, Kolay=5
RATING_QUALITY = {
    "hard": 2,
    "zor": 2,
    "medium": 4,
    "orta": 4,
    "easy": 5,
    "kolay": 5,
}


def _card_id(front: str, deck: str = "Genel") -> str:
    raw = f"{deck.strip().lower()}::{front.strip().lower()}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:12]


def _load_db(path: Path | None = None) -> dict[str, dict[str, Any]]:
    p = path or SR_FILE
    try:
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_db(db: dict[str, dict[str, Any]], path: Path | None = None) -> None:
    p = path or SR_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")


def sm2_next(
    quality: int,
    repetitions: int = 0,
    interval_days: int = 0,
    easiness: float = 2.5,
) -> tuple[int, int, float]:
    """Klasik SuperMemo SM-2 hesaplaması: (new_reps, new_interval_days, new_ef)."""
    q = max(0, min(5, int(quality)))
    ef = float(easiness)
    reps = int(repetitions)
    iv = int(interval_days)

    if q < 3:
        # Zor: ertesi gün (1 gün) tekrar
        reps = 0
        iv = 1
    else:
        if reps == 0:
            iv = 1
        elif reps == 1:
            iv = 6
        else:
            iv = max(1, int(round(iv * ef)))
        reps += 1

    ef = ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    ef = round(max(1.3, ef), 3)
    return reps, iv, ef


def record_review(
    front: str,
    back: str,
    rating: str,
    deck: str = "Genel",
    now: float | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Bir kartın tekrar sonucunu ('easy'|'medium'|'hard' veya 'kolay'|'orta'|'zor') kaydeder."""
    q = RATING_QUALITY.get(str(rating or "").strip().lower(), 4)
    ts = time.time() if now is None else float(now)
    cid = _card_id(front, deck)
    db = _load_db(db_path)
    cur = db.get(cid) or {
        "id": cid,
        "deck": deck or "Genel",
        "front": front.strip(),
        "back": back.strip(),
        "repetitions": 0,
        "interval_days": 0,
        "easiness": 2.5,
    }
    reps, iv, ef = sm2_next(
        q,
        repetitions=cur.get("repetitions", 0),
        interval_days=cur.get("interval_days", 0),
        easiness=cur.get("easiness", 2.5),
    )
    next_ts = ts + iv * 86400
    cur.update({
        "front": front.strip(),
        "back": back.strip(),
        "deck": deck or cur.get("deck", "Genel"),
        "repetitions": reps,
        "interval_days": iv,
        "easiness": ef,
        "last_rating": str(rating).lower(),
        "last_review_ts": ts,
        "next_review_ts": next_ts,
    })
    db[cid] = cur
    _save_db(db, db_path)
    return cur


def get_due_cards(limit: int = 10, now: float | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    """Tekrar zamanı gelmiş (next_review_ts <= now) kartları en acilden sıralı döndürür."""
    ts = time.time() if now is None else float(now)
    db = _load_db(db_path)
    due = [c for c in db.values() if float(c.get("next_review_ts", 0)) <= ts]
    due.sort(key=lambda c: float(c.get("next_review_ts", 0)))
    return due[: max(1, int(limit))]


def stats(now: float | None = None, db_path: Path | None = None) -> dict[str, int]:
    ts = time.time() if now is None else float(now)
    db = _load_db(db_path)
    due = sum(1 for c in db.values() if float(c.get("next_review_ts", 0)) <= ts)
    return {"total_cards": len(db), "due_today": due}
