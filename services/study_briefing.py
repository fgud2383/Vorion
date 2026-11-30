"""
V.O.R.I.O.N — Sesli Özet (Audio Briefing) Metin Hazırlayıcı
PDF, YouTube, makale veya ders notu çıktılarını TTS / Web Speech API ile akıcı okunacak
temiz cümlelere dönüştürür.
"""

from __future__ import annotations

import re
from typing import Any

from services.gemini_extended import gemini_chat_extended


def clean_for_tts(text: str) -> str:
    """Markdown işaretlerini, kod bloklarını ve ham URL'leri sesli okuma için temizler."""
    s = str(text or "")
    s = re.sub(r"```[\s\S]*?```", " (kod örneği ekranda gösteriliyor). ", s)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"[#*_`~>|]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def split_into_speech_chunks(text: str, max_chars: int = 220) -> list[str]:
    """Uzun özetleri tarayıcı/Android TTS kesilmeden oynatabilsin diye cümle parçalarına böler."""
    cleaned = clean_for_tts(text)
    if not cleaned:
        return []
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    chunks: list[str] = []
    buf = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(buf) + len(sent) + 1 <= max_chars:
            buf = f"{buf} {sent}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = sent
    if buf:
        chunks.append(buf)
    return chunks


def generate_audio_briefing(text: str, *, source_title: str = "", use_ai_polish: bool = True) -> dict[str, Any]:
    """İçerikten akıcı bir sesli özet (Audio Briefing) metni ve cümle parçaları üretir."""
    raw = (text or "").strip()
    if not raw:
        return {"ok": False, "error": "Sesli özet için içerik boş.", "script": "", "chunks": []}

    script = ""
    if use_ai_polish and len(raw) > 120:
        prompt = (
            "Aşağıdaki içeriği kulaklıkla dinlenecek, akıcı, doğal ve samimi bir Türkçe sesli özet (Audio Briefing) "
            "metnine dönüştür. Hiçbir Markdown işareti, madde işareti sembolü veya URL kullanma; "
            "kısa ve net cümlelerle 1-2 dakikalık dinleme akışı oluştur.\n"
            + (f"Başlık: {source_title}\n" if source_title else "")
            + f"\n--- İÇERİK ---\n{raw[:14000]}"
        )
        res = gemini_chat_extended(prompt, search_grounding=False)
        if res.get("ok") and res.get("reply"):
            script = clean_for_tts(res["reply"])

    if not script:
        script = clean_for_tts(raw)

    chunks = split_into_speech_chunks(script)
    return {
        "ok": True,
        "title": source_title or "Sesli Özet",
        "script": script,
        "chunks": chunks,
        "chunk_count": len(chunks),
    }
