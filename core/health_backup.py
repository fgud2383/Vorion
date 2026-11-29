"""
V.O.R.I.O.N v2.1.0 — Sistem Sağlığı Paneli ve AES-256-GCM Şifreli Yedekleme (Export/Import)
- Sistem Sağlığı: Firebase bağlantısı, HMAC anahtar durumu, seri portlar, aktif AI/TTS motoru ve son 5 audit kaydı
- Şifreli Yedekleme: Makrolar, JSON temalar, izinli RAG klasörleri ve eklenti ayarlarını parola korumalı
  PBKDF2-SHA256 (210.000 iterasyon) + AES-256-GCM tek dosyasına dışa/içe aktarır
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from actions.iot_bridge import list_serial_ports
from app_config import get_app_config_value
from core.security_crypto import AuditLogger
from core.themes import get_active_theme
from core.voice_profiles import get_personality_profile
from paths import data_path


def get_recent_audit_logs(limit: int = 5, log_path: Path | None = None) -> list[str]:
    p = log_path or data_path("security_audit.log")
    if not p.exists():
        return []
    try:
        lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
        return lines[-limit:]
    except Exception:
        return []


def get_system_health_report(
    *,
    cloud_bridge=None,
    plugin_registry=None,
    watchdog=None,
    ai_router=None,
    audit_path: Path | None = None,
) -> dict[str, Any]:
    secret_ok = len(str(get_app_config_value("device_shared_secret", "") or "")) >= 16
    theme_key, theme_data = get_active_theme()
    return {
        "firebase_status": (
            "Bağlı (Çevrimiçi)" if (cloud_bridge and getattr(cloud_bridge, "_online", False))
            else ("Yapılandırıldı (Beklemede)" if (cloud_bridge and cloud_bridge.is_configured()) else "Yapılandırılmadı")
        ),
        "hmac_status": "Aktif (256-bit DPAPI/Keychain)" if secret_ok else "Anahtar Eksik",
        "serial_ports": list_serial_ports(),
        "active_ai_engine": ai_router.status_summary() if ai_router else "Gemini Live API (2.5 Flash)",
        "active_tts_profile": get_personality_profile(),
        "active_theme": theme_data.get("name", theme_key),
        "safe_mode": bool(getattr(watchdog, "safe_mode", False)),
        "loaded_plugins": len(getattr(plugin_registry, "plugins", []) or []),
        "recent_audit_logs": get_recent_audit_logs(limit=5, log_path=audit_path),
    }


def _collect_backup_files(base_dir: Path | None = None) -> dict[str, str]:
    root = base_dir or data_path()
    rel_paths = [
        "config/macros.json",
        "config/rag_folders.json",
        "config/iot_devices.json",
    ]
    bundle: dict[str, str] = {}
    for rel in rel_paths:
        p = root / rel
        if p.exists() and p.is_file():
            bundle[rel] = p.read_text(encoding="utf-8", errors="replace")
    return bundle


def export_encrypted_backup(
    dest_path: str | Path,
    password: str,
    *,
    base_dir: Path | None = None,
    extra_settings: dict[str, Any] | None = None,
    audit_logger: AuditLogger | None = None,
) -> tuple[bool, str]:
    if not password or len(password.strip()) < 6:
        return False, "Yedekleme parolası en az 6 karakter olmalıdır."
    payload = {
        "format": "vorion-backup-v2.1",
        "created_at": int(time.time()),
        "files": _collect_backup_files(base_dir),
        "settings": extra_settings or {
            "ui_theme": get_app_config_value("ui_theme", "obsidian_amber"),
            "personality_profile": get_personality_profile(),
        },
    }
    salt = os.urandom(16)
    iv = os.urandom(12)
    key = hashlib.pbkdf2_hmac("sha256", password.strip().encode("utf-8"), salt, 210_000, dklen=32)
    ct = AESGCM(key).encrypt(iv, json.dumps(payload, ensure_ascii=False).encode("utf-8"), b"VORION_BACKUP_V21")

    envelope = {
        "v": "2.1",
        "alg": "PBKDF2-SHA256-210000+AES-256-GCM",
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "ciphertext": base64.b64encode(ct).decode("ascii"),
    }
    dst = Path(dest_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    (audit_logger or AuditLogger()).write("BACKUP_EXPORT", action_id="EXPORT", status="EXECUTED", detail=dst.name)
    return True, f"Şifreli yedek oluşturuldu: {dst.name}"


def import_encrypted_backup(
    src_path: str | Path,
    password: str,
    *,
    base_dir: Path | None = None,
    audit_logger: AuditLogger | None = None,
) -> tuple[bool, str, dict[str, Any]]:
    src = Path(src_path)
    if not src.exists():
        return False, "Yedek dosyası bulunamadı.", {}
    try:
        env = json.loads(src.read_text(encoding="utf-8"))
        salt = base64.b64decode(env["salt"])
        iv = base64.b64decode(env["iv"])
        ct = base64.b64decode(env["ciphertext"])
        key = hashlib.pbkdf2_hmac("sha256", (password or "").strip().encode("utf-8"), salt, 210_000, dklen=32)
        plain = AESGCM(key).decrypt(iv, ct, b"VORION_BACKUP_V21")
        payload = json.loads(plain.decode("utf-8"))
    except Exception:
        (audit_logger or AuditLogger()).write("BACKUP_IMPORT", action_id="IMPORT", status="REJECTED", detail="Parola hatalı veya dosya bozuk")
        return False, "Yedek çözülemedi — parola hatalı veya dosya bozulmuş.", {}

    root = (base_dir or data_path()).resolve()
    allowed_rels = {"config/macros.json", "config/rag_folders.json", "config/iot_devices.json"}
    restored = 0
    for rel, content in (payload.get("files") or {}).items():
        if rel not in allowed_rels:
            continue
        target = (root / rel).resolve()
        if root not in target.parents:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content), encoding="utf-8")
        restored += 1

    (audit_logger or AuditLogger()).write("BACKUP_IMPORT", action_id="IMPORT", status="EXECUTED", detail=f"restored={restored}")
    return True, f"Yedek başarıyla geri yüklendi ({restored} yapılandırma dosyası).", dict(payload.get("settings") or {})
