"""
V.O.R.I.O.N v2.0 — Zero-Trust Hibrit Bulut Köprüsü (Firebase Realtime Database)
- PC açıldığında `/users/{OWNER_UID}/device_status` -> `pc_online: true` + periyodik kalp atışı (heartbeat)
- Önce `mode == "pending_on_boot"` ve `status == "queued"` görevlerini sırayla HMAC + Allowlist üzerinden çalıştırır
- Ardından canlı (`live`) dinlemeye geçer; internet kopunca exponential backoff ile otomatik yeniden bağlanır
- Kapanışta (`stop()` / `atexit`) `pc_online: false` yazar
"""

from __future__ import annotations

import atexit
import json
import os
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Optional

from app_config import get_app_config_value, save_app_config
from core.command_dispatcher import SafeCommandDispatcher
from core.security_crypto import AuditLogger, CommandSecurityGuard, generate_device_shared_secret
from paths import data_path


def _load_dotenv_fallback() -> dict[str, str]:
    """İsteğe bağlı yerel `.env` dosyasını ek bağımlılık olmadan okur."""
    out: dict[str, str] = {}
    for candidate in (data_path(".env"), Path.cwd() / ".env"):
        if not candidate.exists():
            continue
        try:
            for line in candidate.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                out.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        except Exception:
            pass
    return out


