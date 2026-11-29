"""
V.O.R.I.O.N v2.0 — Strict Allowlist Command Dispatcher (Zero-Trust / No Raw RCE)
Buluttan gelen hiçbir metin asla os.system / subprocess(shell=True) / cmd.exe içine verilmez.
Yalnızca önceden tanımlı sabit `action_id` değerleri ve kesin tip/sınır doğrulamalı parametreler çalışır.
"""

from __future__ import annotations

import os
import sys
from typing import Any, Callable

import psutil

from actions.macros import load_macros, run_macro
from actions.media import control_media
from actions.open_app import open_app
from core.security_crypto import AuditLogger, CommandSecurityGuard

SAFE_APPS_ALLOWLIST = frozenset({
    "spotify",
    "chrome",
    "edge",
    "firefox",
    "safari",
    "vscode",
    "discord",
    "whatsapp",
    "telegram",
    "notepad",
    "notes",
    "calculator",
    "explorer",
    "finder",
    "notion",
})

ALLOWED_ACTIONS = frozenset({
    "LOCK_PC",
    "SLEEP_PC",
    "MEDIA_PLAY_PAUSE",
    "MEDIA_NEXT",
    "MEDIA_PREV",
    "VOLUME_SET",
    "OPEN_SAFE_APP",
    "GET_SYSTEM_STATS",
    "ORGANIZE_DOWNLOADS",
    "TAKE_SCREENSHOT",
    "RUN_SAFE_MACRO",
    "SYNC_NOTE",
})


def _set_system_volume_safe(level: int) -> str:
    """0-100 arası doğrulanmış integer ile sistem sesini güvenli ayarlar (shell=False)."""
    if sys.platform == "darwin":
        import subprocess
        subprocess.run(["osascript", "-e", f"set volume output volume {level}"], check=False, timeout=5)
        return f"Mac ses seviyesi %{level} olarak ayarlandı."
    if sys.platform.startswith("win"):
        # Harici shell çağrısı olmadan pycaw/COM yoksa medya adımlama fallback'i
        try:
            from ctypes import POINTER, cast
            from comtypes import CLSCTX_ALL  # type: ignore[import-not-found]
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # type: ignore[import-not-found]
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            return f"Sistem sesi %{level} olarak ayarlandı."
        except Exception:
            # Güvenli Win32 keybd_event fallback (0-50 adım)
            import ctypes
            user32 = ctypes.windll.user32
            for _ in range(50):
                user32.keybd_event(0xAE, 0, 0, 0)
                user32.keybd_event(0xAE, 0, 2, 0)
            steps = round(level / 2)
            for _ in range(steps):
                user32.keybd_event(0xAF, 0, 0, 0)
                user32.keybd_event(0xAF, 0, 2, 0)
            return f"Sistem sesi yaklaşık %{level} olarak ayarlandı."
    return "Bu platformda ses seviyesi ayarı desteklenmiyor."


