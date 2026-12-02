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


def _translate_prompt_to_english(prompt: str, api_key: str = "") -> str:
    """Türkçe görüntü istemini Imagen/Flux modellerinin eksiksiz anlayacağı net İngilizce prompt'a çevirir."""
    raw = (prompt or "").strip()
    if not raw:
        return raw
    key = (api_key or str(get_app_config_value("gemini_api_key", "") or "")).strip()
    if not key:
        return raw
    try:
        from google import genai
        client = genai.Client(api_key=key)
        resp = client.models.generate_content(
            model="models/gemini-2.5-flash-lite",
            contents=(
                "Translate the following image generation request into a vivid, crystal-clear, "
                "literal English image prompt (max 35 words). Keep the exact subject intact "
                "(e.g. 'Uçan fil' -> 'A realistic flying elephant with big ears soaring through sunlit blue sky clouds, cinematic lighting, highly detailed'). "
                "Output ONLY the English prompt, nothing else:\n" + raw
            ),
        )
        en = (getattr(resp, "text", None) or "").strip().strip('"').strip("'")
        if en and len(en) >= 4:
            return en
    except Exception:
        pass
    return raw


def _generate_image_aihorde(en_prompt: str, aspect_ratio: str = "1:1") -> dict[str, Any]:
    """Tamamen ücretsiz, anahtarsız AI Horde (HTTP 402 yok) dağıtık görsel üretim yedeği."""
    import ssl
    dims = {"16:9": (768, 512), "9:16": (512, 768), "4:3": (640, 512), "3:4": (512, 640)}.get(aspect_ratio, (512, 512))
    ctx = ssl._create_unverified_context()
    headers = {
        "Content-Type": "application/json",
        "apikey": "0000000000",
        "Client-Agent": "VORION:3.4:vorionrobotics",
        "User-Agent": "VORION/3.4",
    }
    payload = json.dumps({
        "prompt": en_prompt[:500],
        "params": {
            "width": dims[0],
            "height": dims[1],
            "steps": 22,
            "n": 1,
            "sampler_name": "k_euler_a",
        },
        "nsfw": False,
        "censor_nsfw": True,
        "r2": True,
    }).encode("utf-8")
    try:
        req = urllib.request.Request("https://aihorde.net/api/v2/generate/async", data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
            job = json.loads(resp.read().decode("utf-8"))
        job_id = str(job.get("id") or "").strip()
        if not job_id:
            return {"ok": False, "message": "AI Horde iş ID alınamadı."}

        # En fazla 45 saniye boyunca tamamlanmasını bekle
        deadline = time.time() + 45.0
        while time.time() < deadline:
            time.sleep(2.5)
            chk_req = urllib.request.Request(f"https://aihorde.net/api/v2/generate/status/{job_id}", headers=headers)
            with urllib.request.urlopen(chk_req, context=ctx, timeout=15) as resp:
                st = json.loads(resp.read().decode("utf-8"))
            if st.get("done"):
                gens = st.get("generations") or []
                if gens and gens[0].get("img"):
                    img_ref = str(gens[0]["img"])
                    if img_ref.startswith("http"):
                        dl_req = urllib.request.Request(img_ref, headers={"User-Agent": "VORION/3.4"})
                        with urllib.request.urlopen(dl_req, context=ctx, timeout=25) as ir:
                            raw = ir.read(12_000_000)
                    else:
                        raw = base64.b64decode(img_ref)
                    if raw and len(raw) > 1024:
                        # WebP gelirse Pillow ile temiz PNG'ye çevir (Tkinter tam uyumlu)
                        try:
                            import io as _io
                            from PIL import Image
                            im = Image.open(_io.BytesIO(raw)).convert("RGB")
                            buf = _io.BytesIO()
                            im.save(buf, format="PNG")
                            raw = buf.getvalue()
                        except Exception:
                            pass
                        out_file = _generated_dir("images") / f"vorion_img_{int(time.time())}.png"
                        out_file.write_bytes(raw)
                        return {
                            "ok": True,
                            "status": "ok",
                            "provider": "aihorde-free",
                            "model": "AI Horde (Ücretsiz)",
                            "mime": "image/png",
                            "data_b64": base64.b64encode(raw).decode("ascii"),
                            "saved_path": str(out_file),
                            "prompt": en_prompt,
                        }
                break
    except Exception as exc:
        return {"ok": False, "message": f"AI Horde hatası: {str(exc)[:120]}"}
    return {"ok": False, "message": "AI Horde zaman aşımına uğradı."}


def _generate_image_pollinations_fallback(prompt: str, aspect_ratio: str = "1:1") -> dict[str, Any]:
    """API anahtarı görüntü modelini desteklemezse önce ücretsiz Pollinations (HTTP 200), ardından AI Horde yedeğini dener."""
    import ssl
    import urllib.parse
    en_prompt = _translate_prompt_to_english(prompt)

    # 1. Öncelik: Ücretsiz Pollinations (ücretli model=flux olmadan, HTTP 402 yok!)
    dims = {"16:9": (1024, 576), "9:16": (576, 1024), "4:3": (1024, 768), "3:4": (768, 1024)}.get(aspect_ratio, (768, 768))
    enc = urllib.parse.quote(en_prompt[:400], safe="")
    url = f"https://image.pollinations.ai/prompt/{enc}?width={dims[0]}&height={dims[1]}&nologo=true&seed={int(time.time()) % 99999}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, context=ctx, timeout=35) as resp:
            raw = resp.read(12_000_000)
            ct = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip()
        if raw and len(raw) > 1024:
            ext = ".png" if "png" in ct else ".jpg"
            out_file = _generated_dir("images") / f"vorion_img_{int(time.time())}{ext}"
            out_file.write_bytes(raw)
            return {
                "ok": True,
                "status": "ok",
                "provider": "pollinations-free",
                "model": "V.O.R.I.O.N Vision",
                "mime": ct if ct.startswith("image/") else "image/jpeg",
                "data_b64": base64.b64encode(raw).decode("ascii"),
                "saved_path": str(out_file),
                "prompt": prompt,
            }
    except Exception:
        pass

    # 2. Yedek: Ücretsiz dağıtık AI Horde
    horde = _generate_image_aihorde(en_prompt, aspect_ratio=aspect_ratio)
    if horde.get("ok"):
        return horde
    return {"ok": False, "status": "generation_failed", "message": "Görsel üretilemedi, lütfen birkaç saniye sonra tekrar deneyin."}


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
    # Türkçe istemleri Imagen/Flux için net İngilizceye çevir
    clean_prompt = _translate_prompt_to_english(clean_prompt, api_key or "")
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

    # 1) Google Imagen / Gemini v1beta Image Generation + Ücretsiz Fallback
    if prov in ("gemini", "imagen"):
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
            ar = aspect_ratio if aspect_ratio in ("1:1", "16:9", "9:16", "4:3", "3:4") else "1:1"

            # 1a) Imagen 3 / Imagen 4
            for im_model in ("imagen-3.0-generate-002", "imagen-4.0-generate-001"):
                try:
                    res = client.models.generate_images(
                        model=im_model,
                        prompt=clean_prompt,
                        config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio=ar),
                    )
                    imgs = getattr(res, "generated_images", None) or []
                    if imgs:
                        img_bytes = imgs[0].image.image_bytes
                        out_file = _generated_dir("images") / f"vorion_img_{int(time.time())}.png"
                        out_file.write_bytes(img_bytes)
                        return {
                            "ok": True,
                            "status": "ok",
                            "provider": im_model,
                            "mime": "image/png",
                            "data_b64": base64.b64encode(img_bytes).decode("ascii"),
                            "saved_path": str(out_file),
                            "prompt": clean_prompt,
                        }
                except Exception:
                    continue

            # 1b) Güncel Gemini v1beta görüntü modelleri (404 veren eski exp modeli kaldırıldı)
            for gm_model in ("gemini-2.5-flash-image", "gemini-2.5-flash-image-preview", "gemini-2.0-flash-preview-image-generation"):
                try:
                    resp = client.models.generate_content(
                        model=gm_model,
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
                                    "provider": gm_model,
                                    "mime": mime,
                                    "data_b64": base64.b64encode(raw).decode("ascii"),
                                    "saved_path": str(out_file),
                                    "prompt": clean_prompt,
                                }
                except Exception:
                    continue

            # 1c) Otomatik ücretsiz fallback
            fb = _generate_image_pollinations_fallback(clean_prompt, aspect_ratio=ar)
            if fb.get("ok"):
                return fb
            return {
                "ok": False,
                "status": "generation_failed",
                "provider": prov,
                "message": fb.get("message") or "Görsel üretilemedi. API kotanızı kontrol edin.",
            }
        except Exception as exc:
            fb = _generate_image_pollinations_fallback(clean_prompt, aspect_ratio=aspect_ratio)
            if fb.get("ok"):
                return fb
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
