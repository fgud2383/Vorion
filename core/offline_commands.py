"""
V.O.R.I.O.N — Çevrimdışı (Offline) Temel Komut Motoru
İnternet veya Gemini API bağlantısı yokken bile saat/tarih, uygulama açma,
medya/ses kontrolü, PC kilitleme/uyutma, makro ve IoT komutlarını yerel çalıştırır.
"""

from __future__ import annotations

import datetime
import re
from typing import Optional

from actions.media import control_media
from actions.open_app import open_app


def try_offline_command(text: str, *, run_macro_fn=None, lock_fn=None, sleep_fn=None, iot_fn=None) -> Optional[str]:
    """Komut yerel olarak yürütülebiliyorsa yanıt metni döndürür, aksi halde None."""
    raw = (text or "").strip()
    if not raw:
        return None
    low = raw.lower()

    # 1. Saat / Tarih
    if any(k in low for k in ("saat kaç", "saat kac", "şu an saat", "su an saat")):
        now = datetime.datetime.now()
        return f"Şu an saat {now.strftime('%H:%M')}."
    if any(k in low for k in ("bugün tarih", "bugun tarih", "hangi gündeyiz", "hangi gundeyiz", "tarih ne")):
        now = datetime.datetime.now()
        gunler = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
        return f"Bugün {now.strftime('%d.%m.%Y')} {gunler[now.weekday()]}."

    # 2. Medya & Ses kontrolü
    if any(k in low for k in ("şarkıyı durdur", "müziği durdur", "duraklat", "spotify durdur")):
        return control_media("pause")
    if any(k in low for k in ("şarkıyı başlat", "müziği başlat", "devam et", "spotify başlat")):
        return control_media("play")
    if any(k in low for k in ("sonraki şarkı", "şarkıyı geç", "sonraki parça")):
        return control_media("next")
    if any(k in low for k in ("önceki şarkı", "önceki parça")):
        return control_media("prev")
    if any(k in low for k in ("sesi aç", "sesi artır", "sesi yükselt")):
        return control_media("volume_up")
    if any(k in low for k in ("sesi kıs", "sesi azalt", "sesi düşür")):
        return control_media("volume_down")
    if any(k in low for k in ("sesi kapat", "sessize al")):
        return control_media("mute")

    # 3. PC Kilitle / Uyut
    if any(k in low for k in ("bilgisayarı kilitle", "ekranı kilitle", "pc kilitle")) and lock_fn:
        _, msg = lock_fn()
        return msg
    if any(k in low for k in ("bilgisayarı uyut", "uyku moduna", "pc uyut")) and sleep_fn:
        _, msg = sleep_fn()
        return msg

    # 4. Makro tetikleme
    if run_macro_fn and any(k in low for k in ("modunu başlat", "modunu aç", "rutinini başlat", "makro")):
        res = run_macro_fn(raw)
        if res:
            return res

    # 5. IoT cihaz kontrolü
    if iot_fn and any(k in low for k in ("lamba", "ışık", "isik", "röle", "role", "sensör", "sensor", "esp32", "arduino")):
        res = iot_fn(raw)
        if res:
            return res

    # 6. Uygulama açma ("<uygulama> aç")
    m = re.match(r"^([a-zçğıöşü0-9\s\.\-]{2,32})\s+(aç|ac|başlat|baslat)$", low)
    if m:
        app_candidate = m.group(1).strip()
        if app_candidate not in ("sesi", "mikrofonu", "kamerayı", "ekranı"):
            return open_app(app_candidate)

    return None
