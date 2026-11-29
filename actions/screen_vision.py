"""
Ekran görüntüsü analizi — Windows için mss + ctypes kullanır.
"""

from __future__ import annotations

import ctypes
import io
import mimetypes
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

import psutil
from google import genai
from google.genai import errors, types
from PIL import Image, ImageStat

from app_config import get_app_config_value
from core.security_crypto import AuditLogger

try:
    import mss
    import mss.tools
    HAS_MSS = True
except ImportError:
    HAS_MSS = False


VISION_MODELS = (
    "models/gemini-2.5-flash",
    "models/gemini-2.5-flash-lite",
    "models/gemini-2.0-flash",
)
VISION_MAX_DIMENSION = 1800
VISION_MAX_INLINE_BYTES = 5_500_000

# Zero-Trust Ekran Okuma (F7) Gizlilik Kara Listesi
PRIVACY_BLACKLIST_PROCESSES = frozenset({
    "bitwarden.exe", "bitwarden", "keepass.exe", "keepassxc.exe", "keepassxc",
    "1password.exe", "1password", "lastpass.exe", "dashlane.exe", "nordpass.exe",
    "protonpass.exe", "enpass.exe",
})

PRIVACY_BLACKLIST_TITLE_KEYWORDS = (
    "bitwarden", "keepass", "1password", "lastpass", "dashlane", "nordpass",
    "internet bankacılığı", "garanti bbva", "iş bankası", "isbank", "ziraat bankası",
    "akbank", "yapı kredi", "yapikredi", "qnb finansbank", "enpara", "papara",
    "binance", "coinbase", "paypal", "kredi kartı", "iban",
    ".env", "api_keys.json", "secrets.json", "secret_memory", "id_rsa", "private key",
    "release.keystore",
)


def _get_active_window_info() -> tuple[str, str]:
    """(window_title, process_name) döndürür (Windows & macOS)."""
    if sys.platform == "darwin":
        try:
            res = subprocess.run(
                ["osascript", "-e", 'tell application "System Events" to get name of first application process whose frontmost is true'],
                capture_output=True, text=True, timeout=2,
            )
            app = res.stdout.strip()
            return app, app.lower()
        except Exception:
            return "", ""
    if not sys.platform.startswith("win"):
        return "", ""
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
        pid = wintypes.DWORD(0)
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        proc_name = ""
        if pid.value:
            try:
                proc_name = (psutil.Process(pid.value).name() or "").strip().lower()
            except Exception:
                proc_name = ""
        return title, proc_name
    except Exception:
        return "", ""


def _get_active_window_title() -> str:
    return _get_active_window_info()[0]


def check_vision_privacy_block(title: str, process_name: str = "") -> tuple[bool, str]:
    """Hassas pencere açıksa (True, sebep) döndürür ve yakalamayı engeller."""
    proc_low = (process_name or "").strip().lower()
    title_low = (title or "").strip().lower()
    if proc_low in PRIVACY_BLACKLIST_PROCESSES:
        return True, f"Şifre yöneticisi açık olduğu için ekran analizi engellendi ({process_name})."
    for kw in PRIVACY_BLACKLIST_TITLE_KEYWORDS:
        if kw in title_low:
            return True, f"Hassas pencere tespit edildi ('{kw}') — gizlilik için ekran görüntüsü yapay zekaya gönderilmedi."
    return False, ""


def _select_monitor_for_active_window(sct) -> dict:
    """Çoklu monitör + Yüksek DPI ortamında aktif pencerenin bulunduğu monitörü seçer."""
    monitors = sct.monitors
    if len(monitors) <= 2 or not sys.platform.startswith("win"):
        return monitors[1] if len(monitors) > 1 else monitors[0]
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        rect = wintypes.RECT()
        if ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            cx = (rect.left + rect.right) // 2
            cy = (rect.top + rect.bottom) // 2
            for mon in monitors[1:]:
                if (
                    mon["left"] <= cx < mon["left"] + mon["width"]
                    and mon["top"] <= cy < mon["top"] + mon["height"]
                ):
                    return mon
    except Exception:
        pass
    return monitors[1]