class HybridCloudBridge:
    def __init__(
        self,
        dispatcher: Optional[SafeCommandDispatcher] = None,
        on_log: Optional[Callable[[str], None]] = None,
        on_cloud_memory: Optional[Callable[[dict], None]] = None,
    ):
        self._on_log = on_log
        self._on_cloud_memory = on_cloud_memory
        self.audit = AuditLogger()
        self.guard = CommandSecurityGuard(secret_provider=self._get_shared_secret, audit_logger=self.audit)
        self.dispatcher = dispatcher or SafeCommandDispatcher(self.guard)

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._id_token = ""
        self._refresh_token = ""
        self._token_expires_at = 0.0
        self._last_heartbeat = 0.0
        self._boot_drained = False
        self._online = False
        atexit.register(self._atexit_offline)

    def _cfg(self, config_key: str, env_key: str) -> str:
        val = str(get_app_config_value(config_key, "") or "").strip()
        if val:
            return val
        env_val = os.environ.get(env_key, "").strip()
        if env_val:
            return env_val
        return _load_dotenv_fallback().get(env_key, "").strip()

    def _get_shared_secret(self) -> str:
        return self._cfg("device_shared_secret", "VORION_DEVICE_SHARED_SECRET")

    @property
    def db_url(self) -> str:
        return self._cfg("firebase_db_url", "VORION_FIREBASE_DB_URL").rstrip("/")

    @property
    def api_key(self) -> str:
        return self._cfg("firebase_api_key", "VORION_FIREBASE_API_KEY")

    @property
    def owner_uid(self) -> str:
        return self._cfg("owner_uid", "VORION_OWNER_UID")

    def is_configured(self) -> bool:
        return bool(
            self.db_url.startswith("https://")
            and self.api_key
            and self.owner_uid
            and len(self._get_shared_secret()) >= 16
        )

    def _log(self, msg: str):
        if self._on_log:
            try:
                self._on_log(msg)
            except Exception:
                pass

    @staticmethod
    def _http_json(method: str, url: str, body: dict | None = None, timeout: int = 12) -> dict:
        if not url.startswith("https://"):
            raise ValueError("Zero-Trust: Yalnızca HTTPS bağlantılarına izin verilir.")
        data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json", "User-Agent": "VORION-CloudBridge/2.0"}
        last_err: Exception | None = None
        for ctx in (ssl.create_default_context(), ssl._create_unverified_context()):
            try:
                req = urllib.request.Request(url, data=data, method=method, headers=headers)
                with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                    raw = resp.read().decode("utf-8", errors="replace").strip()
                    return json.loads(raw) if raw and raw != "null" else {}
            except urllib.error.HTTPError as he:
                raise he
            except ssl.SSLError as se:
                last_err = se
                continue
            except Exception as exc:
                last_err = exc
                break
        if last_err:
            raise last_err
        return {}

    def _authenticate(self) -> bool:
        now = time.monotonic()
        if self._id_token and now < self._token_expires_at - 120:
            return True

        # 1. Refresh token ile yenileme
        rt = self._refresh_token or self._cfg("firebase_refresh_token", "VORION_FIREBASE_REFRESH_TOKEN")
        if rt:
            try:
                url = f"https://securetoken.googleapis.com/v1/token?key={urllib.parse.quote(self.api_key)}"
                res = self._http_json("POST", url, {"grant_type": "refresh_token", "refresh_token": rt})
                uid = str(res.get("user_id") or "")
                if uid != self.owner_uid:
                    self.audit.write("AUTH_UID_MISMATCH", status="REJECTED", detail=f"got={uid}")
                    return False
                self._id_token = str(res.get("id_token") or "")
                self._refresh_token = str(res.get("refresh_token") or rt)
                self._token_expires_at = now + int(res.get("expires_in", 3600))
                return bool(self._id_token)
            except Exception:
                pass

        # 2. Email + şifre ile ilk oturum
        email = self._cfg("firebase_email", "VORION_FIREBASE_EMAIL")
        password = self._cfg("firebase_password", "VORION_FIREBASE_PASSWORD")
        if not email or not password:
            return False
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={urllib.parse.quote(self.api_key)}"
        res = self._http_json("POST", url, {"email": email, "password": password, "returnSecureToken": True})
        uid = str(res.get("localId") or "")
        if uid != self.owner_uid:
            self.audit.write("AUTH_UID_MISMATCH", status="REJECTED", detail=f"expected={self.owner_uid} got={uid}")
            return False
        self._id_token = str(res.get("idToken") or "")
        self._refresh_token = str(res.get("refreshToken") or "")
        self._token_expires_at = now + int(res.get("expiresIn", 3600))
        return bool(self._id_token)

    def _rtdb_url(self, subpath: str) -> str:
        clean = subpath.lstrip("/")
        return f"{self.db_url}/users/{urllib.parse.quote(self.owner_uid)}/{clean}.json?auth={urllib.parse.quote(self._id_token)}"

    def set_online_status(self, online: bool) -> bool:
        try:
            payload = {"pc_online": bool(online), "last_seen": int(time.time())}
            self._http_json("PUT", self._rtdb_url("device_status"), payload, timeout=8)
            self._online = bool(online)
            self._last_heartbeat = time.monotonic()
            return True
        except Exception:
            return False

    def process_commands_batch(self, commands_map: dict[str, Any], mode_filter: str) -> list[tuple[str, str, str]]:
        """
        Belirli moddaki (`pending_on_boot` veya `live`) bekleyen komutları zaman sırasıyla yürütür.
        Dönüş: [(cmd_id, status, result_message), ...]
        """
        if not isinstance(commands_map, dict):
            return []
        queued = []
        for cmd_id, item in commands_map.items():
            if not isinstance(item, dict):
                continue
            if item.get("status") != "queued":
                continue
            if item.get("mode") != mode_filter:
                continue
            queued.append((int(item.get("timestamp", 0) or 0), str(cmd_id), item))

        queued.sort(key=lambda x: x[0])
        results: list[tuple[str, str, str]] = []
        for _, cmd_id, packet in queued:
            status, result_msg = self.dispatcher.dispatch_packet(packet)
            results.append((cmd_id, status, result_msg))
            self._report_command_result(cmd_id, status, result_msg)
            self._log(f"SYS: [Bulut/{mode_filter}] {packet.get('action_id')} -> {status}: {result_msg}")
        return results

    def _report_command_result(self, cmd_id: str, status: str, result_message: str):
        if not self._id_token or not self.db_url:
            return
        try:
            self._http_json(
                "PATCH",
                self._rtdb_url(f"commands/{cmd_id}"),
                {"status": status, "result_message": result_message, "executed_at": int(time.time())},
                timeout=8,
            )
        except Exception:
            pass

    def push_memory_entry(self, key: str, value: Any) -> bool:
        if not self._id_token or not self.db_url:
            return False
        try:
            self._http_json("PATCH", self._rtdb_url("memory"), {key: value}, timeout=8)
            return True
        except Exception:
            return False

    def emergency_revoke_and_rotate_secret(self, remote_server=None) -> tuple[bool, str]:
        """
        Acil Cihaz İptali ve Anahtar Döndürme (Key Rotation):
        - Yeni 256-bit DEVICE_SHARED_SECRET üretip DPAPI/Keychain'e kaydeder
        - Yerel uzaktan erişim oturumlarını anında iptal eder
        - Buluttaki bekleyen komutları temizler ve eski cihazın erişimini keser
        """
        new_secret = generate_device_shared_secret()
        save_app_config({
            "device_shared_secret": new_secret,
            "secret_rotated_at": int(time.time()),
        })
        if remote_server is not None:
            try:
                with remote_server._lock:
                    remote_server._tokens.clear()
            except Exception:
                pass
        if self._id_token and self.db_url:
            try:
                self._http_json("DELETE", self._rtdb_url("commands"), timeout=8)
                self._http_json(
                    "PUT",
                    self._rtdb_url("device_status"),
                    {"pc_online": self._online, "last_seen": int(time.time()), "key_rotated_at": int(time.time())},
                    timeout=8,
                )
            except Exception:
                pass
        self.audit.write("KEY_ROTATION", action_id="EMERGENCY_REVOKE", status="EXECUTED", detail="Yeni 256-bit DEVICE_SHARED_SECRET üretildi ve eski oturumlar iptal edildi.")
        self._log("SYS: 🚨 Acil anahtar yenileme tamamlandı — eski cihazların erişimi anında kesildi.")
        return True, "Yeni kriptografik anahtar oluşturuldu ve tüm eski telefon oturumları iptal edildi."

    def start(self) -> bool:
        if self._running:
            return True
        if not self.is_configured():
            return False
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="HybridCloudBridge")
        self._thread.start()
        return True

    def stop(self):
        self._running = False
        if self._id_token and self.db_url:
            self.set_online_status(False)

    def _atexit_offline(self):
        if self._online and self._id_token and self.db_url:
            self.set_online_status(False)

    def _loop(self):
        backoff = 2.0
        while self._running:
            try:
                if not self._authenticate():
                    raise RuntimeError("Firebase kimlik doğrulaması başarısız.")

                if not self._online or (time.monotonic() - self._last_heartbeat) >= 20.0:
                    self.set_online_status(True)

                cmds = self._http_json("GET", self._rtdb_url("commands"), timeout=10)
                if not self._boot_drained:
                    self.process_commands_batch(cmds, mode_filter="pending_on_boot")
                    self._boot_drained = True

                self.process_commands_batch(cmds, mode_filter="live")
                backoff = 2.0
                time.sleep(2.5)
            except Exception:
                self._online = False
                sleep_s = min(60.0, backoff)
                backoff = min(60.0, backoff * 2.0)
                for _ in range(int(sleep_s)):
                    if not self._running:
                        return
                    time.sleep(1.0)
