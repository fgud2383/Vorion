"""
VORION v2.1.0 — Faz 2 Testleri (Acil Anahtar Döndürme, Screen Vision Gizlilik Kara Listesi,
Eklenti İzin Manifestosu & Watchdog Safe Mode)
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from actions.screen_vision import check_vision_privacy_block
from core.cloud_bridge import HybridCloudBridge
from core.plugin_manager import PluginRegistry
from core.security_crypto import AuditLogger
from core.watchdog import StartupWatchdog


class TestPhase2V21ZeroTrustHardening(unittest.TestCase):
    def test_screen_vision_privacy_blacklist(self):
        blocked, _ = check_vision_privacy_block("Kasam - Bitwarden", "bitwarden.exe")
        self.assertTrue(blocked)
        blocked2, _ = check_vision_privacy_block("Garanti BBVA İnternet Bankacılığı - Chrome", "chrome.exe")
        self.assertTrue(blocked2)
        blocked3, _ = check_vision_privacy_block(".env - Visual Studio Code", "code.exe")
        self.assertTrue(blocked3)
        ok_blocked, _ = check_vision_privacy_block("main.py - Visual Studio Code", "code.exe")
        self.assertFalse(ok_blocked)

    def test_plugin_manifest_permissions_enforced(self):
        with tempfile.TemporaryDirectory() as td:
            pdir = Path(td) / "plugins"
            pdir.mkdir()

            # 1) Manifesti olmayan eklenti reddedilmeli
            (pdir / "bad_no_manifest.py").write_text("def register(ctx): pass\n", encoding="utf-8")

            # 2) Yalnızca clipboard izni olan eklenti serial_port çağırırsa engellenmeli
            good_dir = pdir / "demo_plug"
            good_dir.mkdir()
            (good_dir / "manifest.json").write_text(
                json.dumps({"name": "demo_plug", "version": "1.0", "permissions": ["clipboard"]}),
                encoding="utf-8",
            )
            (good_dir / "plugin.py").write_text(
                "def register(ctx):\n"
                "    ctx.add_tool('plug_ok', lambda: 'ALLOWED', required_permission='clipboard')\n"
                "    ctx.add_tool('plug_deny', lambda: 'SHOULD_FAIL', required_permission='serial_port')\n",
                encoding="utf-8",
            )

            audit = AuditLogger(log_path=Path(td) / "audit.log")
            reg = PluginRegistry(audit_logger=audit)
            loaded = reg.load_all(extra_dirs=[pdir])
            statuses = {p["name"]: p["status"] for p in loaded}
            self.assertEqual(statuses["bad_no_manifest"], "rejected")
            self.assertEqual(statuses["demo_plug"], "loaded")
            self.assertEqual(reg.call_tool("plug_ok", {}), "ALLOWED")
            denied_msg = reg.call_tool("plug_deny", {})
            self.assertIn("tanımlı değil", denied_msg)

    def test_watchdog_triggers_safe_mode_after_two_consecutive_crashes(self):
        with tempfile.TemporaryDirectory() as td:
            st_path = Path(td) / "watchdog.json"
            audit = AuditLogger(log_path=Path(td) / "audit.log")

            # 1. açılış çöker (mark_boot_healthy çağrılmıyor)
            w1 = StartupWatchdog(state_path=st_path, audit_logger=audit)
            sm1, _ = w1.begin_startup()
            self.assertFalse(sm1)
            w1.record_loading_plugin("faulty_plug")

            # 2. açılış da çöker -> consecutive_crashes = 1
            w2 = StartupWatchdog(state_path=st_path, audit_logger=audit)
            sm2, _ = w2.begin_startup()
            self.assertFalse(sm2)
            w2.record_loading_plugin("faulty_plug")

            # 3. açılış -> ardışık 2 çökme algılanır -> SAFE MODE + faulty_plug devre dışı
            w3 = StartupWatchdog(state_path=st_path, audit_logger=audit)
            sm3, msg3 = w3.begin_startup()
            self.assertTrue(sm3, msg3)
            self.assertIn("faulty_plug", w3.disabled_plugins)
            w3.mark_boot_healthy()

            # Sağlıklı kapanıştan sonra normal moda dönmeli
            w4 = StartupWatchdog(state_path=st_path, audit_logger=audit)
            sm4, _ = w4.begin_startup()
            self.assertFalse(sm4)

    def test_emergency_key_rotation_revokes_sessions(self):
        class FakeRemote:
            def __init__(self):
                import threading
                self._lock = threading.Lock()
                self._tokens = {"old_tok": 9999999999.0}

        fake_rm = FakeRemote()
        with tempfile.TemporaryDirectory() as td:
            bridge = HybridCloudBridge()
            bridge.audit = AuditLogger(log_path=Path(td) / "audit.log")
            old_secret = bridge._get_shared_secret()
            ok, msg = bridge.emergency_revoke_and_rotate_secret(remote_server=fake_rm)
            self.assertTrue(ok, msg)
            self.assertEqual(len(fake_rm._tokens), 0)
            self.assertNotEqual(bridge._get_shared_secret(), old_secret)
            self.assertGreaterEqual(len(bridge._get_shared_secret()), 64)


if __name__ == "__main__":
    unittest.main()