def _capture_active_window(allow_sensitive: bool = False) -> tuple[bool, str, str]:
    """Ekran görüntüsü al. (ok, file_path, window_title) döndürür."""
    if not HAS_MSS:
        return False, "mss kütüphanesi kurulu değil. 'pip install mss' ile kur.", ""

    window_title, proc_name = _get_active_window_info()
    if not allow_sensitive:
        blocked, reason = check_vision_privacy_block(window_title, proc_name)
        if blocked:
            AuditLogger().write("VISION_PRIVACY", action_id="SCREEN_VISION", status="BLOCKED", detail=f"{proc_name} | {window_title[:80]}")
            return False, f"🛡️ Gizlilik Koruması: {reason}", window_title

    try:
        with mss.mss() as sct:
            monitor = _select_monitor_for_active_window(sct)
            screenshot = sct.grab(monitor)
            img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
    except Exception as exc:
        return False, f"Ekran görüntüsü alınamadı: {exc}", ""

    try:
        handle = tempfile.NamedTemporaryFile(
            prefix="vorion-screen-", suffix=".png", delete=False
        )
        tmp_path = Path(handle.name)
        handle.close()
        img.save(str(tmp_path), format="PNG")
    except Exception as exc:
        return False, f"Ekran görüntüsü kaydedilemedi: {exc}", ""

    return True, str(tmp_path), window_title


def _image_looks_blank(image_path: Path) -> bool:
    try:
        with Image.open(image_path) as img:
            sample = img.convert("RGB")
            stat = ImageStat.Stat(sample)
            means = stat.mean
            extrema = stat.extrema
            max_seen = max(channel[1] for channel in extrema)
            mean_total = sum(means) / max(1, len(means))
            return max_seen <= 8 or mean_total <= 3
    except Exception:
        return False


def _build_image_part(image_path: Path) -> types.Part:
    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/png"

    try:
        with Image.open(image_path) as img:
            work = img.copy()
        if work.mode not in {"RGB", "L"}:
            work = work.convert("RGB")

        if max(work.size) > VISION_MAX_DIMENSION:
            work.thumbnail((VISION_MAX_DIMENSION, VISION_MAX_DIMENSION), Image.Resampling.LANCZOS)

        png_buffer = io.BytesIO()
        work.save(png_buffer, format="PNG", optimize=True)
        png_bytes = png_buffer.getvalue()
        if len(png_bytes) <= VISION_MAX_INLINE_BYTES:
            return types.Part.from_bytes(data=png_bytes, mime_type="image/png")

        jpg_buffer = io.BytesIO()
        rgb = work.convert("RGB") if work.mode != "RGB" else work
        rgb.save(jpg_buffer, format="JPEG", quality=88, optimize=True)
        return types.Part.from_bytes(data=jpg_buffer.getvalue(), mime_type="image/jpeg")
    except Exception:
        return types.Part.from_bytes(
            data=image_path.read_bytes(),
            mime_type=mime_type,
        )


def _vision_prompt(query: str, window_title: str) -> str:
    label = window_title or "aktif pencere"
    user_query = (query or "Ekranda ne var?").strip()
    return (
        "Sen Windows üzerinde JARVIS için ekran analizi yapan bir görüntü yorumlayıcısısın.\n"
        "Aşağıdaki ekran görüntüsü aktif pencereye aittir.\n"
        f"Pencere başlığı: {label}\n\n"
        "Görevlerin:\n"
        "1. Pencerenin genel amacını 1-2 cümlede açıkla.\n"
        "2. Görünen önemli metinleri, hata mesajlarını, butonları, başlıkları ve durum etiketlerini oku.\n"
        "3. Kullanıcı sorusunu bu görüntüye göre doğrudan cevapla.\n"
        "4. Eğer bir hata, uyarı veya dikkat edilmesi gereken bir şey varsa bunu ayrı ve net belirt.\n"
        "5. Uydurma yapma. Emin olmadığın kısımlarda bunu söyle.\n\n"
        f"Kullanıcı sorusu: {user_query}\n\n"
        "Yanıtı Türkçe ver. Gereksiz uzun olma, ama okunabilir detay ver."
    )


def _extract_response_text(response) -> str:
    text = str(getattr(response, "text", "") or "").strip()
    if text:
        return text

    candidates = getattr(response, "candidates", None) or []
    chunks: list[str] = []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            part_text = str(getattr(part, "text", "") or "").strip()
            if part_text:
                chunks.append(part_text)
    return "\n".join(chunk for chunk in chunks if chunk).strip()