class SafeCommandDispatcher:
    """Doğrulanmış komutları yalnızca Strict Allowlist üzerinden yürütür."""

    def __init__(
        self,
        guard: CommandSecurityGuard,
        *,
        lock_fn: Callable[[], tuple[bool, str]] | None = None,
        sleep_fn: Callable[[], tuple[bool, str]] | None = None,
        organize_downloads_fn: Callable[[], str] | None = None,
        screenshot_fn: Callable[[], str] | None = None,
        sync_note_fn: Callable[[str], str] | None = None,
    ):
        self.guard = guard
        self.audit: AuditLogger = guard.audit
        self._lock_fn = lock_fn
        self._sleep_fn = sleep_fn
        self._organize_downloads_fn = organize_downloads_fn
        self._screenshot_fn = screenshot_fn
        self._sync_note_fn = sync_note_fn

    def dispatch_packet(self, packet: dict[str, Any], now_utc: float | None = None) -> tuple[str, str]:
        """
        Komut paketini doğrular ve yürütür.
        Dönüş: (status, result_message) -> status in {"executed", "rejected", "failed"}
        """
        ok, reason = self.guard.verify_command_packet(packet, now_utc=now_utc)
        action_id = str((packet or {}).get("action_id") or "").strip()
        if not ok:
            return "rejected", reason

        if action_id not in ALLOWED_ACTIONS:
            self.audit.write("ALLOWLIST_DENY", action_id=action_id, status="REJECTED", detail="Allowlist dışı action_id")
            return "rejected", f"Güvenlik: '{action_id}' izin verilen aksiyon listesinde değil."

        params = packet.get("params") if isinstance(packet.get("params"), dict) else {}

        try:
            res = self._execute_allowed(action_id, params)
            self.audit.write("CMD_EXEC", action_id=action_id, status="EXECUTED", detail=res[:160])
            return "executed", res
        except ValueError as ve:
            self.audit.write("PARAM_DENY", action_id=action_id, status="REJECTED", detail=str(ve))
            return "rejected", f"Parametre doğrulama hatası: {ve}"
        except Exception as exc:
            self.audit.write("CMD_ERROR", action_id=action_id, status="FAILED", detail=str(exc))
            return "failed", f"Komut çalıştırma hatası: {exc}"

    def _execute_allowed(self, action_id: str, params: dict[str, Any]) -> str:
        if action_id == "LOCK_PC":
            if self._lock_fn:
                _, msg = self._lock_fn()
                return msg
            from remote_server import _lock_workstation
            _, msg = _lock_workstation()
            return msg

        if action_id == "SLEEP_PC":
            if self._sleep_fn:
                _, msg = self._sleep_fn()
                return msg
            from remote_server import _sleep_workstation
            _, msg = _sleep_workstation()
            return msg

        if action_id == "MEDIA_PLAY_PAUSE":
            return control_media("play_pause")

        if action_id == "MEDIA_NEXT":
            return control_media("next")

        if action_id == "MEDIA_PREV":
            return control_media("prev")

        if action_id == "VOLUME_SET":
            raw_level = params.get("level")
            if isinstance(raw_level, bool) or not isinstance(raw_level, int):
                raise ValueError("level kesinlikle 0-100 arası tam sayı (integer) olmalıdır.")
            if raw_level < 0 or raw_level > 100:
                raise ValueError("level 0 ile 100 arasında olmalıdır.")
            return _set_system_volume_safe(raw_level)

        if action_id == "OPEN_SAFE_APP":
            app = str(params.get("app") or "").strip().lower()
            if app not in SAFE_APPS_ALLOWLIST:
                raise ValueError(f"'{app}' güvenli uygulama beyaz listesinde değil.")
            return open_app(app)

        if action_id == "GET_SYSTEM_STATS":
            batt = psutil.sensors_battery()
            disk_root = (os.environ.get("SystemDrive", "C:") + "\\") if sys.platform.startswith("win") else "/"
            cpu = psutil.cpu_percent(interval=0.1)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage(disk_root).percent
            bp = round(batt.percent) if batt else 100
            return f"CPU: %{cpu:.0f} | RAM: %{ram:.0f} | Disk: %{disk:.0f} | Pil: %{bp}"

        if action_id == "ORGANIZE_DOWNLOADS":
            if self._organize_downloads_fn:
                return self._organize_downloads_fn()
            from actions.file_organizer import organize_folder_safe
            return organize_folder_safe(audit_logger=self.audit)

        if action_id == "TAKE_SCREENSHOT":
            if self._screenshot_fn:
                return self._screenshot_fn()
            from actions.screen_vision import analyze_screen
            query = str(params.get("query") or "Ekranda ne görüyorsun? Kısaca özetle.")[:200]
            return analyze_screen(query, target="full_screen")

        if action_id == "RUN_SAFE_MACRO":
            mname = str(params.get("macro_name") or "").strip().lower()
            macros = load_macros()
            if mname not in macros:
                raise ValueError(f"'{mname}' kayıtlı güvenli makro listesinde değil.")
            return run_macro(mname) or "Makro çalıştırılamadı."

        if action_id == "SYNC_NOTE":
            txt = str(params.get("text") or "").strip()
            if not txt or len(txt) > 1000:
                raise ValueError("Not metni 1 ile 1000 karakter arasında olmalıdır.")
            if self._sync_note_fn:
                return self._sync_note_fn(txt)
            from remote_server import add_shared_note
            add_shared_note(txt, source="cloud")
            return f"Ortak not kaydedildi ({len(txt)} karakter)."

        raise ValueError(f"Desteklenmeyen aksiyon: {action_id}")
