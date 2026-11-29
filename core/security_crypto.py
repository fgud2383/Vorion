"""
V.O.R.I.O.N v2.0 — Zero-Trust Kriptografi, Replay Koruması, Rate Limiter ve Audit Log
- HMAC-SHA256 kanonik JSON imzalama ve sabit zamanlı doğrulama
- UUID v4 tek kullanımlık Nonce önbelleği (diskte kalıcı, replay saldırılarını önler)
- Live komutlar için 30 saniye timestamp penceresi; pending_on_boot için tek kullanımlık nonce + 7 gün maks ömür
- Dakikada maksimum 15 komut hız sınırı (aşımında geçici kilit)
- security_audit.log denetim günlüğü
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from paths import data_path

LIVE_MAX_SKEW_SECONDS = 30
BOOT_MAX_AGE_SECONDS = 7 * 24 * 3600
RATE_LIMIT_MAX_PER_MIN = 15
RATE_LIMIT_LOCKOUT_SECONDS = 120
MAX_STORED_NONCES = 5000

_UUID_V4_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def canonical_payload_bytes(
    action_id: str,
    params: dict[str, Any] | None,
    mode: str,
    timestamp: int | float,
    nonce: str,
) -> bytes:
    """Windows (Python) ve Android (Java/JS) arasında birebir aynı kanonik JSON çıktısı üretir."""
    canonical_obj = {
        "action_id": str(action_id or "").strip(),
        "mode": str(mode or "live").strip(),
        "nonce": str(nonce or "").strip(),
        "params": params if isinstance(params, dict) else {},
        "timestamp": int(timestamp),
    }
    encoded = json.dumps(canonical_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return encoded.encode("utf-8")


def compute_hmac_signature(
    secret: str,
    action_id: str,
    params: dict[str, Any] | None,
    mode: str,
    timestamp: int | float,
    nonce: str,
) -> str:
    if not secret or len(secret) < 16:
        raise ValueError("DEVICE_SHARED_SECRET en az 16 karakter olmalıdır.")
    payload = canonical_payload_bytes(action_id, params, mode, timestamp, nonce)
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def build_signed_command(
    secret: str,
    action_id: str,
    params: dict[str, Any] | None = None,
    mode: str = "live",
    timestamp: int | None = None,
    nonce: str | None = None,
) -> dict[str, Any]:
    ts = int(timestamp if timestamp is not None else time.time())
    nc = str(nonce or uuid.uuid4())
    safe_params = params if isinstance(params, dict) else {}
    sig = compute_hmac_signature(secret, action_id, safe_params, mode, ts, nc)
    return {
        "action_id": action_id,
        "params": safe_params,
        "mode": mode,
        "timestamp": ts,
        "nonce": nc,
        "signature": sig,
        "status": "queued",
    }


def generate_device_shared_secret() -> str:
    return secrets.token_hex(32)


class AuditLogger:
    def __init__(self, log_path: Path | None = None):
        self.path = log_path or data_path("security_audit.log")
        self._lock = threading.Lock()

    def write(self, event: str, action_id: str = "", status: str = "", detail: str = ""):
        ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        safe_detail = str(detail or "").replace("\r", " ").replace("\n", " ")[:400]
        line = f"{ts} | {event:<14} | action={action_id or '-':<20} | status={status or '-':<12} | {safe_detail}\n"
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with open(self.path, "a", encoding="utf-8") as fh:
                    fh.write(line)
            except Exception:
                pass


class CommandSecurityGuard:
    """Zero-Trust komut doğrulayıcı: HMAC-SHA256 + Nonce Replay + Timestamp + Rate Limit + Audit."""

    def __init__(
        self,
        secret_provider,
        nonce_path: Path | None = None,
        audit_logger: AuditLogger | None = None,
    ):
        self._secret_provider = secret_provider
        self._nonce_path = nonce_path or data_path("memory", "used_nonces.json")
        self.audit = audit_logger or AuditLogger()
        self._lock = threading.Lock()
        self._used_nonces: dict[str, int] = self._load_nonces()
        self._cmd_timestamps: list[float] = []
        self._locked_until: float = 0.0

    def _load_nonces(self) -> dict[str, int]:
        try:
            if self._nonce_path.exists():
                raw = json.loads(self._nonce_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    return {str(k): int(v) for k, v in raw.items()}
        except Exception:
            pass
        return {}

    def _save_nonces(self):
        try:
            if len(self._used_nonces) > MAX_STORED_NONCES:
                # En eski nonceları buda
                items = sorted(self._used_nonces.items(), key=lambda kv: kv[1])
                self._used_nonces = dict(items[-MAX_STORED_NONCES:])
            self._nonce_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._nonce_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._used_nonces), encoding="utf-8")
            tmp.replace(self._nonce_path)
        except Exception:
            pass

    def check_rate_limit(self) -> tuple[bool, str]:
        now = time.monotonic()
        with self._lock:
            if self._locked_until > now:
                rem = int(self._locked_until - now) + 1
                return False, f"Hız sınırı kilidi aktif ({rem} sn kaldı)."
            self._cmd_timestamps = [t for t in self._cmd_timestamps if now - t < 60.0]
            if len(self._cmd_timestamps) >= RATE_LIMIT_MAX_PER_MIN:
                self._locked_until = now + RATE_LIMIT_LOCKOUT_SECONDS
                self.audit.write(
                    "RATE_LIMITED",
                    status="LOCKED",
                    detail=f"1 dakikada >{RATE_LIMIT_MAX_PER_MIN} komut — {RATE_LIMIT_LOCKOUT_SECONDS}s kilitlendi",
                )
                return False, f"1 dakikada {RATE_LIMIT_MAX_PER_MIN} komut sınırı aşıldı; sistem geçici kilitlendi."
            self._cmd_timestamps.append(now)
            return True, "ok"

    def verify_command_packet(self, packet: dict[str, Any], now_utc: float | None = None) -> tuple[bool, str]:
        if not isinstance(packet, dict):
            self.audit.write("VERIFY_FAIL", status="REJECTED", detail="Geçersiz paket tipi")
            return False, "Geçersiz komut paketi."

        action_id = str(packet.get("action_id") or "").strip()
        mode = str(packet.get("mode") or "").strip()
        nonce = str(packet.get("nonce") or "").strip()
        signature = str(packet.get("signature") or "").strip().lower()
        params = packet.get("params") if isinstance(packet.get("params"), dict) else {}

        # 1. Rate Limit kontrolü
        allowed, rl_msg = self.check_rate_limit()
        if not allowed:
            self.audit.write("VERIFY_FAIL", action_id=action_id, status="RATE_LIMITED", detail=rl_msg)
            return False, rl_msg

        # 2. Alan ve tip doğrulaması
        if not action_id or mode not in ("live", "pending_on_boot"):
            self.audit.write("VERIFY_FAIL", action_id=action_id, status="REJECTED", detail=f"Geçersiz mode={mode}")
            return False, "Geçersiz action_id veya mode."

        if not _UUID_V4_RE.match(nonce):
            self.audit.write("VERIFY_FAIL", action_id=action_id, status="REJECTED", detail="Geçersiz UUID v4 nonce")
            return False, "Geçersiz nonce formatı (UUID v4 gerekli)."

        if len(signature) != 64 or any(c not in "0123456789abcdef" for c in signature):
            self.audit.write("VERIFY_FAIL", action_id=action_id, status="REJECTED", detail="Geçersiz imza formatı")
            return False, "Geçersiz HMAC-SHA256 imza formatı."

        try:
            ts = int(packet.get("timestamp"))
        except (TypeError, ValueError):
            self.audit.write("VERIFY_FAIL", action_id=action_id, status="REJECTED", detail="Geçersiz timestamp")
            return False, "Geçersiz timestamp."

        # 3. Timestamp pencere kontrolü
        now_s = int(now_utc if now_utc is not None else time.time())
        skew = abs(now_s - ts)
        if mode == "live" and skew > LIVE_MAX_SKEW_SECONDS:
            self.audit.write("REPLAY_TIME", action_id=action_id, status="REJECTED", detail=f"skew={skew}s > 30s")
            return False, f"Canlı komut zaman aşımı ({skew}s > {LIVE_MAX_SKEW_SECONDS}s)."
        if mode == "pending_on_boot" and (now_s - ts > BOOT_MAX_AGE_SECONDS or ts - now_s > 300):
            self.audit.write("REPLAY_TIME", action_id=action_id, status="REJECTED", detail=f"boot_age={now_s - ts}s")
            return False, "Bekleyen görev zaman damgası geçersiz."

        # 4. Paylaşılan gizli anahtar ve HMAC-SHA256 sabit zamanlı doğrulama
        secret = str(self._secret_provider() or "").strip()
        if len(secret) < 16:
            self.audit.write("CONFIG_ERR", action_id=action_id, status="REJECTED", detail="DEVICE_SHARED_SECRET eksik")
            return False, "DEVICE_SHARED_SECRET yapılandırılmamış."

        expected_sig = compute_hmac_signature(secret, action_id, params, mode, ts, nonce)
        if not hmac.compare_digest(signature, expected_sig):
            self.audit.write("BAD_SIGNATURE", action_id=action_id, status="REJECTED", detail=f"nonce={nonce[:8]}")
            return False, "HMAC-SHA256 imza doğrulaması başarısız!"

        # 5. Tek kullanımlık Nonce replay kontrolü
        with self._lock:
            if nonce in self._used_nonces:
                self.audit.write("REPLAY_NONCE", action_id=action_id, status="REJECTED", detail=f"duplicate nonce={nonce}")
                return False, "Replay saldırısı engellendi (bu nonce daha önce kullanıldı)."
            self._used_nonces[nonce] = now_s
            self._save_nonces()

        return True, "OK"
