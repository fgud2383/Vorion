"""
V.O.R.I.O.N — Canlı Kamera & Ekran Rehberi (Real-Time Vision, v2.5.0)
Mobilde kameradan veya masaüstünde ekrandan alınan kareleri periyodik analiz
edip kısa, adım adım Türkçe sesli/yazılı rehberlik üretir.
"""

from __future__ import annotations

import io
from typing import Any

from google import genai
from google.genai import types
from PIL import Image

from app_config import get_app_config_value
from services.model_router import FAST_MODEL


def capture_screen_jpeg(max_width: int = 800, quality: int = 58) -> bytes:
    """Masaüstü ekranını düşük gecikmeli, sıkıştırılmış JPEG olarak yakalar (mss veya PIL ImageGrab)."""
    img = None
    try:
        import mss
        with mss.mss() as sct:
            mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            raw = sct.grab(mon)
            img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
    except Exception:
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab().convert("RGB")
        except Exception:
            return b""

    if img is None:
        return b""
    if img.width > max_width:
        ratio = max_width / float(img.width)
        img = img.resize((max_width, max(1, int(img.height * ratio))), Image.Resampling.BILINEAR)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=max(30, min(85, int(quality))), optimize=True)
    return buf.getvalue()


def analyze_frame(image_bytes: bytes, question: str = "", mime: str = "image/jpeg") -> dict[str, Any]:
    """Verilen görüntü karesini Gemini Vision ile analiz edip anlık rehberlik döndürür."""
    if not image_bytes:
        return {"ok": False, "guidance": "", "error": "Görüntü verisi boş."}

    key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not key:
        return {
            "ok": False,
            "guidance": "",
            "error": "Canlı Rehber için Gemini API anahtarı gerekli.",
        }

    q = (question or "").strip()
    prompt = (
        "Sen V.O.R.I.O.N Canlı Rehberisin. Görüntüdeki soru, devre, kod, uygulama veya nesneyi "
        "inceleyip kullanıcıya çok kısa, net, adım adım Türkçe rehberlik ver (en fazla 3–4 kısa cümle).\n"
        + (f"Kullanıcının sorusu: {q}" if q else "Şu an ekranda/kamerada ne görüyorsun ve sonraki en faydalı adım nedir?")
    )
    try:
        client = genai.Client(api_key=key)
        part_img = types.Part.from_bytes(data=image_bytes, mime_type=mime or "image/jpeg")
        resp = client.models.generate_content(
            model=f"models/{FAST_MODEL}",
            contents=[prompt, part_img],
        )
        text = (getattr(resp, "text", None) or "").strip()
        if not text:
            return {"ok": False, "guidance": "", "error": "Model görüntüden rehberlik üretemedi."}
        return {"ok": True, "guidance": text}
    except Exception as exc:
        return {"ok": False, "guidance": "", "error": str(exc)}
