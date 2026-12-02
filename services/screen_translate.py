"""
V.O.R.I.O.N — Seçili Alan Ekran Çevirisi & Canlı Altyazı Servisi
- Fareyle ekranda seçilen dikdörtgen bölgedeki yabancı metin, tablo veya formülü
  Gemini Vision ile anında Türkçeye çevirir ve açıklar.
- Canlı altyazı metin akışı için hızlı Türkçe çeviri desteği sunar.
"""

from __future__ import annotations

import io
from typing import Any

from app_config import get_app_config_value


def capture_region_jpeg(left: int, top: int, width: int, height: int, quality: int = 80) -> bytes:
    """Belirtilen ekran dikdörtgenini mss + Pillow ile JPEG olarak yakalar."""
    import mss
    from PIL import Image

    w = max(10, int(width))
    h = max(10, int(height))
    with mss.mss() as sct:
        shot = sct.grab({"left": int(left), "top": int(top), "width": w, "height": h})
        im = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def translate_region_image(jpg_bytes: bytes, target_lang: str = "Türkçe") -> dict[str, Any]:
    """Seçili ekran görselindeki metin/tablo/formülü hedef dile çevirir ve açıklar."""
    if not jpg_bytes:
        return {"ok": False, "error": "Görsel verisi boş."}
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        return {"ok": False, "error": "Ekran çevirisi için Gemini API anahtarı gerekli."}
    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        prompt = (
            f"Bu ekran kesitindeki tüm metni, tabloyu veya formülü temiz ve anlaşılır {target_lang} diline çevir. "
            "Eğer matematik/fizik/kod formülü varsa kısaca ne anlama geldiğini de 1-2 cümleyle açıkla."
        )
        resp = client.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=[
                types.Part.from_text(text=prompt),
                types.Part.from_bytes(data=jpg_bytes, mime_type="image/jpeg"),
            ],
        )
        txt = (getattr(resp, "text", None) or "").strip()
        return {"ok": bool(txt), "translation": txt or "Metin algılanamadı."}
    except Exception as exc:
        return {"ok": False, "error": f"Ekran çeviri hatası: {exc}"}


def translate_caption_text(text: str, target_lang: str = "Türkçe") -> str:
    """Canlı altyazı akışı için kısa cümleyi hızlıca Türkçeye çevirir."""
    clean = str(text or "").strip()
    if not clean:
        return ""
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        return clean
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="models/gemini-2.5-flash-lite",
            contents=f"Aşağıdaki konuşma parçasını yalnızca doğal {target_lang} altyazı olarak çevir (ek açıklama yazma):\n{clean}",
        )
        return (getattr(resp, "text", None) or clean).strip()
    except Exception:
        return clean
