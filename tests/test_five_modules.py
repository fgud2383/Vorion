import base64
import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import app_config
import remote_server
from services import drive_service, expert_modes, gemini_extended, media_generation, study_briefing, url_analyzer


class TestVorionFiveModules(unittest.TestCase):
    # ── Modül 1: Gemini Extended, Medya Üretimi & Drive ──────────────────────
    def test_module1_advanced_config_sensitive_keys(self):
        for k in ("image_api_key", "video_api_key", "music_api_key", "google_drive_access_token"):
            self.assertIn(k, app_config._SENSITIVE_KEYS)
            self.assertIn(k, app_config.DEFAULT_CONFIG)
        self.assertIn("google_search_grounding", app_config.DEFAULT_CONFIG)

    def test_module1_missing_keys_return_clean_warning_without_raising(self):
        res_gem = gemini_extended.gemini_chat_extended("Merhaba", api_key="")
        self.assertFalse(res_gem["ok"])
        self.assertEqual(res_gem["status"], "missing_key")

        res_img = media_generation.generate_image("kedi", api_key="")
        self.assertFalse(res_img["ok"])
        self.assertEqual(res_img["status"], "missing_key")

        res_vid = media_generation.generate_video("uzay gemisi", api_key="")
        self.assertFalse(res_vid["ok"])
        self.assertEqual(res_vid["status"], "missing_key")

        res_mus = media_generation.generate_music("lo-fi beat", api_key="")
        self.assertFalse(res_mus["ok"])
        self.assertEqual(res_mus["status"], "missing_key")

        res_drv = drive_service.list_drive_files(access_token="")
        self.assertFalse(res_drv["ok"])
        self.assertEqual(res_drv["status"], "missing_config")

        # Anahtar verildiğinde video/müzik temiz kuyruğa alınmalı
        ok_vid = media_generation.generate_video("robot", api_key="test-key-123")
        self.assertTrue(ok_vid["ok"])
        self.assertEqual(ok_vid["status"], "queued")
        ok_mus = media_generation.generate_music("synthwave", api_key="test-key-123")
        self.assertTrue(ok_mus["ok"])
        self.assertEqual(ok_mus["status"], "queued")

    # ── Modül 2: YouTube & Web URL Analiz Motoru ─────────────────────────────
    def test_module2_url_detection_and_ssrf_guard(self):
        text = "Şuna bak: https://youtu.be/dQw4w9WgXcQ ve https://www.youtube.com/shorts/abcDEF12345 ayrıca https://docs.python.org/3/"
        found = url_analyzer.detect_urls(text)
        self.assertEqual(len(found), 3)
        self.assertEqual(found[0]["kind"], "youtube")
        self.assertEqual(found[0]["video_id"], "dQw4w9WgXcQ")
        self.assertEqual(found[1]["kind"], "youtube")
        self.assertEqual(found[1]["video_id"], "abcDEF12345")
        self.assertEqual(found[2]["kind"], "web")

        # SSRF koruması yerel/özel adresleri engellemeli
        for bad in ("http://127.0.0.1:8080/admin", "http://localhost/secret", "http://192.168.1.1/", "http://10.0.0.5/", "file:///etc/passwd"):
            safe, _ = url_analyzer.is_safe_public_url(bad)
            self.assertFalse(safe, f"SSRF engellenmeliydi: {bad}")

        # 5 hazır aksiyon tanımlı olmalı
        for act in ("summarize", "study_notes", "timestamps", "flashcards_quiz", "audio_briefing"):
            self.assertIn(act, url_analyzer.READY_URL_ACTIONS)

    def test_module2_html_article_extractor(self):
        html_doc = "<html><head><title>Yapay Zeka Makalesi</title><style>body{color:red}</style></head><body><nav>Menu</nav><article><p>Derin öğrenme modern AI temelidir.</p><script>alert(1)</script></article></body></html>"
        parser = url_analyzer._ArticleHTMLParser()
        parser.feed(html_doc)
        self.assertEqual(" ".join(parser.title_parts).strip(), "Yapay Zeka Makalesi")
        body = "".join(parser.text_parts)
        self.assertIn("Derin öğrenme", body)
        self.assertNotIn("alert(1)", body)
        self.assertNotIn("Menu", body)

    # ── Modül 3: Uzman Modları, Dil Koçu & Anlatım Seviyesi ──────────────────
    def test_module3_expert_modes_language_coach_and_personal_rules(self):
        self.assertEqual(
            set(expert_modes.EXPERT_MODES.keys()),
            {"auto", "engineering", "business", "education", "lifestyle", "language_coach"},
        )
        self.assertEqual(
            set(expert_modes.REWRITE_LEVELS.keys()),
            {"simplify_10", "technical", "executive"},
        )
        prompt = expert_modes.build_dynamic_system_prompt(
            mode="language_coach",
            language_target="Almanca",
            language_level="A2",
            personal_rules=["Cevapları kısa tut", "Örnek ver"],
            ephemeral=True,
        )
        self.assertIn("Dil Koçu", prompt)
        self.assertIn("Almanca", prompt)
        self.assertIn("A2", prompt)
        self.assertIn("Cevapları kısa tut", prompt)
        self.assertIn("GEÇİCİ GİZLİ SOHBET", prompt)

    # ── Modül 4: Sesli Özet (Audio Briefing) ─────────────────────────────────
    def test_module4_audio_briefing_cleaning_and_chunking(self):
        raw = "# Başlık\n**Önemli** kavram: `x = 5` ve https://example.com/test adresine bak. İkinci cümle burada! Üçüncü cümle de burada."
        res = study_briefing.generate_audio_briefing(raw, source_title="Matematik", use_ai_polish=False)
        self.assertTrue(res["ok"])
        self.assertNotIn("https://", res["script"])
        self.assertNotIn("**", res["script"])
        self.assertGreaterEqual(res["chunk_count"], 1)

    # ── Modül 5 & HTTP/JS/Android Entegrasyon Doğrulaması ────────────────────
    def test_module5_http_endpoints_and_mobile_sync(self):
        srv = remote_server.VorionRemoteServer(port=0)
        srv.username = "tester"
        srv._pass_salt = base64.b64encode(b"0123456789abcdef").decode("ascii")
        srv._pass_hash = srv._hash_password("pass1234", srv._pass_salt)
        handler_cls = None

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
            cap = {"code": 0}
            h.send_response = lambda c, m=None: cap.__setitem__("code", c)
            h.send_header = lambda k, v: None
            h.end_headers = lambda: None
            if method == "GET":
                h.do_GET()
            else:
                h.do_POST()
            return cap["code"], h.wfile.getvalue().decode("utf-8")

        with patch.object(remote_server, "ThreadingHTTPServer", _CaptureServer), \
             patch.object(remote_server, "get_app_config_value", side_effect=lambda k, d="": 210_000 if k == "remote_pass_iters" else d):
            srv.start(with_tunnel=False)
            # Static vorion_modules.js served
            code, js_body = dispatch("GET", "/vorion_modules.js")
            self.assertEqual(code, 200)
            self.assertIn("VorionModules", js_body)

            # Auth & advanced endpoints
            code, auth_raw = dispatch("POST", "/api/auth", {"username": "tester", "password": "pass1234"})
            self.assertEqual(code, 200)
            tok = json.loads(auth_raw)["token"]

            code, adv_raw = dispatch("GET", "/api/advanced_settings", token=tok)
            self.assertEqual(code, 200)
            self.assertTrue(json.loads(adv_raw)["ok"])

            code, br_raw = dispatch("POST", "/api/audio_briefing", {"text": "Kısa özet metni.", "polish": False}, token=tok)
            self.assertEqual(code, 200)
            self.assertTrue(json.loads(br_raw)["ok"])
            srv.stop()

        # Sync check across mobile_ui, android assets, docs
        m1 = Path("mobile_ui/vorion_modules.js").read_bytes()
        m2 = Path("android_app/app/src/main/assets/vorion_modules.js").read_bytes()
        m3 = Path("docs/vorion_modules.js").read_bytes()
        self.assertEqual(m1, m2)
        self.assertEqual(m1, m3)

        sv = Path("android_app/app/src/main/java/com/vorionrobotics/vorion/SecureVault.java").read_text(encoding="utf-8")
        self.assertIn("google_search", sv)
        ma = Path("android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("callStandaloneAIExtended", ma)
        self.assertIn("speakWithRate", ma)


if __name__ == "__main__":
    unittest.main()
