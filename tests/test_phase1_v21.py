"""
VORION v2.1.0 — Faz 1 Testleri (Auto-Updater SHA-256/Ed25519 Bütünlük + Network Security Config + Gradle Signing)
"""

from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from core.auto_updater import (
    compute_file_sha256,
    parse_sha256sums,
    verify_downloaded_installer,
    verify_ed25519_signature,
)
from core.security_crypto import AuditLogger


class TestPhase1V21ReleaseSecurity(unittest.TestCase):
    def test_auto_updater_valid_sha256_passes(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "VORION-2.1.0-Windows-Setup.exe"
            p.write_bytes(b"FAKE_VALID_INSTALLER_PAYLOAD_210")
            digest = compute_file_sha256(p)
            sums = f"{digest}  VORION-2.1.0-Windows-Setup.exe\n"
            audit = AuditLogger(log_path=Path(td) / "audit.log")
            ok, msg = verify_downloaded_installer(p, "VORION-2.1.0-Windows-Setup.exe", sums, audit_logger=audit)
            self.assertTrue(ok, msg)
            self.assertTrue(p.exists())
            self.assertIn("VERIFIED", (Path(td) / "audit.log").read_text(encoding="utf-8"))

    def test_auto_updater_tampered_sha256_deletes_file_and_audits(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "VORION-2.1.0-Windows-Setup.exe"
            p.write_bytes(b"TAMPERED_MALICIOUS_PAYLOAD")
            sums = f"{'a' * 64}  VORION-2.1.0-Windows-Setup.exe\n"
            audit = AuditLogger(log_path=Path(td) / "audit.log")
            ok, msg = verify_downloaded_installer(p, "VORION-2.1.0-Windows-Setup.exe", sums, audit_logger=audit)
            self.assertFalse(ok)
            self.assertFalse(p.exists(), "Hash uyumsuzluğunda indirilen dosya silinmeli!")
            self.assertIn("REJECTED", (Path(td) / "audit.log").read_text(encoding="utf-8"))

    def test_ed25519_signature_verification(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        priv = Ed25519PrivateKey.generate()
        pub_b64 = base64.b64encode(priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()
        payload = b"SHA256SUMS_PAYLOAD"
        sig_b64 = base64.b64encode(priv.sign(payload)).decode()
        self.assertTrue(verify_ed25519_signature(payload, sig_b64, pub_b64))
        self.assertFalse(verify_ed25519_signature(b"TAMPERED", sig_b64, pub_b64))

    def test_android_network_security_config_strict_external_controlled_lan(self):
        xml_path = Path("android_app/app/src/main/res/xml/network_security_config.xml")
        root = ET.fromstring(xml_path.read_text(encoding="utf-8"))
        base_cfg = root.find("base-config")
        self.assertIsNotNone(base_cfg)
        self.assertEqual(base_cfg.attrib.get("cleartextTrafficPermitted"), "false")
        dom_cfg = root.find("domain-config")
        self.assertIsNotNone(dom_cfg)
        domains = {d.text.strip() for d in dom_cfg.findall("domain") if d.text}
        self.assertIn("localhost", domains)
        self.assertIn("vorion.local", domains)
        self.assertIn("esp32.local", domains)

    def test_gradle_has_release_signing_and_v210(self):
        txt = Path("android_app/app/build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("VORION_KEYSTORE_PATH", txt)
        self.assertIn('versionName = "2.4.0"', txt)


if __name__ == "__main__":
    unittest.main()
