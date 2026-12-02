"""
V.O.R.I.O.N — Şifreli Harcama & Abonelik Hatırlatıcı (PBKDF2 + Fernet AES)
"Bugün 220 TL yemek harcadım" veya "Her ayın 15'inde Spotify yenileniyor"
komutlarını yerel şifreli kasaya (data/memory/finance_vault.enc) kaydeder,
aylık toplamı raporlar ve abonelik yenilemesinden 1 gün önce hatırlatır.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet

from app_config import get_app_config_value, save_app_config
from paths import data_path

FINANCE_FILE = data_path("memory", "finance_vault.enc")


def _get_vault_fernet() -> Fernet:
    """Cihaza özel DPAPI/Keychain korumalı yerel şifreleme anahtarıyla Fernet üretir."""
    raw_secret = str(get_app_config_value("device_shared_secret", "") or "").strip()
    if not raw_secret:
        import secrets
        raw_secret = secrets.token_hex(32)
        save_app_config({"device_shared_secret": raw_secret})
    dk = hashlib.pbkdf2_hmac("sha256", raw_secret.encode("utf-8"), b"VORION_FINANCE_VAULT_V3", 120_000, dklen=32)
    return Fernet(base64.urlsafe_b64encode(dk))


def _load_data(path: Path | None = None) -> dict[str, Any]:
    p = path or FINANCE_FILE
    default = {"expenses": [], "subscriptions": []}
    if not p.exists():
        return default
    try:
        dec = _get_vault_fernet().decrypt(p.read_bytes())
        obj = json.loads(dec.decode("utf-8"))
        if isinstance(obj, dict):
            obj.setdefault("expenses", [])
            obj.setdefault("subscriptions", [])
            return obj
    except Exception:
        pass
    return default


def _save_data(data: dict[str, Any], path: Path | None = None) -> None:
    p = path or FINANCE_FILE
    p.parent.mkdir(parents=True, exist_ok=True)
    enc = _get_vault_fernet().encrypt(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    p.write_bytes(enc)


def add_expense(amount: float, category: str = "Genel", note: str = "", *, date_str: str = "", path: Path | None = None) -> dict[str, Any]:
    data = _load_data(path)
    rec = {
        "amount": round(float(amount), 2),
        "category": (category or "Genel").strip()[:40],
        "note": (note or "").strip()[:100],
        "date": date_str or datetime.date.today().isoformat(),
        "ts": int(time.time()),
    }
    data["expenses"].append(rec)
    _save_data(data, path)
    return {"ok": True, "record": rec, "message": f"💳 {rec['amount']:g} TL ({rec['category']}) şifreli harcama kasasına eklendi."}


def add_subscription(name: str, day_of_month: int, amount: float = 0.0, *, path: Path | None = None) -> dict[str, Any]:
    day = max(1, min(31, int(day_of_month)))
    data = _load_data(path)
    rec = {"name": name.strip()[:60], "day": day, "amount": round(float(amount or 0.0), 2)}
    data["subscriptions"] = [s for s in data["subscriptions"] if s.get("name", "").lower() != rec["name"].lower()]
    data["subscriptions"].append(rec)
    _save_data(data, path)
    return {"ok": True, "record": rec, "message": f"🔔 '{rec['name']}' aboneliği her ayın {day}. günü için kaydedildi."}


def parse_finance_command(text: str, *, path: Path | None = None) -> dict[str, Any] | None:
    """Doğal Türkçe harcama ve abonelik komutlarını ayrıştırıp şifreli kasaya kaydeder."""
    raw = str(text or "").strip()
    low = raw.lower()

    # Örn: "Bugün 220 TL yemek harcadım"
    exp_m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:tl|₺|lira)\s*([a-zçğıöşü\s]{0,30})?\s*(?:harcad|öded|aldım|aldim)", low)
    if exp_m:
        amt = float(exp_m.group(1).replace(",", "."))
        cat = (exp_m.group(2) or "Genel").strip().title() or "Genel"
        return add_expense(amt, category=cat, note=raw, path=path)

    # Örn: "Her ayın 15'inde Spotify yenileniyor"
    sub_m = re.search(r"ayın\s+(\d{1,2})(?:['’]?(?:inde|ında|unda|ünde))?\s+([a-zçğıöşü0-9\s]{2,32}?)\s+(?:yenilen|ödeme|abonelik)", low)
    if sub_m:
        day = int(sub_m.group(1))
        name = sub_m.group(2).strip().title()
        return add_subscription(name, day_of_month=day, path=path)

    return None


def monthly_summary(year_month: str = "", *, path: Path | None = None) -> dict[str, Any]:
    ym = year_month or datetime.date.today().strftime("%Y-%m")
    data = _load_data(path)
    month_items = [e for e in data["expenses"] if str(e.get("date", "")).startswith(ym)]
    total = round(sum(float(e.get("amount", 0)) for e in month_items), 2)
    by_cat: dict[str, float] = {}
    for e in month_items:
        c = str(e.get("category") or "Genel")
        by_cat[c] = round(by_cat.get(c, 0.0) + float(e.get("amount", 0)), 2)
    return {"ok": True, "month": ym, "total": total, "count": len(month_items), "by_category": by_cat}


def upcoming_subscriptions(today: datetime.date | None = None, *, path: Path | None = None) -> list[dict[str, Any]]:
    """Yarın (1 gün sonra) veya bugün yenilenecek abonelikleri döndürür."""
    cur = today or datetime.date.today()
    tomorrow = cur + datetime.timedelta(days=1)
    data = _load_data(path)
    alerts = []
    for s in data["subscriptions"]:
        d = int(s.get("day") or 0)
        if d == tomorrow.day:
            alerts.append({**s, "when": "yarın"})
        elif d == cur.day:
            alerts.append({**s, "when": "bugün"})
    return alerts
