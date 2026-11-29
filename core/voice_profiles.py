"""
V.O.R.I.O.N v2.0 — Doğal Seslendirme (Edge-TTS + Piper Çevrimdışı Yedek) ve Karakter Profilleri
- Karakter Profilleri: Ciddi/Teknik (`technical`), Esprili (`witty`), Kısa/Özet (`concise`)
- TTS: Ücretsiz Edge-TTS (tr-TR-AhmetNeural / EmelNeural) -> Çevrimdışı Piper TTS -> Sistem yedeği
"""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import tempfile
from pathlib import Path

from app_config import get_app_config_value, save_app_config

PERSONALITY_PROFILES = {
    "technical": {
        "label": "Ciddi / Teknik",
        "edge_voice": "tr-TR-AhmetNeural",
        "prompt_addon": "Yanıtlarını ciddi, mühendislik odaklı, net ve teknik doğrulukla ver. Gereksiz süsleme yapma.",
    },
    "witty": {
        "label": "Esprili / Samimi",
        "edge_voice": "tr-TR-EmelNeural",
        "prompt_addon": "Yanıtlarını zeki, hafif esprili, sıcak ve enerjik bir üslupla ver ama teknik doğruluktan ödün verme.",
    },
    "concise": {
        "label": "Kısa / Özet",
        "edge_voice": "tr-TR-AhmetNeural",
        "prompt_addon": "Yanıtlarını maksimum 1-2 cümlelik ultra özlü ve doğrudan aksiyon odaklı tut.",
    },
}


def get_personality_profile() -> str:
    val = str(get_app_config_value("personality_profile", "technical") or "technical").strip().lower()
    return val if val in PERSONALITY_PROFILES else "technical"


def set_personality_profile(profile: str) -> tuple[bool, str]:
    key = (profile or "").strip().lower()
    if key not in PERSONALITY_PROFILES:
        return False, f"Geçersiz profil: {profile}"
    save_app_config({"personality_profile": key})
    return True, f"Karakter profili güncellendi: {PERSONALITY_PROFILES[key]['label']}"


def get_personality_prompt_addon() -> str:
    return PERSONALITY_PROFILES[get_personality_profile()]["prompt_addon"]


def synthesize_speech(text: str, out_path: Path | None = None) -> tuple[bool, Path | None, str]:
    """Edge-TTS (çevrimiçi ücretsiz doğal ses) -> Piper TTS (çevrimdışı) sırasıyla ses üretir."""
    clean = (text or "").strip()
    if not clean:
        return False, None, "Boş metin."
    profile = PERSONALITY_PROFILES[get_personality_profile()]
    voice = profile["edge_voice"]

    # 1. Edge-TTS
    try:
        import edge_tts  # type: ignore[import-not-found]
        dst = out_path or (Path(tempfile.gettempdir()) / "vorion_edge_tts.mp3")
        async def _gen():
            comm = edge_tts.Communicate(clean, voice=voice)
            await comm.save(str(dst))
        asyncio.run(_gen())
        if dst.exists() and dst.stat().st_size > 100:
            return True, dst, f"edge-tts ({voice})"
    except Exception:
        pass

    # 2. Çevrimdışı Piper TTS
    piper_bin = shutil.which("piper")
    if piper_bin:
        try:
            dst = out_path or (Path(tempfile.gettempdir()) / "vorion_piper_tts.wav")
            subprocess.run(
                [piper_bin, "--output_file", str(dst)],
                input=clean.encode("utf-8"),
                check=True,
                timeout=15,
            )
            if dst.exists():
                return True, dst, "piper-offline"
        except Exception:
            pass

    return False, None, "Edge-TTS/Piper kurulu değil; yerleşik Gemini Live / sistem sesi kullanılıyor."
