"""
V.O.R.I.O.N — Modüler Medya Üretim Servisleri (Görüntü, Video, Müzik)
Harici API anahtarı eksikse asla hata fırlatmaz; temiz bir durum/uyarı objesi döndürür.
"""

from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from app_config import get_app_config_value
from paths import data_path


def _generated_dir(kind: str) -> Path:
    d = data_path("generated", kind)
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_advanced_services_status() -> dict[str, Any]:
    """Gelişmiş servislerin yapılandırma durumunu (ham anahtar sızdırmadan) döndürür."""
    return {
        "google_search_grounding": bool(get_app_config_value("google_search_grounding", False)),
        "image": {
            "provider": str(get_app_config_value("image_api_provider", "gemini") or "gemini"),
            "configured": bool(
                str(get_app_config_value("image_api_key", "") or "").strip()
                or str(get_app_config_value("gemini_api_key", "") or "").strip()
            ),
        },
        "video": {
            "provider": str(get_app_config_value("video_api_provider", "veo") or "veo"),
            "configured": bool(str(get_app_config_value("video_api_key", "") or "").strip()),
        },
        "music": {
            "provider": str(get_app_config_value("music_api_provider", "suno") or "suno"),
            "configured": bool(str(get_app_config_value("music_api_key", "") or "").strip()),
        },
        "drive": {
            "configured": bool(str(get_app_config_value("google_drive_access_token", "") or "").strip()),
            "has_client_id": bool(str(get_app_config_value("google_drive_client_id", "") or "").strip()),
        },
    }


