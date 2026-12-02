"""
V.O.R.I.O.N v2.1.0 — Tek Kullanımlık Şifreli QR Kod Eşleştirme (Zero-Trust Pairing)
PC ekranında 5 dakika geçerli, tek kullanımlık 6 haneli PIN ile AES-256-GCM şifrelenmiş
QR eşleştirme paketi üretir; Android tarayıp PIN ile çözdüğünde DEVICE_SHARED_SECRET
otomatik olarak donanım Keystore'a aktarılır.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PAIRING_TTL_SECONDS = 60  # 60 saniye (tek kullanımlık, kısa ömürlü güvenlik)


def _derive_key(pin: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 150_000, dklen=32)


class OneTimeQRPairing:
    def __init__(self):
        self._active_token_id = ""
        self._consumed_ids: set[str] = set()

    def create_pairing_bundle(
        self,
        *,
        device_shared_secret: str,
        username: str = "",
        firebase_db_url: str = "",
        owner_uid: str = "",
    ) -> dict[str, Any]:
        if not device_shared_secret or len(device_shared_secret) < 16:
            raise ValueError("DEVICE_SHARED_SECRET en az 16 karakter olmalıdır.")
        pin = f"{secrets.randbelow(900000) + 100000}"
        pair_id = secrets.token_hex(12)
        expires_at = int(time.time()) + PAIRING_TTL_SECONDS

        inner = {
            "pair_id": pair_id,
            "device_shared_secret": device_shared_secret,
            "username": username,
            "firebase_db_url": firebase_db_url,
            "owner_uid": owner_uid,
            "expires_at": expires_at,
        }
        salt = os.urandom(16)
        iv = os.urandom(12)
        key = _derive_key(pin, salt)
        ct = AESGCM(key).encrypt(iv, json.dumps(inner, ensure_ascii=False).encode("utf-8"), b"VORION_PAIR_V21")

        envelope = {
            "v": 21,
            "s": base64.b64encode(salt).decode("ascii"),
            "n": base64.b64encode(iv).decode("ascii"),
            "c": base64.b64encode(ct).decode("ascii"),
        }
        qr_uri = "vorion-pair://v21/" + base64.urlsafe_b64encode(
            json.dumps(envelope, separators=(",", ":")).encode("utf-8")
        ).decode("ascii")

        self._active_token_id = pair_id
        return {
            "qr_uri": qr_uri,
            "pin": pin,
            "pair_id": pair_id,
            "expires_at": expires_at,
        }

    def decrypt_and_consume(self, qr_uri: str, pin: str, now_utc: int | None = None) -> tuple[bool, dict[str, Any] | str]:
        if not qr_uri or not qr_uri.startswith("vorion-pair://v21/"):
            return False, "Geçersiz VORION QR eşleştirme formatı."
        try:
            raw_b64 = qr_uri[len("vorion-pair://v21/"):].strip()
            env = json.loads(base64.urlsafe_b64decode(raw_b64.encode("ascii")).decode("utf-8"))
            salt = base64.b64decode(env["s"])
            iv = base64.b64decode(env["n"])
            ct = base64.b64decode(env["c"])
            key = _derive_key((pin or "").strip(), salt)
            plain = AESGCM(key).decrypt(iv, ct, b"VORION_PAIR_V21")
            data = json.loads(plain.decode("utf-8"))
        except Exception:
            return False, "QR kodu çözülemedi — PIN hatalı veya paket bozuk."

        pair_id = str(data.get("pair_id") or "")
        expires_at = int(data.get("expires_at") or 0)
        now_s = int(now_utc if now_utc is not None else time.time())
        if now_s > expires_at:
            return False, "QR eşleştirme kodunun süresi dolmuş."
        if pair_id in self._consumed_ids:
            return False, "Bu tek kullanımlık QR eşleştirme kodu zaten kullanıldı."
        self._consumed_ids.add(pair_id)
        return True, data