def _is_transient_vision_error(exc: Exception) -> bool:
    if isinstance(exc, (errors.ServerError, TimeoutError)):
        return True
    message = str(exc or "").lower()
    transient_markers = (
        "503", "429", "deadline", "timed out", "timeout",
        "unavailable", "service unavailable", "internal error",
        "busy", "overloaded", "resource exhausted", "try again later",
        "backend error", "connection reset",
    )
    return any(marker in message for marker in transient_markers)


def _is_quota_vision_error(exc: Exception) -> bool:
    message = str(exc or "").lower()
    quota_markers = (
        "quota", "rate limit", "resource exhausted",
        "too many requests", "quota exceeded", "limit exceeded", "billing",
    )
    return any(marker in message for marker in quota_markers)


def _is_model_unavailable_error(exc: Exception) -> bool:
    message = str(exc or "").lower()
    markers = (
        "404", "not found", "not_found", "deprecated",
        "no longer available", "is not supported", "unsupported",
    )
    return any(marker in message for marker in markers)


def _friendly_vision_error(exc: Exception) -> str:
    if _is_quota_vision_error(exc):
        return "Gemini vision isteği kota veya hız limitine takıldı. Biraz bekleyip tekrar dene ya da API planını kontrol et."
    if _is_transient_vision_error(exc):
        return "Gemini vision servisi şu anda yoğun veya geçici olarak ulaşılamıyor. Biraz sonra tekrar dene."
    return f"Gemini vision isteği başarısız oldu: {exc}"


def _analyze_with_gemini(query: str, image_path: Path, window_title: str) -> str:
    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        return "Gemini API anahtarı eksik olduğu için ekran analizi yapılamadı."

    prompt = _vision_prompt(query, window_title)
    client = genai.Client(api_key=api_key)
    image_part = _build_image_part(image_path)
    retry_delays = (0.9, 1.8, 3.0)
    last_error: Exception | None = None

    for model_name in VISION_MODELS:
        for attempt, delay in enumerate(retry_delays, start=1):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_text(text=prompt),
                        image_part,
                    ],
                    config=types.GenerateContentConfig(temperature=0.2),
                )
                merged = _extract_response_text(response)
                if merged:
                    return merged
                raise RuntimeError("Gemini geçerli bir ekran analizi metni döndürmedi.")
            except Exception as exc:
                last_error = exc
                if _is_model_unavailable_error(exc):
                    break  # bu model kullanılamıyor, sonraki modele geç
                if attempt < len(retry_delays) and _is_transient_vision_error(exc):
                    time.sleep(delay)
                    continue
                if _is_transient_vision_error(exc):
                    break
                raise RuntimeError(_friendly_vision_error(exc)) from exc

    assert last_error is not None
    raise RuntimeError(_friendly_vision_error(last_error))


def analyze_screen(
    query: str,
    target: str = "active_window",
    before_capture=None,
    after_capture=None,
) -> str:
    if not HAS_MSS:
        return (
            "Ekran analizi için 'mss' kütüphanesi gerekiyor. "
            "Terminalde şunu çalıştır: pip install mss"
        )

    try:
        if before_capture:
            before_capture()
        ok, result, window_title = _capture_active_window()
    finally:
        if after_capture:
            try:
                after_capture()
            except Exception:
                pass

    if not ok:
        return f"Ekran görüntüsü alınamadı: {result}"

    image_path = Path(result)
    try:
        if not image_path.exists():
            return "Ekran görüntüsü dosyası bulunamadı. Tekrar dene."
        if image_path.stat().st_size <= 0:
            return "Ekran görüntüsü boş geldi."
        if _image_looks_blank(image_path):
            return "Ekran görüntüsü siyah veya boş görünüyor."

        try:
            analysis = _analyze_with_gemini(query, image_path, window_title)
        except Exception as exc:
            prefix = window_title.strip()
            if prefix:
                return f"Ekran görüntüsü alındı ({prefix}) ama analiz tamamlanamadı: {exc}"
            return f"Ekran görüntüsü alındı ama analiz tamamlanamadı: {exc}"

        if window_title:
            return f"[Aktif pencere: {window_title}]\n{analysis}"
        return analysis
    finally:
        try:
            if image_path.exists():
                image_path.unlink()
        except Exception:
            pass
