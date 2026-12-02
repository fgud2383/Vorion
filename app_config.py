# Efe Güdürü tarafından yapılmıştır
from __future__ import annotations

import base64
import ctypes
import json
import os
import subprocess
import sys
from ctypes import wintypes

from paths import data_path


CONFIG_DIR = data_path("config")
CONFIG_PATH = CONFIG_DIR / "api_keys.json"

_SENSITIVE_KEYS = frozenset({
    "gemini_api_key",
    "youtube_api_key",
    "remote_sync_topic",
    "remote_gmail_app_pass",
    "device_shared_secret",
    "firebase_api_key",
    "firebase_password",
    "firebase_refresh_token",
    "image_api_key",
    "video_api_key",
    "music_api_key",
    "google_drive_access_token",
    "google_drive_refresh_token",
    "google_drive_client_secret",
})
_DPAPI_PREFIX = "dpapi:v1:"
_KEYCHAIN_PREFIX = "keychain:v1:"
_KEYCHAIN_SERVICE = "com.vorionrobotics.vorion"


def _keychain_protect(key: str, plaintext: str) -> str:
    """macOS Keychain (Apple Anahtar Zinciri) ile şifreli saklama."""
    if not plaintext or sys.platform != "darwin":
        return plaintext
    if plaintext.startswith(_KEYCHAIN_PREFIX):
        return plaintext
    try:
        subprocess.run(
            [
                "security", "add-generic-password",
                "-U", "-a", key, "-s", _KEYCHAIN_SERVICE, "-w", plaintext,
            ],
            check=True, capture_output=True, timeout=5,
        )
        return _KEYCHAIN_PREFIX + key
    except Exception:
        return plaintext


def _keychain_unprotect(value: str) -> str:
    if not value or not isinstance(value, str) or not value.startswith(_KEYCHAIN_PREFIX):
        return value
    if sys.platform != "darwin":
        return ""
    key = value[len(_KEYCHAIN_PREFIX):]
    try:
        res = subprocess.run(
            [
                "security", "find-generic-password",
                "-a", key, "-s", _KEYCHAIN_SERVICE, "-w",
            ],
            check=True, capture_output=True, text=True, timeout=5,
        )
        return res.stdout.strip()
    except Exception:
        return ""


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _dpapi_protect(plaintext: str) -> str:
    """Windows DPAPI ile veriyi yalnızca mevcut Windows kullanıcısının çözebileceği şekilde şifreler."""
    if not plaintext or os.name != "nt":
        return plaintext
    if plaintext.startswith(_DPAPI_PREFIX):
        return plaintext
    try:
        raw = plaintext.encode("utf-8")
        buf = ctypes.create_string_buffer(raw, len(raw))
        blob_in = _DATA_BLOB(len(raw), buf)
        blob_out = _DATA_BLOB()
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        # CRYPTPROTECT_UI_FORBIDDEN = 0x1
        if crypt32.CryptProtectData(
            ctypes.byref(blob_in),
            "VORION_SECRET",
            None,
            None,
            None,
            0x1,
            ctypes.byref(blob_out),
        ):
            try:
                enc = ctypes.string_at(blob_out.pbData, blob_out.cbData)
                return _DPAPI_PREFIX + base64.b64encode(enc).decode("ascii")
            finally:
                kernel32.LocalFree(blob_out.pbData)
    except Exception:
        pass
    return plaintext


def _dpapi_unprotect(value: str) -> str:
    """DPAPI ile şifrelenmiş veriyi yalnızca aynı Windows kullanıcısı oturumunda çözer."""
    if not value or not isinstance(value, str) or not value.startswith(_DPAPI_PREFIX):
        return value
    if os.name != "nt":
        return ""
    try:
        enc = base64.b64decode(value[len(_DPAPI_PREFIX):].encode("ascii"))
        buf = ctypes.create_string_buffer(enc, len(enc))
        blob_in = _DATA_BLOB(len(enc), buf)
        blob_out = _DATA_BLOB()
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        if crypt32.CryptUnprotectData(
            ctypes.byref(blob_in),
            None,
            None,
            None,
            None,
            0x1,
            ctypes.byref(blob_out),
        ):
            try:
                dec = ctypes.string_at(blob_out.pbData, blob_out.cbData)
                return dec.decode("utf-8")
            finally:
                kernel32.LocalFree(blob_out.pbData)
    except Exception:
        return ""
    return ""


DEFAULT_CONFIG = {
    "gemini_api_key": "",
    "voice": "Charon",
    "youtube_api_key": "",
    "youtube_channel_handle": "",
    "weather_location": "Izmir",
    # Gelişmiş Ayarlar (Search Grounding, Medya Üretimi, Google Drive, Uzman Modu)
    "google_search_grounding": False,
    "image_api_provider": "gemini",
    "image_api_key": "",
    "video_api_provider": "veo",
    "video_api_key": "",
    "music_api_provider": "suno",
    "music_api_key": "",
    "google_drive_client_id": "",
    "google_drive_client_secret": "",
    "google_drive_access_token": "",
    "active_expert_mode": "auto",
    "language_coach_target": "İngilizce",
    "language_coach_level": "B1",
    # v2.5.0 Yeni Ayarlar (Tema, Görünüm, Morning Brief, Deep Research, Self-Verify, PIN)
    "ui_theme": "dark-gold",
    "desktop_view_mode": "zen",
    "desktop_widget_order": ["time", "sys", "timer", "notes"],
    "morning_brief_enabled": True,
    "morning_brief_time": "08:00",
    "exam_dates": [],
    "deep_research_max_sources": 6,
    "self_verify_enabled": True,
    "personal_memory_rules": [],
    "desktop_pin_hash": "",
    "desktop_pin_salt": "",
}


def load_app_config() -> dict:
    config = dict(DEFAULT_CONFIG)
    needs_migration = False
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for k, v in raw.items():
                if k in _SENSITIVE_KEYS and isinstance(v, str) and v.strip():
                    if v.startswith(_DPAPI_PREFIX):
                        config[k] = _dpapi_unprotect(v)
                    elif v.startswith(_KEYCHAIN_PREFIX):
                        config[k] = _keychain_unprotect(v)
                    else:
                        config[k] = v
                        needs_migration = True
                else:
                    config[k] = v
    except Exception:
        pass
    if needs_migration and (os.name == "nt" or sys.platform == "darwin"):
        try:
            save_app_config({})
        except Exception:
            pass
    return config


def save_app_config(updates: dict) -> dict:
    config = load_app_config()
    for key, value in (updates or {}).items():
        if value is None:
            continue
        config[key] = value
    to_write = dict(config)
    for k in _SENSITIVE_KEYS:
        val = to_write.get(k)
        if isinstance(val, str) and val.strip():
            if os.name == "nt":
                to_write[k] = _dpapi_protect(val)
            elif sys.platform == "darwin":
                to_write[k] = _keychain_protect(k, val)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = CONFIG_PATH.with_suffix(".tmp")
    tmp_path.write_text(
        json.dumps(to_write, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )
    tmp_path.replace(CONFIG_PATH)
    return config


def get_app_config_value(key: str, default=None):
    return load_app_config().get(key, default)


def has_gemini_api_key() -> bool:
    value = str(get_app_config_value("gemini_api_key", "") or "").strip()
    return bool(value)
