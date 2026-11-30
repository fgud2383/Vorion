import base64
import json
import re
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

import remote_server


class TestMobileOfflineAndFileTransfer(unittest.TestCase):
    def test_primary_mac_address_format(self):
        mac = remote_server._get_primary_mac_address()
        if mac:
            self.assertRegex(mac, r"^([0-9A-F]{2}:){5}[0-9A-F]{2}$")

    def test_save_transferred_file_allows_pdf_and_images_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.object(remote_server, "_get_transfers_dir", return_value=Path(td)):
                ok1, info1 = remote_server.save_transferred_file("ders_notu.pdf", b"%PDF-1.4 test")
                self.assertTrue(ok1)
                self.assertEqual(info1["filename"], "ders_notu.pdf")
                self.assertEqual((Path(td) / "ders_notu.pdf").read_bytes(), b"%PDF-1.4 test")

                ok2, info2 = remote_server.save_transferred_file("ders_notu.pdf", b"%PDF-1.4 second")
                self.assertTrue(ok2)
                self.assertEqual(info2["filename"], "ders_notu (1).pdf")

                ok3, info3 = remote_server.save_transferred_file("foto.jpg", b"\xff\xd8\xff\xe0jpeg")
                self.assertTrue(ok3)
                self.assertEqual(info3["filename"], "foto.jpg")

    def test_save_transferred_file_blocks_executables_and_traversal(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.object(remote_server, "_get_transfers_dir", return_value=Path(td)):
                for bad in ("virus.exe", "script.bat", "hack.ps1", "evil.cmd", "payload.vbs"):
                    ok, info = remote_server.save_transferred_file(bad, b"abc")
                    self.assertFalse(ok, f"{bad} engellenmeliydi")
                    self.assertIn("engellendi", info.get("error", ""))

                ok_tr, info_tr = remote_server.save_transferred_file("../../secret/photo.png", b"\x89PNG\r\n")
                self.assertTrue(ok_tr)
                saved = Path(info_tr["saved_path"]).resolve()
                self.assertEqual(saved.parent, Path(td).resolve())
                self.assertEqual(saved.name, "photo.png")

    def test_live_http_bootstrap_and_file_transfer_endpoints(self):
        import io
        from http.server import BaseHTTPRequestHandler

        srv = remote_server.VorionRemoteServer(port=0)
        srv.username = "tester"
        srv._pass_salt = base64.b64encode(b"0123456789abcdef").decode("ascii")
        srv._pass_hash = srv._hash_password("pass1234", srv._pass_salt)
        received = []
        srv.on_file_received = lambda info: received.append(info)

        # Build the exact request handler class from VorionRemoteServer without binding a real socket
        handler_cls = None
        orig_server = remote_server.ThreadingHTTPServer

        class _CaptureServer:
            def __init__(self, addr, hcls):
                nonlocal handler_cls
                handler_cls = hcls
            def serve_forever(self): pass
            def shutdown(self): pass
            def server_close(self): pass

        def dispatch(method: str, path: str, body_obj=None, token: str = ""):
            raw_body = json.dumps(body_obj).encode("utf-8") if body_obj is not None else b""
            hdrs = {"Content-Length": str(len(raw_body)), "Content-Type": "application/json"}
            if token:
                hdrs["Authorization"] = f"Bearer {token}"

            h = handler_cls.__new__(handler_cls)
            h.path = path
            h.headers = hdrs
            h.client_address = ("127.0.0.1", 55555)
            h.rfile = io.BytesIO(raw_body)
            h.wfile = io.BytesIO()
            captured = {"code": 0}
            h.send_response = lambda code, msg=None: captured.__setitem__("code", code)
            h.send_header = lambda k, v: None
            h.end_headers = lambda: None
            if method == "GET":
                h.do_GET()
            else:
                h.do_POST()
            out = h.wfile.getvalue().decode("utf-8")
            return captured["code"], json.loads(out) if out else {}

        def _fake_cfg(k, d=""):
            if k == "gemini_api_key":
                return "AIzaTestKey123"
            if k == "remote_pass_iters":
                return 210_000
            return d

        with tempfile.TemporaryDirectory() as td:
            with patch.object(remote_server, "ThreadingHTTPServer", _CaptureServer), \
                 patch.object(remote_server, "_get_transfers_dir", return_value=Path(td)), \
                 patch.object(remote_server, "get_app_config_value", side_effect=_fake_cfg):
                srv.start(with_tunnel=False)
                self.assertIsNotNone(handler_cls)

                # 1. Unauthenticated bootstrap must return 401
                code, _ = dispatch("GET", "/api/mobile_bootstrap")
                self.assertEqual(code, 401)

                # 2. Authenticate and verify pc_mac + gemini_api_key returned
                code, auth_data = dispatch("POST", "/api/auth", {"username": "tester", "password": "pass1234"})
                self.assertEqual(code, 200)
                self.assertTrue(auth_data["ok"])
                self.assertEqual(auth_data["gemini_api_key"], "AIzaTestKey123")
                tok = auth_data["token"]

                # 3. Authenticated bootstrap returns MAC & Gemini key
                code, boot = dispatch("GET", "/api/mobile_bootstrap", token=tok)
                self.assertEqual(code, 200)
                self.assertEqual(boot["gemini_api_key"], "AIzaTestKey123")

                # 4. Upload PDF via /api/transfer_file
                payload = {
                    "filename": "rapor.pdf",
                    "content_b64": base64.b64encode(b"%PDF-1.7 hello vorion").decode("ascii"),
                    "open_after": False,
                }
                code, up_data = dispatch("POST", "/api/transfer_file", payload, token=tok)
                self.assertEqual(code, 200)
                self.assertTrue(up_data["ok"])
                self.assertEqual(up_data["filename"], "rapor.pdf")
                self.assertEqual(len(received), 1)

                # 5. List transfers via GET /api/transfers
                code, ls_data = dispatch("GET", "/api/transfers", token=tok)
                self.assertEqual(code, 200)
                self.assertTrue(ls_data["ok"])
                self.assertEqual(ls_data["files"][0]["filename"], "rapor.pdf")
                srv.stop()

    def test_mobile_ui_and_android_bridges_present(self):
        html = Path("mobile_ui/index.html").read_text(encoding="utf-8")
        self.assertIn("enterStandaloneMode()", html)
        self.assertIn("triggerWakeOnLan()", html)
        # v2.4.0: Login ekranında PC Uyandır butonu kaldırıldı (sadece offlineBanner ve Gelişmiş Ayarlar'da)
        login_seg = html.split('id="loginOverlay"')[1].split('id="offlineModal"')[0]
        self.assertNotIn("triggerWakeOnLan", login_seg)
        # v2.4.0: 4 tema, + popover, Sade/Komuta, DnD widget, URL kartı, 3D flip kart ve PIN pad
        for token in (
            'data-theme="amoled"',
            'data-theme="light"',
            'data-theme="sepia"',
            'id="plusPopover"',
            'toggleViewMode()',
            'id="cmdWidgets"',
            'resetDashboardLayout()',
            'renderUrlPreviewCard(',
            'fc-card-3d',
            'pinPadPress(',
        ):
            self.assertIn(token, html)
        # Android ve Docs senkronizasyon doğrulaması
        self.assertEqual(html, Path("android_app/app/src/main/assets/index.html").read_text(encoding="utf-8"))
        self.assertEqual(html, Path("docs/index.html").read_text(encoding="utf-8"))
        self.assertIn("callStandaloneAi(", html)
        self.assertIn("/api/transfer_file", html)
        self.assertIn("pcTransferInput", html)
        self.assertIn("openOfflineSettings()", html)

        ma = Path("android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("setAllowFileAccess(false)", ma)
        self.assertIn("startVoiceInput()", ma)
        self.assertIn("EXTRA_ALLOW_MULTIPLE", ma)
        self.assertIn("callStandaloneAIWithHistory", ma)
        self.assertIn("TextToSpeech", ma)

        sv = Path("android_app/app/src/main/java/com/vorionrobotics/vorion/SecureVault.java").read_text(encoding="utf-8")
        self.assertIn("NetworkInterface.getNetworkInterfaces()", sv)
        self.assertIn("callGeminiStandalone(String prompt, String historyJson)", sv)


if __name__ == "__main__":
    unittest.main()
