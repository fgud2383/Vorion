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


def analyze_frame(
    image_bytes: bytes,
    question: str = "",
    mime: str = "image/jpeg",
    mode: str = "chat",
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """
    Verilen canlı kamera/ekran karesini Gemini Vision ile analiz eder.
    - mode='translate' / 'detect': Canlı nesne tanıma + yabancı metin/menü/tabela anında Türkçe çeviri.
    - mode='chat': Çok turlu canlı görüntülü sohbet (önceki konuşma geçmişi + anlık kamera görüntüsü).
    """
    if not image_bytes:
        return {"ok": False, "guidance": "", "error": "Görüntü verisi boş."}

    key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not key:
        return {
            "ok": False,
            "guidance": "",
            "error": "Canlı Kamera için Gemini API anahtarı gerekli (Ayarlar'dan ücretsiz ekleyebilirsin).",
        }

    q = (question or "").strip()
    m = (mode or "chat").strip().lower()

    hist_lines: list[str] = []
    if isinstance(history, list):
        for item in history[-6:]:
            if not isinstance(item, dict):
                continue
            role = "Kullanıcı" if item.get("role") == "user" else "V.O.R.I.O.N"
            txt = str(item.get("text", "") or "").strip()
            if txt:
                hist_lines.append(f"{role}: {txt[:240]}")
    hist_ctx = ("\nÖnceki görüntülü sohbet:\n" + "\n".join(hist_lines) + "\n") if hist_lines else ""

    if m in ("translate", "detect", "object"):
        prompt = (
            "Sen V.O.R.I.O.N Canlı Kamera asistanısın. "
            "Kameradaki ana nesneleri veya ortamı 1-2 kısa, doğal Türkçe cümleyle anlat. "
            "SADECE görüntüde gerçekten açıkça okunabilir yabancı dilde bir yazı, etiket veya tabela varsa onu Türkçeye çevir; "
            "görüntüde yabancı yazı yoksa 'çevrilecek yazı bulunmuyor' veya 'yabancı metin yok' gibi gereksiz cümleler ASLA kurma.\n"
            + (f"Kullanıcının isteği: {q}" if q else "Kamerada gördüğün şeyi kısaca ve doğal şekilde anlat.")
        )
    else:
        prompt = (
            "Sen V.O.R.I.O.N Canlı Görüntülü Sohbet asistanısın. "
            "Kullanıcıyla telefon kamerası üzerinden canlı görüntülü konuşuyorsun. "
            "Kameradaki nesneleri, ortamı, yazıları, soruları veya devreleri görerek doğal, samimi, "
            "sesli okunmaya uygun kısa Türkçe yanıtlar ver (en fazla 3–4 cümle)."
            + hist_ctx
            + (f"\nKullanıcı şimdi soruyor: {q}" if q else "\nŞu an kamerada ne görüyorsun? Kısaca anlat ve yardımcı ol.")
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
            return {"ok": False, "guidance": "", "error": "Model görüntüden yanıt üretemedi."}
        return {"ok": True, "guidance": text, "mode": m}
    except Exception as exc:
        return {"ok": False, "guidance": "", "error": str(exc)}
