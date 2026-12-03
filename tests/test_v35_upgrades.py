"""V.O.R.I.O.N v3.5 (Demo) — Canlı Görüntülü Sohbet, Maskot, Akıllı Rutinler, Tailscale WOL, İlk Açılış Rehberi & Kritik Hata Testleri."""

import ast
import math
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestVorionV35Upgrades(unittest.TestCase):
    def test_main_py_no_unbound_local_re_in_on_text_command(self):
        import re as _regex
        src = (ROOT / "main.py").read_text(encoding="utf-8")
        m = _regex.search(r"    def _on_text_command\(self, text: str\):[\s\S]*?(?=\n    def _stop_music\()", src)
        self.assertIsNotNone(m, "_on_text_command bulunamadı")
        fn_src = m.group(0)
        # Metodu bağımsız bir sınıf bloğu olarak sözdizimi doğrulaması yap (Python 3.8+ uyumlu)
        ast.parse("class _Check:\n" + fn_src)
        self.assertNotIn("_re.", fn_src, "_on_text_command içinde _re kullanılmamalı")
        self.assertNotIn("import re as _re", fn_src)
        self.assertIn("gemini_extended", fn_src)

    def test_vad_rejects_silence_and_60hz_hum_accepts_speech(self):
        from core.vad_engine import VoiceActivityDetector
        vad = VoiceActivityDetector(sample_rate=16000, min_rms=140.0, onset_frames=1, hangover_sec=0.0)
        n = 1600
        silence = struct.pack(f"<{n}h", *([0] * n))
        self.assertFalse(vad.is_speech(silence, now=1.0))

        hum = struct.pack(
            f"<{n}h",
            *[int(2500 * math.sin(2 * math.pi * 60 * i / 16000)) for i in range(n)],
        )
        self.assertFalse(vad.is_speech(hum, now=2.0))

        speech = struct.pack(
            f"<{n}h",
            *[int(1800 * math.sin(2 * math.pi * 600 * i / 16000) + 1200 * math.sin(2 * math.pi * 1400 * i / 16000)) for i in range(n)],
        )
        self.assertTrue(vad.is_speech(speech, now=3.0))

    def test_auto_updater_version_and_current_version_export(self):
        from core import auto_updater
        self.assertEqual(auto_updater.APP_VERSION, "3.6")
        self.assertEqual(auto_updater.CURRENT_VERSION, "3.6")
        self.assertTrue(auto_updater.IS_DEMO)

    def test_tailscale_helpers_and_wol_validation(self):
        rs_src = (ROOT / "remote_server.py").read_text(encoding="utf-8")
        ast.parse(rs_src)
        for token in (
            "def _is_tailscale_ipv4(",
            "def _get_tailscale_info(",
            "def _get_lan_broadcast_ip(",
            "def send_wake_on_lan_packet(",
            '/api/wol_relay',
            'geolocation=(self)',
            'tailscale_url',
            'lan_broadcast',
        ):
            self.assertIn(token, rs_src, f"remote_server.py eksik: {token}")

        # _is_tailscale_ipv4 mantık testi (psutil bağımlılığı olmadan doğrudan doğrula)
        ns = {}
        tree = ast.parse(rs_src)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "_is_tailscale_ipv4":
                mod = ast.Module(body=[node], type_ignores=[])
                exec(compile(mod, "<test>", "exec"), ns)
        fn = ns["_is_tailscale_ipv4"]
        self.assertTrue(fn("100.64.0.1"))
        self.assertTrue(fn("100.101.202.5"))
        self.assertTrue(fn("100.127.255.254"))
        self.assertFalse(fn("192.168.1.10"))
        self.assertFalse(fn("100.63.0.1"))
        self.assertFalse(fn("100.128.0.1"))

    def test_mobile_ui_mascot_live_camera_routines_onboarding_and_cleanup(self):
        html = (ROOT / "mobile_ui" / "index.html").read_text(encoding="utf-8")
        js = (ROOT / "mobile_ui" / "vorion_modules.js").read_text(encoding="utf-8")
        sw = (ROOT / "mobile_ui" / "sw.js").read_text(encoding="utf-8")

        # Kalabalık mod yazıları ve eski isim kaldırılmış olmalı
        self.assertNotIn("⚙ Mühendislik", html)
        self.assertNotIn("📊 İş & Strateji", html)
        self.assertNotIn("Konum & Saat Otomasyonu", html)
        self.assertNotIn("startVoiceRecognition", html)
        self.assertNotIn("getElementById('chatInput')", html)

        # Yeni v3.5 mobil özellikleri tam olmalı
        for token in (
            'class="vorion-mascot-svg"',
            'id="lvTabChat"',
            'id="lvTabTranslate"',
            'function setLiveVisionMode(',
            'function switchLiveCameraFacing(',
            'function liveVisionVoiceAsk(',
            'function toggleLiveVisionAutoScan(',
            'Akıllı Rutinler',
            'function startSmartRoutinesWatcher(',
            'function _haversineMeters(',
            'id="onboardingModal"',
            'aistudio.google.com/apikey',
            'id="tailscaleUrlInput"',
            'id="wolBroadcastInput"',
            'id="wolRelayInput"',
            'function addChat(',
            "const VORION_APP_VERSION = '3.6'",
            'id="updatePromptModal"',
            'function confirmMobileSelfUpdate(',
            'function checkPostUpdateWhatsNew(',
            'window.__onApkUpdateProgress',
            '/api/ai_chat',
        ):
            self.assertIn(token, html, f"mobile_ui/index.html eksik: {token}")

        # vorion_modules.js eksik fonksiyonlar giderilmiş olmalı
        for token in ("function isPcOnline()", "function getApiUrl(", "function getAuthToken()", "callStandaloneVision", "APP_VERSION: '3.6'", "releases?per_page=10"):
            self.assertIn(token, js, f"vorion_modules.js eksik: {token}")

        # 3 kopyanın birebir eşleşmesi
        self.assertEqual(html, (ROOT / "android_app/app/src/main/assets/index.html").read_text(encoding="utf-8"))
        self.assertEqual(html, (ROOT / "docs/index.html").read_text(encoding="utf-8"))
        self.assertEqual(js, (ROOT / "android_app/app/src/main/assets/vorion_modules.js").read_text(encoding="utf-8"))
        self.assertEqual(js, (ROOT / "docs/vorion_modules.js").read_text(encoding="utf-8"))
        self.assertEqual(sw, (ROOT / "android_app/app/src/main/assets/sw.js").read_text(encoding="utf-8"))
        self.assertEqual(sw, (ROOT / "docs/sw.js").read_text(encoding="utf-8"))

    def test_android_tts_location_vision_and_tailscale_wol(self):
        manifest = (ROOT / "android_app/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        ma = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        sv = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/SecureVault.java").read_text(encoding="utf-8")
        nsc = (ROOT / "android_app/app/src/main/res/xml/network_security_config.xml").read_text(encoding="utf-8")

        for token in ("ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "TTS_SERVICE", "RecognitionService", "<queries>"):
            self.assertIn(token, manifest)
        for token in ("onGeolocationPermissionsShowPrompt", "MIXED_CONTENT_COMPATIBILITY_MODE", "callStandaloneVision", "sendWakeOnLanTailscale", "getTailscaleStatus"):
            self.assertIn(token, ma)
        for token in ("callGeminiVisionStandalone", "getTailscaleInfoJson", "extractGeminiText", "sendWakeOnLan(String macStr, String broadcastIp, String tailscaleTarget)"):
            self.assertIn(token, sv)
        self.assertIn('cleartextTrafficPermitted="true"', nsc)

    def test_desktop_ui_onboarding_tailscale_and_readme_demo_matrix(self):
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        self.assertIn("aistudio.google.com/apikey", ui_src)
        self.assertIn("_copy_tailscale_url", ui_src)
        self.assertIn("_tailscale_info_lbl", ui_src)

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("tam sürümü henüz çıkmamıştır", readme)
        self.assertIn("Demo", readme)
        self.assertIn("Telefonda ve Bilgisayarda Hangi Özellikler Kullanılabilir", readme)
        self.assertIn("aistudio.google.com/apikey", readme)
        self.assertIn("Tailscale", readme)
        self.assertIn("assets/screenshots/01_zen_sohbet.png", readme)
        self.assertIn("Şeffaflık Notu", readme)

        notes = (ROOT / ".github/release_notes.md").read_text(encoding="utf-8")
        self.assertIn("tam sürümü henüz çıkmamıştır", notes)
        self.assertIn("v3.6", notes)
        self.assertIn("Demo", notes)

    def test_v36_reply_pipeline_auto_update_and_post_update_diff(self):
        # 1. main.py: trailing silence + audio_stream_end + REST watchdog + session cleanup
        main_src = (ROOT / "main.py").read_text(encoding="utf-8")
        for token in (
            "__AUDIO_STREAM_END__",
            "audio_stream_end=True",
            "_reply_via_rest_fallback",
            "_last_ai_turn_ts",
            '"role": "user"',
            "consume_post_update_diff",
            "show_post_update_whats_new",
        ):
            self.assertIn(token, main_src, f"main.py v3.6 eksik: {token}")

        # 2. services/update_checker.py & core/auto_updater.py: prerelease Demo listesi + diff özeti
        uc_src = (ROOT / "services/update_checker.py").read_text(encoding="utf-8")
        ast.parse(uc_src)
        self.assertIn("releases?per_page=10", uc_src)

        au_src = (ROOT / "core/auto_updater.py").read_text(encoding="utf-8")
        ast.parse(au_src)
        self.assertIn("releases?per_page=10", au_src)
        self.assertIn("record_pending_update_summary", au_src)
        self.assertIn("consume_post_update_diff", au_src)

        # Davranışsal birim testi: record_pending_update_summary -> consume_post_update_diff
        from unittest import mock
        from core import auto_updater
        fake_cfg = {}

        def _fake_get(k, default=None):
            return fake_cfg.get(k, default)

        def _fake_save(updates):
            fake_cfg.update(updates)

        with mock.patch("app_config.get_app_config_value", side_effect=_fake_get), \
             mock.patch("app_config.save_app_config", side_effect=_fake_save):
            auto_updater.record_pending_update_summary(
                "3.5",
                "3.6",
                "- Soru-cevap motoru güçlendirildi.\n- Otomatik güncelleme eklendi.\n",
            )
            diff = auto_updater.consume_post_update_diff()
            self.assertIsNotNone(diff)
            self.assertEqual(diff["from_version"], "3.5")
            self.assertEqual(diff["to_version"], "3.6")
            self.assertTrue(any("Soru-cevap" in b for b in diff["bullets"]))
            self.assertIn("3.5", diff["spoken_summary"])
            # İkinci çağrıda tekrar gösterilmemeli
            self.assertIsNone(auto_updater.consume_post_update_diff())

        # 3. ui.py: post-update modal + self-update prompt
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertIn("def show_post_update_whats_new(", ui_src)
        self.assertIn("record_pending_update_summary", ui_src)
        self.assertNotIn("simpledialog", ui_src)

        # 4. Android APK self-updater + FileProvider + SecureVault grounding retry
        manifest = (ROOT / "android_app/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        self.assertIn("REQUEST_INSTALL_PACKAGES", manifest)
        self.assertIn("androidx.core.content.FileProvider", manifest)
        self.assertTrue((ROOT / "android_app/app/src/main/res/xml/file_paths.xml").exists())
        ma = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("downloadAndInstallApk", ma)
        self.assertIn("__onApkUpdateProgress", ma)
        sv = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/SecureVault.java").read_text(encoding="utf-8")
        self.assertIn('body.remove("tools")', sv)


if __name__ == "__main__":
    unittest.main()
