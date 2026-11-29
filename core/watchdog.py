"""
V.O.R.I.O.N v2.1.0 — Başlangıç Watchdog & Otomatik Güvenli Mod (Safe Mode)
Uygulama ardışık 2 kez başlangıçta çökerse otomatik olarak eklentisiz Güvenli Mod'da
başlar, şüpheli eklentiyi devre dışı bırakır ve security_audit.log'a yazar.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from core.security_crypto import AuditLogger
from paths import data_path


class StartupWatchdog:
    def __init__(self, state_path: Path | None = None, audit_logger: AuditLogger | None = None):
        self.state_path = state_path or data_path("config", "watchdog_state.json")
        self.audit = audit_logger or AuditLogger()
        self.safe_mode = False
        self.disabled_plugins: list[str] = []

    def _load(self) -> dict:
        try:
            if self.state_path.exists():
                raw = json.loads(self.state_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    return raw
        except Exception:
            pass
        return {"consecutive_crashes": 0, "booting": False, "last_plugin": "", "disabled_plugins": []}

    def _save(self, data: dict):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.state_path)

    def begin_startup(self) -> tuple[bool, str]:
        """
        Açılış başında çağrılır.
        Dönüş: (safe_mode_active, status_message)
        """
        st = self._load()
        if st.get("booting"):
            st["consecutive_crashes"] = int(st.get("consecutive_crashes", 0)) + 1
        st["booting"] = True
        st["last_boot_ts"] = int(time.time())

        crashes = int(st.get("consecutive_crashes", 0))
        self.disabled_plugins = list(st.get("disabled_plugins") or [])

        if crashes >= 2:
            self.safe_mode = True
            suspect = str(st.get("last_plugin") or "").strip()
            if suspect and suspect not in self.disabled_plugins:
                self.disabled_plugins.append(suspect)
                st["disabled_plugins"] = self.disabled_plugins
            self._save(st)
            msg = f"Watchdog: Ardışık {crashes} açılış çökmesi tespit edildi — Eklentisiz GÜVENLİ MOD aktif."
            if suspect:
                msg += f" Şüpheli eklenti devre dışı bırakıldı: {suspect}"
            self.audit.write("WATCHDOG_SAFE", action_id="SAFE_MODE", status="ACTIVE", detail=msg)
            return True, msg

        self.safe_mode = False
        self._save(st)
        return False, "Normal başlangıç."

    def record_loading_plugin(self, plugin_name: str):
        st = self._load()
        st["last_plugin"] = str(plugin_name or "")
        self._save(st)

    def mark_boot_healthy(self):
        """Başlangıç tamamlandığında çağrılır; çökme sayacını sıfırlar."""
        st = self._load()
        st["booting"] = False
        st["consecutive_crashes"] = 0
        st["last_plugin"] = ""
        self._save(st)
