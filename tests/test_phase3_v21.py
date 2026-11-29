"""
VORION v2.1.0 — Faz 3 Testleri (Tek Kullanımlık Şifreli QR Eşleştirme, Çift Uyanma Önleyici,
Sistem Sağlığı Paneli ve AES-256-GCM Şifreli Yedekleme Export/Import)
"""

from __future__ import annotations

import json
import tempfile
import time
import unittest
from pathlib import Path

from core.dual_wake_guard import is_pc_actively_used, should_android_suppress_wake_word
from core.health_backup import export_encrypted_backup, get_system_health_report, import_encrypted_backup
from core.qr_pairing import OneTimeQRPairing
from core.security_crypto import AuditLogger, generate_device_shared_secret


class TestPhase3V21UXAndResilience(unittest.TestCase):
    def test_one_time_encrypted_qr_pairing_roundtrip_and_replay_block(self):
        pairer = OneTimeQRPairing()
        secret = generate_device_shared_secret()
        bundle = pairer.create_pairing_bundle(
            device_shared_secret=secret,
            username="efe",
            firebase_db_url="https://demo.firebasedatabase.app",
            owner_uid="uid123",
        )
        self.assertTrue(bundle["qr_uri"].startswith("vorion-pair://v21/"))
        self.assertEqual(len(bundle["pin"]), 6)

        # Yanlış PIN reddedilmeli
        ok_bad, _ = pairer.decrypt_and_consume(bundle["qr_uri"], "000000")
        self.assertFalse(ok_bad)

        # Doğru PIN ile ilk çözüm başarılı
        ok1, data = pairer.decrypt_and_consume(bundle["qr_uri"], bundle["pin"])
        self.assertTrue(ok1)
        self.assertEqual(data["device_shared_secret"], secret)
        self.assertEqual(data["owner_uid"], "uid123")

        # İkinci kez kullanılmaya çalışılırsa reddedilmeli (tek kullanımlık)
        ok2, msg2 = pairer.decrypt_and_consume(bundle["qr_uri"], bundle["pin"])
        self.assertFalse(ok2)
        self.assertIn("zaten kullanıldı", str(msg2))

        # Süresi dolmuş QR reddedilmeli
        bundle2 = pairer.create_pairing_bundle(device_shared_secret=secret)
        ok_exp, msg_exp = pairer.decrypt_and_consume(bundle2["qr_uri"], bundle2["pin"], now_utc=int(time.time()) + 600)
        self.assertFalse(ok_exp)
        self.assertIn("süresi dolmuş", str(msg_exp))

    def test_dual_wake_word_suppression_logic(self):
        self.assertTrue(is_pc_actively_used(120.0, idle_override=15.0))
        self.assertFalse(is_pc_actively_used(120.0, idle_override=180.0))
        # PC açık ve aktif -> Android uyandırma pasif
        self.assertTrue(should_android_suppress_wake_word(pc_online=True, pc_active_recently=True, pc_locked=False))
        # PC kilitliyse veya boşta/kapalıysa -> Android devralır
        self.assertFalse(should_android_suppress_wake_word(pc_online=True, pc_active_recently=True, pc_locked=True))
        self.assertFalse(should_android_suppress_wake_word(pc_online=False, pc_active_recently=True))
        self.assertFalse(should_android_suppress_wake_word(pc_online=True, pc_active_recently=False))

    def test_encrypted_backup_export_import_and_health_report(self):
        with tempfile.TemporaryDirectory() as td:
            src_root = Path(td) / "src"
            dst_root = Path(td) / "dst"
            (src_root / "config").mkdir(parents=True)
            (src_root / "config" / "macros.json").write_text(json.dumps({"test": {"steps": []}}), encoding="utf-8")

            backup_file = Path(td) / "vorion.vorionbackup"
            audit = AuditLogger(log_path=Path(td) / "audit.log")

            ok_exp, msg_exp = export_encrypted_backup(
                backup_file, "GucluParola2026!", base_dir=src_root, audit_logger=audit
            )
            self.assertTrue(ok_exp, msg_exp)
            self.assertTrue(backup_file.exists())

            # Yanlış parola ile reddedilmeli
            ok_wrong, _, _ = import_encrypted_backup(backup_file, "YanlisParola", base_dir=dst_root, audit_logger=audit)
            self.assertFalse(ok_wrong)

            # Doğru parola ile geri yüklenmeli
            ok_imp, msg_imp, settings = import_encrypted_backup(
                backup_file, "GucluParola2026!", base_dir=dst_root, audit_logger=audit
            )
            self.assertTrue(ok_imp, msg_imp)
            self.assertTrue((dst_root / "config" / "macros.json").exists())
            self.assertIn("ui_theme", settings)

            report = get_system_health_report(audit_path=Path(td) / "audit.log")
            self.assertIn("firebase_status", report)
            self.assertIn("hmac_status", report)
            self.assertGreaterEqual(len(report["recent_audit_logs"]), 1)


if __name__ == "__main__":
    unittest.main()