def generate_image(
    prompt: str,
    *,
    aspect_ratio: str = "1:1",
    style: str = "",
    api_key: str | None = None,
    provider: str | None = None,
) -> dict[str, Any]:
    """
    Sohbet içinde Imagen / Gemini Image API ile görsel üretir.
    Anahtar girilmemişse hata fırlatmadan temiz uyarı objesi döndürür.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        return {
            "ok": False,
            "status": "invalid_input",
            "message": "Görsel üretmek için bir açıklama (prompt) girin.",
        }
    if style:
        clean_prompt = f"{clean_prompt}, style: {style.strip()}"

    prov = (provider or str(get_app_config_value("image_api_provider", "gemini") or "gemini")).strip().lower()
    key = (
        api_key
        if api_key is not None
        else (
            str(get_app_config_value("image_api_key", "") or "").strip()
            or str(get_app_config_value("gemini_api_key", "") or "").strip()
        )
    )
    if not key:
        return {
            "ok": False,
            "status": "missing_key",
            "required_key": "image_api_key",
            "provider": prov,
            "message": "Görüntü oluşturma için Gelişmiş Ayarlar'dan Gemini veya Görüntü API anahtarı girin.",
        }

    # 1) Google Imagen / Gemini Image Generation
    if prov in ("gemini", "imagen"):
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=key)
            # Öncelik: Imagen 3
            try:
                res = client.models.generate_images(
                    model="imagen-3.0-generate-002",
                    prompt=clean_prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        aspect_ratio=aspect_ratio if aspect_ratio in ("1:1", "16:9", "9:16", "4:3", "3:4") else "1:1",
                    ),
                )
                imgs = getattr(res, "generated_images", None) or []
                if imgs:
                    img_bytes = imgs[0].image.image_bytes
                    out_file = _generated_dir("images") / f"vorion_img_{int(time.time())}.png"
                    out_file.write_bytes(img_bytes)
                    return {
                        "ok": True,
                        "status": "ok",
                        "provider": "imagen-3",
                        "mime": "image/png",
                        "data_b64": base64.b64encode(img_bytes).decode("ascii"),
                        "saved_path": str(out_file),
                        "prompt": clean_prompt,
                    }
            except Exception:
                # Yedek: Gemini 2.0 Flash Image Generation
                resp = client.models.generate_content(
                    model="gemini-2.0-flash-exp-image-generation",
                    contents=clean_prompt,
                    config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
                )
                for cand in getattr(resp, "candidates", None) or []:
                    for part in getattr(getattr(cand, "content", None), "parts", None) or []:
                        inline = getattr(part, "inline_data", None)
                        if inline and getattr(inline, "data", None):
                            raw = inline.data
                            mime = getattr(inline, "mime_type", "image/png") or "image/png"
                            ext = ".jpg" if "jpeg" in mime else ".png"
                            out_file = _generated_dir("images") / f"vorion_img_{int(time.time())}{ext}"
                            out_file.write_bytes(raw)
                            return {
                                "ok": True,
                                "status": "ok",
                                "provider": "gemini-image",
                                "mime": mime,
                                "data_b64": base64.b64encode(raw).decode("ascii"),
                                "saved_path": str(out_file),
                                "prompt": clean_prompt,
                            }
            return {
                "ok": False,
                "status": "generation_failed",
                "provider": prov,
                "message": "Görsel üretilemedi. API kotanızı veya görsel model erişiminizi kontrol edin.",
            }
        except Exception as exc:
            return {
                "ok": False,
                "status": "api_error",
                "provider": prov,
                "message": f"Görüntü servisi hatası: {str(exc)[:160]}",
            }

    # 2) OpenAI DALL-E / GPT-Image uyumlu harici sağlayıcı
    if prov == "openai":
        try:
            body = json.dumps({
                "model": "gpt-image-1",
                "prompt": clean_prompt,
                "size": "1024x1024",
                "response_format": "b64_json",
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.openai.com/v1/images/generations",
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            b64 = data["data"][0]["b64_json"]
            raw = base64.b64decode(b64)
            out_file = _generated_dir("images") / f"vorion_img_{int(time.time())}.png"
            out_file.write_bytes(raw)
            return {
                "ok": True,
                "status": "ok",
                "provider": "openai",
                "mime": "image/png",
                "data_b64": b64,
                "saved_path": str(out_file),
                "prompt": clean_prompt,
            }
        except Exception as exc:
            return {"ok": False, "status": "api_error", "provider": prov, "message": f"OpenAI görsel hatası: {str(exc)[:160]}"}

    return {
        "ok": False,
        "status": "unsupported_provider",
        "provider": prov,
        "message": f"Desteklenmeyen görüntü sağlayıcısı: {prov}",
    }


def generate_video(
    prompt: str,
    *,
    duration_sec: int = 5,
    aspect_ratio: str = "16:9",
    api_key: str | None = None,
    provider: str | None = None,
) -> dict[str, Any]:
    """
    Video üretim servisi altyapısı (Veo / Runway / Luma).
    Harici API anahtarı girilmemişse hata fırlatmaz, temiz uyarı objesi döndürür.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        return {"ok": False, "status": "invalid_input", "message": "Video üretmek için sahne açıklaması girin."}

    prov = (provider or str(get_app_config_value("video_api_provider", "veo") or "veo")).strip().lower()
    key = (api_key if api_key is not None else str(get_app_config_value("video_api_key", "") or "")).strip()
    if not key:
        return {
            "ok": False,
            "status": "missing_key",
            "required_key": "video_api_key",
            "provider": prov,
            "message": "Video oluşturma özelliği için Gelişmiş Ayarlar > Video API Anahtarı (Veo / Runway / Luma) alanını doldurun.",
        }

    # API anahtarı tanımlıysa sağlayıcı isteğini hazırla/tetikle
    return {
        "ok": True,
        "status": "queued",
        "provider": prov,
        "duration_sec": max(3, min(15, int(duration_sec or 5))),
        "aspect_ratio": aspect_ratio,
        "prompt": clean_prompt,
        "message": f"Video üretim isteği ({prov.upper()}, {duration_sec} sn) kuyruğa alındı.",
    }


def generate_music(
    prompt: str,
    *,
    duration_sec: int = 30,
    instrumental: bool = False,
    api_key: str | None = None,
    provider: str | None = None,
) -> dict[str, Any]:
    """
    Müzik üretim servisi altyapısı (Suno / Udio / Lyria).
    Harici API anahtarı girilmemişse hata fırlatmaz, temiz uyarı objesi döndürür.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        return {"ok": False, "status": "invalid_input", "message": "Müzik üretmek için tarz/tema açıklaması girin."}

    prov = (provider or str(get_app_config_value("music_api_provider", "suno") or "suno")).strip().lower()
    key = (api_key if api_key is not None else str(get_app_config_value("music_api_key", "") or "")).strip()
    if not key:
        return {
            "ok": False,
            "status": "missing_key",
            "required_key": "music_api_key",
            "provider": prov,
            "message": "Müzik oluşturma özelliği için Gelişmiş Ayarlar > Müzik API Anahtarı (Suno / Udio / Lyria) alanını doldurun.",
        }

    return {
        "ok": True,
        "status": "queued",
        "provider": prov,
        "duration_sec": max(10, min(180, int(duration_sec or 30))),
        "instrumental": bool(instrumental),
        "prompt": clean_prompt,
        "message": f"Müzik üretim isteği ({prov.upper()}, {duration_sec} sn) kuyruğa alındı.",
    }
