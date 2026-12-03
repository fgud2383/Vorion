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
        m = _regex.search(r"    def _on_text_command\(self, text: str[^)]*\):[\s\S]*?(?=\n    def _stop_music\()", src)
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
        self.assertEqual(auto_updater.APP_VERSION, "3.8")
        self.assertEqual(auto_updater.CURRENT_VERSION, "3.8")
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
            "const VORION_APP_VERSION = '3.8'",
            'id="updatePromptModal"',
            'function confirmMobileSelfUpdate(',
            'function checkPostUpdateWhatsNew(',
            'window.__onApkUpdateProgress',
            '/api/ai_chat',
            'async function discoverServerUrls(',
            'width: 81px;',
            'nativePcFetch',
            'saveSessionToken',
            'triggerBiometricUnlock',
            'toggleScreenSecureMode',
        ):
            self.assertIn(token, html, f"mobile_ui/index.html eksik: {token}")

        # vorion_modules.js eksik fonksiyonlar giderilmiş olmalı
        for token in ("function isPcOnline()", "function getApiUrl(", "function getAuthToken()", "callStandaloneVision", "APP_VERSION: '3.8'", "releases?per_page=10", "getLockoutRemainingSec", "thinkingBudget"):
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
        self.assertIn("v3.8", notes)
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
                "3.7",
                "3.8",
                "- Soru-cevap motoru güçlendirildi.\n- Otomatik güncelleme eklendi.\n",
            )
            diff = auto_updater.consume_post_update_diff()
            self.assertIsNotNone(diff)
            self.assertEqual(diff["from_version"], "3.7")
            self.assertEqual(diff["to_version"], "3.8")
            self.assertTrue(any("Soru-cevap" in b for b in diff["bullets"]))
            self.assertIn("3.7", diff["spoken_summary"])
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

    def test_v37_calendar_university_mascot_weather_voices_and_crash_shield(self):
        import datetime
        import tempfile
        from unittest import mock

        # 1. Google Calendar + Üniversite Ders Programı + Sınav Haftaları + Günlük Özet davranış testi
        from services import calendar_service, morning_brief
        with tempfile.TemporaryDirectory() as td:
            tmp_sched = Path(td) / "academic_schedule.json"
            with mock.patch.object(calendar_service, "SCHEDULE_PATH", tmp_sched), \
                 mock.patch.object(calendar_service, "google_create_event", return_value=(False, "")), \
                 mock.patch("app_config.save_app_config"), \
                 mock.patch("app_config.get_app_config_value", return_value=[]):
                p = calendar_service.set_university_profile("Dokuz Eylül Üniversitesi", "Makine Mühendisliği", "2. Sınıf")
                self.assertTrue(p["ok"])
                c = calendar_service.add_weekly_course("Mukavemet", "Pazartesi", "10:00", "12:00", room="M-204")
                self.assertTrue(c["ok"])
                ex = calendar_service.add_exam_week("Güz Vize Haftası", "2026-12-14", "2026-12-20")
                self.assertTrue(ex["ok"])

                # 2026-12-07 bir Pazartesi günü
                monday = datetime.date(2026, 12, 7)
                sched = calendar_service.get_today_schedule_summary(today=monday, include_google=False)
                self.assertEqual(sched["day_name"], "Pazartesi")
                self.assertTrue(any("Mukavemet" in x and "M-204" in x for x in sched["course_lines"]))
                self.assertTrue(any("Güz Vize Haftası" in x for x in sched["exam_lines"]))

                brief = morning_brief.build_morning_brief(today=monday)
                self.assertTrue(brief["ok"])
                self.assertIn("Mukavemet", brief["text"])
                self.assertIn("M-204", brief["text"])
                self.assertIn("Güz Vize Haftası", brief["text"])

        # 2. Maskot %25 küçültme + modern gövde + aynı yüz korunması
        mascot_src = (ROOT / "mascot_overlay.py").read_text(encoding="utf-8")
        ast.parse(mascot_src)
        for token in (
            "MASCOT_SCALE = 0.75",
            "width: int = 165",
            "height: int = 225",
            "_draw_articulated_arm",
            "_draw_modern_torso",
            "_draw_modern_legs_and_thrusters",
            "BRAIN_CIRCLES",
            "TRACES",
        ):
            self.assertIn(token, mascot_src, f"mascot_overlay.py eksik: {token}")

        # 3. 81 il hava durumu, "Konum" temizliği, Türkçe ses profilleri, ESC çökme düzeltmesi & rehberler
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        self.assertNotIn("HAVA DURUMU KONUMU", ui_src)
        for token in (
            "VOICE_DISPLAY_TR",
            '"Kerem"', '"Emre"', '"Selin"', '"Defne"', '"Demir"', '"Ece"', '"Kaan"', '"Deniz"',
            "def _open_city_picker_modal(",
            "def _open_tailscale_guide_modal(",
            "def _open_all_apis_guide_modal(",
            "def _open_university_schedule_modal(",
            "def _safe_ui(",
            "Adana", "Zonguldak", "Trabzon", "Gaziantep",
        ):
            self.assertIn(token, ui_src, f"ui.py v3.7 eksik: {token}")
        # _esc_action kesinlikle _shutdown çağırmamalı
        import re as _re
        esc_m = _re.search(r"def _esc_action\(self\):[\s\S]*?(?=\n    # ── Interactions)", ui_src)
        self.assertIsNotNone(esc_m)
        self.assertNotIn("self._shutdown()", esc_m.group(0))

        # 4. remote_server.py çoklu-aday QR, Tailscale CLI ve Güvenlik Duvarı yardımcıları
        rs_src = (ROOT / "remote_server.py").read_text(encoding="utf-8")
        ast.parse(rs_src)
        for token in ("def get_candidate_urls(", "def connect_tailscale_pc(", "def ensure_windows_firewall_rule(", '"candidates": candidates'):
            self.assertIn(token, rs_src)

        # 5. drive_service.py Google Calendar + Drive paralel OAuth scope
        ds_src = (ROOT / "services/drive_service.py").read_text(encoding="utf-8")
        ast.parse(ds_src)
        self.assertIn("https://www.googleapis.com/auth/calendar", ds_src)

    def test_v38_connection_hardening_mobile_security_and_speed(self):
        # 1. Android MainActivity: nativePcFetch, allowlist, KeyguardManager biometric, FLAG_SECURE, Vault token, origin lock
        ma = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        for tok in (
            "nativePcFetch",
            "isAllowedPcEndpoint",
            "saveAuthTokenVault",
            "getAuthTokenVault",
            "authenticateDevice",
            "setScreenSecure",
            "FLAG_SECURE",
            "shouldOverrideUrlLoading",
            "__onAppResumed",
            "__onDeviceAuthResult",
        ):
            self.assertIn(tok, ma, f"MainActivity.java v3.8 eksik: {tok}")

        # 2. Android SecureVault: thinkingBudget=0 + keep-alive hızlandırma
        sv = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/SecureVault.java").read_text(encoding="utf-8")
        self.assertIn("thinkingBudget", sv)
        self.assertIn("keep-alive", sv)

        # 3. PC hızlandırma: gemini_extended zero-think + client cache, main.py hızlı VAD + 3s watchdog
        ge = (ROOT / "services/gemini_extended.py").read_text(encoding="utf-8")
        ast.parse(ge)
        self.assertIn("thinking_budget=0", ge)
        self.assertIn("_get_cached_client", ge)
        main_src = (ROOT / "main.py").read_text(encoding="utf-8")
        self.assertIn("hangover_sec=0.38", main_src)
        self.assertIn("silence_tail_chunks = 6", main_src)
        self.assertIn("time.sleep(3.0)", main_src)

        # 4. Cloudflare HTTP2 + CSP + QR canlı HTTPS yenileme
        rs = (ROOT / "remote_server.py").read_text(encoding="utf-8")
        self.assertIn('"http2"', rs)
        self.assertIn("Content-Security-Policy", rs)
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertIn("def _apply_window_icon(", ui_src)
        self.assertIn("has_https", ui_src)

    def test_v38_auto_updater_dialog_and_launch_fallback(self):
        # 1. ui.py güncelleme penceresi: tekil pencere koruması, alt buton önceliği, thread-safe çıkış & .exe/.dmg filtresi
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        for tok in (
            "_active_update_win",
            "_active_update_start_fn",
            'btns.pack(side="bottom", fill="x"',
            'is_installer = dl_url.lower().endswith((".exe", ".dmg"))',
            'self._safe_ui(lambda: self.root.after(1500, self._exit_from_tray))',
            'win.bind("<Destroy>", _on_win_destroy)',
        ):
            self.assertIn(tok, ui_src, f"ui.py güncelleme koruması eksik: {tok}")

        # 2. auto_updater.py: SHA-256 doğrulama + progress_cb + WinError 740 UAC fallback
        import hashlib
        import io
        from unittest import mock
        from core import auto_updater

        payload = b"MZ-fake-vorion-installer-payload"
        digest = hashlib.sha256(payload).hexdigest()
        sums_bytes = f"{digest}  VORION-3.8-Windows-Setup.exe\n".encode("ascii")

        class _FakeResp:
            def __init__(self, data: bytes):
                self._bio = io.BytesIO(data)
                self.headers = {"Content-Length": str(len(data))}

            def read(self, n: int = -1):
                return self._bio.read(n)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        progress_events = []
        with mock.patch.object(auto_updater, "_fetch_bytes", return_value=sums_bytes), \
             mock.patch.object(auto_updater, "backup_user_data_before_update", return_value=None), \
             mock.patch.object(auto_updater.urllib.request, "urlopen", return_value=_FakeResp(payload)), \
             mock.patch.object(auto_updater.subprocess, "Popen", side_effect=OSError(740, "Elevation required")), \
             mock.patch.object(auto_updater.os, "startfile", create=True) as mock_startfile:
            ok, msg = auto_updater.download_and_launch_installer(
                "https://github.com/fgud2383/Vorion/releases/download/v3.8/VORION-3.8-Windows-Setup.exe",
                asset_name="VORION-3.8-Windows-Setup.exe",
                sha256sums_url="https://github.com/fgud2383/Vorion/releases/download/v3.8/SHA256SUMS.txt",
                silent_replace=True,
                progress_cb=lambda p, d, t: progress_events.append((p, d, t)),
            )
            self.assertTrue(ok, msg)
            self.assertTrue(any(p == 100 for p, _, _ in progress_events))
            if auto_updater.sys.platform.startswith("win"):
                mock_startfile.assert_called_once()

    def test_v38_gemini_chat_ux_attachments_sessions_and_android_notif(self):
        import tempfile
        import xml.etree.ElementTree as ET
        from unittest import mock

        # 1. Android bildirim sürümü (v3.8) ve siyah-sarı V.O.R.I.O.N sembolü
        fg_src = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/VorionForegroundService.java").read_text(encoding="utf-8")
        self.assertIn("V.O.R.I.O.N v3.8 Aktif", fg_src)
        self.assertNotIn("v2.1 Aktif", fg_src)
        self.assertIn("R.drawable.ic_stat_vorion", fg_src)
        self.assertIn("0xFFF5A623", fg_src)
        self.assertIn("setLargeIcon", fg_src)

        ma_src = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("R.drawable.ic_stat_vorion", ma_src)
        self.assertIn("0xFFF5A623", ma_src)

        ico_xml = ROOT / "android_app/app/src/main/res/drawable/ic_stat_vorion.xml"
        self.assertTrue(ico_xml.exists())
        ET.fromstring(ico_xml.read_text(encoding="utf-8"))

        # 2. Sohbet oturumları: oluşturma, ekli mesaj, düzenleme, beğeni, sabitleme, silme
        from services import chat_sessions
        with tempfile.TemporaryDirectory() as td:
            sf = Path(td) / "chat_sessions.json"
            with mock.patch.object(chat_sessions, "_sessions_file", return_value=sf):
                s = chat_sessions.create_session("Yeni Sohbet")
                m1 = chat_sessions.append_message(
                    s["id"], "you", "Ders programımı analiz et",
                    attachments=[{"path": str(Path(td) / "ders.png"), "name": "ders.png", "kind": "image"}],
                )
                m2 = chat_sessions.append_message(s["id"], "ai", "Pazartesi 09:00 Mukavemet")
                self.assertTrue(chat_sessions.update_message(s["id"], m1["id"], "Ders programımı detaylı çıkar"))
                self.assertTrue(chat_sessions.set_feedback(s["id"], m2["id"], "up"))
                self.assertTrue(chat_sessions.toggle_pin(s["id"]))
                self.assertTrue(chat_sessions.rename_session(s["id"], "Ders Programım"))
                loaded = chat_sessions.get_session(s["id"])
                self.assertEqual(loaded["title"], "Ders Programım")
                self.assertTrue(loaded["pinned"])
                self.assertEqual(loaded["messages"][0]["text"], "Ders programımı detaylı çıkar")
                self.assertEqual(loaded["messages"][1]["feedback"], "up")
                md = chat_sessions.format_session_markdown(loaded)
                self.assertIn("# Ders Programım", md)
                self.assertTrue(chat_sessions.delete_session(s["id"]))

        # 3. Multimodal Gemini Vision / PDF analizi
        from services import gemini_extended
        with tempfile.TemporaryDirectory() as td:
            img_p = Path(td) / "schedule.png"
            img_p.write_bytes(b"\x89PNG\r\n\x1a\nfakepng")
            fake_resp = mock.Mock(text="Pazartesi 10:00 Dinamik")
            fake_cli = mock.Mock()
            fake_cli.models.generate_content.return_value = fake_resp
            with mock.patch.object(gemini_extended, "_get_cached_client", return_value=fake_cli):
                res = gemini_extended.gemini_chat_multimodal(
                    "Bu ders programını oku",
                    [{"path": str(img_p), "name": "schedule.png", "kind": "image"}],
                    api_key="test-key",
                )
                self.assertTrue(res["ok"])
                self.assertIn("Dinamik", res["reply"])

        # 4. Masaüstü UI: sol geçmiş çubuğu, sağ üst butonlar + ⋮ menü, Ctrl+V, ekler, düzenleme, beğeni, dinamik yörünge sembolü
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        for tok in (
            "self._chat_sidebar",
            "self._zen_three_dots_btn",
            "def _open_chat_three_dots_menu(",
            "def _on_zen_paste(",
            "def _attach_chat_files(",
            "def _begin_edit_message(",
            "def show_ai_activity(",
            "def _tick_ai_activity(",
            "def _open_images_gallery_modal(",
            '"👍"', '"👎"', '"↻"', '"📋"', '"•••"',
            "✏️ Yeni Sohbet", "🖼️ Resimler", "📓 Not Defteri",
        ):
            self.assertIn(tok, ui_src, f"ui.py yeni sohbet özelliği eksik: {tok}")

        main_src = (ROOT / "main.py").read_text(encoding="utf-8")
        ast.parse(main_src)
        self.assertIn("gemini_chat_multimodal", main_src)


if __name__ == "__main__":
    unittest.main()
