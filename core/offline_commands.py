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


_TIMER_KEYWORDS = (
    "zamanlayıcı", "zamanlayici", "geri sayım", "geri sayim",
    "sayaç", "sayac", "timer", "pomodoro", "odaklan", "odaklanalım", "odaklanalim",
)
_STOP_WORDS = ("durdur", "sıfırla", "sifirla", "iptal", "kapat", "sil", "bitir", "stop", "reset")
_TR_NUM_WORDS = {
    "bir": 1, "iki": 2, "üç": 3, "uc": 3, "dört": 4, "dort": 4, "beş": 5, "bes": 5,
    "altı": 6, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
    "on beş": 15, "onbes": 15, "yirmi": 20, "yirmi beş": 25, "otuz": 30, "kırk beş": 45,
}


def parse_duration_seconds(text: str) -> int:
    """Türkçe süre ifadelerini saniyeye çevirir (STT boşluk hataları dahil)."""
    s = (text or "").lower().strip()
    if not s:
        return 0
    # STT bölünmelerini normalize et ("da kikalık" -> "dakikalık", "sa niye" -> "saniye")
    s = re.sub(r"\bda\s+kika", "dakika", s)
    s = re.sub(r"\bsa\s+niye", "saniye", s)
    s = re.sub(r"\bsa\s+at", "saat", s)

    # Kelime sayıları rakama çevir (uzundan kısaya)
    for word, val in sorted(_TR_NUM_WORDS.items(), key=lambda kv: -len(kv[0])):
        s = re.sub(rf"\b{re.escape(word)}\b", str(val), s)

    total = 0.0
    if "yarım saat" in s or "yarim saat" in s:
        total += 1800
    if "çeyrek saat" in s or "ceyrek saat" in s:
        total += 900
    if "yarım dakika" in s or "yarim dakika" in s:
        total += 30

    # "1 buçuk saat / 1,5 dk" gibi ifadeler
    for m in re.finditer(r"(\d+)\s*bu[cç]uk\s*(saat|dk|dakika|sn|saniye)", s):
        val = float(m.group(1)) + 0.5
        unit = m.group(2)
        if unit.startswith("saat"):
            total += val * 3600
        elif unit.startswith(("dk", "dak")):
            total += val * 60
        else:
            total += val

    # Standart "2 dk", "2dk lık", "30 saniye", "1 saat 15 dakika"
    cleaned = re.sub(r"\d+\s*bu[cç]uk\s*(?:saat|dakika|saniye|dk|sn)\w*", " ", s)
    for m in re.finditer(
        r"(\d+(?:[.,]\d+)?)\s*(saat|dakika|saniye|hours?|minutes?|seconds?|dk|sn|hr|min|sec)(?:'?[a-zçğıöşü]*)\b",
        cleaned,
    ):
        val = float(m.group(1).replace(",", "."))
        unit = m.group(2)
        if unit.startswith(("saat", "hour", "hr")):
            total += val * 3600
        elif unit.startswith(("dakika", "dk", "min")):
            total += val * 60
        else:
            total += val

    return int(round(total))


def parse_timer_command(text: str) -> Optional[tuple[str, int, str]]:
    """
    Doğal Türkçe zamanlayıcı/kronometre komutunu ayrıştırır.
    Dönüş: (action, duration_seconds, label) veya eşleşmezse None.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    low = raw.lower()
    low_norm = re.sub(r"\bda\s+kika", "dakika", low)
    low_norm = re.sub(r"\bsa\s+niye", "saniye", low_norm)

    has_timer_kw = any(k in low_norm for k in _TIMER_KEYWORDS)
    if "kronometre" in low_norm:
        if any(sw in low_norm for sw in _STOP_WORDS):
            return ("stop", 0, "")
        return ("stopwatch", 0, "")

    if has_timer_kw and any(sw in low_norm for sw in _STOP_WORDS):
        return ("stop", 0, "")

    secs = parse_duration_seconds(low_norm)
    if secs > 0:
        if has_timer_kw:
            label = "Pomodoro" if any(k in low_norm for k in ("pomodoro", "odaklan")) else ""
            return ("start", secs, label)
        # "30 saniye say", "2 dakika geri say", "5 dk kur", "12 dk çalışalım"
        if re.search(r"\b(say|kur|başlat|baslat|ayarla|tut|çalışalım|calisalim|odaklanalım|odaklanalim)\b", low_norm):
            # Hatırlatıcı cümlesi değilse ("5 dakika sonra su içmeyi hatırlat" hariç)
            if not any(rk in low_norm for rk in ("hatırlat", "hatirlat", "toplantı", "toplanti", "randevu", "takvim")):
                label = "Pomodoro" if any(k in low_norm for k in ("odaklan", "çalış", "calis")) else ""
                return ("start", secs, label)

    if "pomodoro" in low_norm and re.search(r"\b(başlat|baslat|kur|aç|ac)\b", low_norm):
        return ("start", 1500, "Pomodoro")

    return None


def try_offline_command(
    text: str,
    *,
    run_macro_fn=None,
    lock_fn=None,
    sleep_fn=None,
    iot_fn=None,
    timer_fn=None,
) -> Optional[str]:
    """Komut yerel olarak yürütülebiliyorsa yanıt metni döndürür, aksi halde None."""
    raw = (text or "").strip()
    if not raw:
        return None
    low = raw.lower()

    # 0. Yerleşik Zamanlayıcı / Kronometre
    if timer_fn:
        parsed_t = parse_timer_command(raw)
        if parsed_t:
            act, secs, lbl = parsed_t
            return timer_fn(duration_seconds=secs, label=lbl, action=act)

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

    # 6. Uygulama açma ("<uygulama> aç" — 'Steami aç', 'Steam'i aç', 'Steam ı aç' dahil)
    m = re.match(r"^([a-zçğıöşü0-9\s\.\-'’]{2,36})\s+(aç|ac|başlat|baslat)$", low)
    if m:
        app_candidate = m.group(1).strip()
        if app_candidate not in ("sesi", "mikrofonu", "kamerayı", "ekranı"):
            return open_app(app_candidate)

    return None
