"""
VORION v2.0 — Faz 1 Zero-Trust Güvenlik, Kriptografi, Allowlist ve Hibrit Köprü Testleri
"""

from __future__ import annotations

import json
import tempfile
import time
import unittest
from pathlib import Path

from core.cloud_bridge import HybridCloudBridge
from core.command_dispatcher import SafeCommandDispatcher
from core.security_crypto import (
    AuditLogger,
    CommandSecurityGuard,
    build_signed_command,
    generate_device_shared_secret,
)


class TestPhase1ZeroTrustSecurity(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.secret = generate_device_shared_secret()
        self.audit = AuditLogger(log_path=self.tmp_dir / "security_audit.log")
        self.guard = CommandSecurityGuard(
            secret_provider=lambda: self.secret,
            nonce_path=self.tmp_dir / "used_nonces.json",
            audit_logger=self.audit,
        )
        self.notes_received: list[str] = []
        self.dispatcher = SafeCommandDispatcher(
            self.guard,
            lock_fn=lambda: (True, "LOCKED_OK"),
            sleep_fn=lambda: (True, "SLEEP_OK"),
            sync_note_fn=lambda txt: (self.notes_received.append(txt) or f"NOTE_OK:{len(txt)}"),
        )

    def tearDown(self):
        self._tmp.cleanup()

    def test_valid_live_command_and_audit_log(self):
        pkt = build_signed_command(self.secret, "GET_SYSTEM_STATS", {}, mode="live")
        status, msg = self.dispatcher.dispatch_packet(pkt)
        self.assertEqual(status, "executed")
        self.assertIn("CPU:", msg)
        log_text = (self.tmp_dir / "security_audit.log").read_text(encoding="utf-8")
        self.assertIn("GET_SYSTEM_STATS", log_text)
        self.assertIn("EXECUTED", log_text)

    def test_tampered_signature_rejected(self):
        pkt = build_signed_command(self.secret, "LOCK_PC", {}, mode="live")
        pkt["signature"] = "0" * 64
        status, _ = self.dispatcher.dispatch_packet(pkt)
        self.assertEqual(status, "rejected")

    def test_tampered_params_rejected(self):
        pkt = build_signed_command(self.secret, "SYNC_NOTE", {"text": "selam"}, mode="live")
        pkt["params"]["text"] = "hacked"
        status, _ = self.dispatcher.dispatch_packet(pkt)
        self.assertEqual(status, "rejected")

    def test_replay_nonce_rejected(self):
        pkt = build_signed_command(self.secret, "LOCK_PC", {}, mode="live")
        st1, _ = self.dispatcher.dispatch_packet(pkt)
        st2, msg2 = self.dispatcher.dispatch_packet(pkt)
        self.assertEqual(st1, "executed")
        self.assertEqual(st2, "rejected")
        self.assertIn("Replay", msg2)

    def test_stale_live_timestamp_rejected(self):
        old_ts = int(time.time()) - 45
        pkt = build_signed_command(self.secret, "LOCK_PC", {}, mode="live", timestamp=old_ts)
        status, msg = self.dispatcher.dispatch_packet(pkt)
        self.assertEqual(status, "rejected")
        self.assertIn("zaman aşımı", msg)

    def test_pending_on_boot_allows_older_timestamp_once_only(self):
        two_hours_ago = int(time.time()) - 7200
        pkt = build_signed_command(
            self.secret, "SYNC_NOTE", {"text": "PC açılınca hatırla"}, mode="pending_on_boot", timestamp=two_hours_ago
        )
        st1, _ = self.dispatcher.dispatch_packet(pkt)
        st2, _ = self.dispatcher.dispatch_packet(pkt)
        self.assertEqual(st1, "executed")
        self.assertEqual(self.notes_received, ["PC açılınca hatırla"])
        self.assertEqual(st2, "rejected")

    def test_strict_allowlist_blocks_raw_rce_and_bad_params(self):
        # Allowlist dışı aksiyon
        pkt_rce = build_signed_command(self.secret, "RUN_RAW_SHELL", {"cmd": "calc.exe"}, mode="live")
        st, _ = self.dispatcher.dispatch_packet(pkt_rce)
        self.assertEqual(st, "rejected")

        # OPEN_SAFE_APP ile cmd/powershell engellenmeli
        pkt_cmd = build_signed_command(self.secret, "OPEN_SAFE_APP", {"app": "powershell"}, mode="live")
        st_cmd, _ = self.dispatcher.dispatch_packet(pkt_cmd)
        self.assertEqual(st_cmd, "rejected")

        # VOLUME_SET sınır ve tip kontrolü
        for bad_lvl in (-5, 101, "50", True, None):
            pkt_vol = build_signed_command(self.secret, "VOLUME_SET", {"level": bad_lvl}, mode="live")
            st_v, _ = self.dispatcher.dispatch_packet(pkt_vol)
            self.assertEqual(st_v, "rejected", f"level={bad_lvl!r} reddedilmeliydi")

    def test_rate_limiting_locks_after_15_commands(self):
        for i in range(15):
            pkt = build_signed_command(self.secret, "SYNC_NOTE", {"text": f"not-{i}"}, mode="live")
            st, _ = self.dispatcher.dispatch_packet(pkt)
            self.assertEqual(st, "executed")
        # 16. komut aynı dakika içinde kilitlenmeli
        pkt16 = build_signed_command(self.secret, "SYNC_NOTE", {"text": "not-16"}, mode="live")
        st16, msg16 = self.dispatcher.dispatch_packet(pkt16)
        self.assertEqual(st16, "rejected")
        self.assertIn("15", msg16)

    def test_hybrid_bridge_boot_queue_ordering(self):
        bridge = HybridCloudBridge(dispatcher=self.dispatcher)
        now = int(time.time())
        cmds = {
            "c2": build_signed_command(self.secret, "SYNC_NOTE", {"text": "ikinci"}, mode="pending_on_boot", timestamp=now - 10),
            "c1": build_signed_command(self.secret, "SYNC_NOTE", {"text": "birinci"}, mode="pending_on_boot", timestamp=now - 60),
            "c3": build_signed_command(self.secret, "LOCK_PC", {}, mode="live", timestamp=now),
        }
        res = bridge.process_commands_batch(cmds, mode_filter="pending_on_boot")
        self.assertEqual([r[0] for r in res], ["c1", "c2"])
        self.assertEqual(self.notes_received, ["birinci", "ikinci"])

    def test_firebase_rules_valid_json(self):
        rules_path = Path("firebase/database.rules.json")
        data = json.loads(rules_path.read_text(encoding="utf-8"))
        self.assertFalse(data["rules"][".read"])
        self.assertFalse(data["rules"][".write"])


if __name__ == "__main__":
    unittest.main()
