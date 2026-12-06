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
        self.assertEqual(auto_updater.APP_VERSION, "4.4")
        self.assertEqual(auto_updater.CURRENT_VERSION, "4.4")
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
            "const VORION_APP_VERSION = '4.4'",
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
        for token in ("function isPcOnline()", "function getApiUrl(", "function getAuthToken()", "callStandaloneVision", "APP_VERSION: '4.4'", "releases?per_page=10", "getLockoutRemainingSec", "thinkingBudget"):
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
        self.assertIn("v4.4", notes)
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
                "4.1",
                "4.4",
                "- Soru-cevap motoru güçlendirildi.\n- Otomatik güncelleme eklendi.\n",
            )
            diff = auto_updater.consume_post_update_diff()
            self.assertIsNotNone(diff)
            self.assertEqual(diff["from_version"], "4.1")
            self.assertEqual(diff["to_version"], "4.4")
            self.assertTrue(any("Soru-cevap" in b for b in diff["bullets"]))
            self.assertIn("4.1", diff["spoken_summary"])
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
        self.assertIn("hangover_sec=0.35", main_src)
        self.assertIn("silence_tail_chunks = 5", main_src)
        self.assertIn("time.sleep(3.0)", main_src)

        # 4. Cloudflare HTTP2 + CSP + QR canlı HTTPS yenileme
        rs = (ROOT / "remote_server.py").read_text(encoding="utf-8")
        self.assertIn('"http2"', rs)
        self.assertIn("Content-Security-Policy", rs)
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertIn("def _apply_window_icon(", ui_src)
        self.assertIn("has_https", ui_src)

    def test_v39_voice_spotify_mascot_reading_shutdown_and_themed_notifications(self):
        # 1. Spotify/Steam/UWP launcher fixes
        oa = (ROOT / "actions/open_app.py").read_text(encoding="utf-8")
        ast.parse(oa)
        for tok in ("def _launch_spotify_windows(", "def _launch_windows_uwp_by_name(", '"spotifay"', '"stim"', '"spotify:"'):
            self.assertIn(tok, oa, f"open_app.py v3.9 eksik: {tok}")

        # 2. Fast & accurate Turkish voice STT + noise/foreign-script filter
        main_src = (ROOT / "main.py").read_text(encoding="utf-8")
        for tok in ("silence_duration_ms=420", "thinking_budget=0", "min_rms=185.0", "onset_frames=2", "<noise>", "set_focus_reading_enabled"):
            self.assertIn(tok, main_src, f"main.py v3.9 eksik: {tok}")

        # 3. Focus mode book-reading mascot (PC + Mobile) & user toggle
        mascot_src = (ROOT / "mascot_overlay.py").read_text(encoding="utf-8")
        ast.parse(mascot_src)
        for tok in ("focus_reading_enabled", "def set_focus_reading_enabled(", "def _draw_reading_book("):
            self.assertIn(tok, mascot_src, f"mascot_overlay.py v3.9 eksik: {tok}")
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        for tok in ("def _toggle_mascot_focus_reading(", "def _toggle_manual_focus_mode(", "mascot_focus_reading"):
            self.assertIn(tok, ui_src, f"ui.py v3.9 eksik: {tok}")

        # 4. Custom PC shutdown timer & clean disconnect on immediate shutdown
        rs = (ROOT / "remote_server.py").read_text(encoding="utf-8")
        ast.parse(rs)
        for tok in ("def schedule_pc_shutdown(", '"disconnect_now"', "self.stop", 'body.get("minutes")'):
            self.assertIn(tok, rs, f"remote_server.py v3.9 eksik: {tok}")

        # 5. Mobile UI: SVG power icon (no broken ⏻), custom minutes, animated Vori + book reading, theme sync
        html = (ROOT / "mobile_ui/index.html").read_text(encoding="utf-8")
        self.assertIn('id="pcShutdownCustomMin"', html)
        self.assertIn("_pcShuttingDownUntil", html)
        self.assertIn("mascot-book", html)
        self.assertIn("mascotBlink", html)
        self.assertIn("setThemeAccentColor", html)
        self.assertIn("toggleMobileFocusReadingSetting", html)
        self.assertNotIn("\u23fb", html)
        self.assertIn("VORION_APP_VERSION = '4.4'", html)

        # 6. Android v4.2 themed notifications with V.O.R.I.O.N icon
        fg = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/VorionForegroundService.java").read_text(encoding="utf-8")
        self.assertIn("V.O.R.I.O.N v4.4 Aktif", fg)
        self.assertNotIn("v2.1", fg)
        self.assertIn("setLargeIcon", fg)
        self.assertIn("setColor(accentColor)", fg)

        ma = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("setThemeAccentColor", ma)
        self.assertIn("getNotificationAccentColor", ma)
        self.assertNotIn("ic_dialog_info", ma)
        self.assertIn("setLargeIcon(largeLogo)", ma)

    def test_v40_relaunch_apk_updater_cpu_qr_mail_camera_and_brief(self):
        # 1. Post-update relaunch (no skipifsilent)
        iss = (ROOT / "installer/vorion_installer.iss").read_text(encoding="utf-8")
        self.assertNotIn("skipifsilent", iss)
        self.assertIn("runasoriginaluser", iss)

        # 2. Android APK updater permission + multi-redirect + JSON parse
        ma = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("canRequestPackageInstalls", ma)
        self.assertIn("ACTION_MANAGE_UNKNOWN_APP_SOURCES", ma)
        html = (ROOT / "mobile_ui/index.html").read_text(encoding="utf-8")
        self.assertIn("okStart = !!parsed.ok", html)

        # 3. Real CPU measurement + QR auto-close + Dinle label on PC
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        self.assertIn("psutil.cpu_percent(interval=0.35)", ui_src)
        self.assertIn("def notify_qr_paired(", ui_src)
        self.assertIn('text="🎧 Dinle"', ui_src)
        self.assertNotIn("30sn Dinle", ui_src)

        # 4. Mail service (Gmail OAuth + IMAP) + Morning Brief integration
        ms = (ROOT / "services/mail_service.py").read_text(encoding="utf-8")
        ast.parse(ms)
        from services import mail_service
        self.assertEqual(mail_service.infer_imap_host("test@gmail.com"), "imap.gmail.com")
        self.assertEqual(mail_service.infer_imap_host("user@outlook.com"), "outlook.office365.com")
        ds = (ROOT / "services/drive_service.py").read_text(encoding="utf-8")
        self.assertIn("gmail.readonly", ds)
        mb = (ROOT / "services/morning_brief.py").read_text(encoding="utf-8")
        self.assertIn("mail_service.get_unread_emails", mb)

        # 5. Camera anti-spam & Daily Brief full view + Dinle label on Mobile
        self.assertIn("_lvAutoScan = false;", html)
        self.assertIn("card.id = 'morningBriefCard'", html)
        self.assertIn("flex-shrink:0", html)
        self.assertIn(">🎧 Dinle</button>", html)
        self.assertNotIn("30sn Dinle", html)
        lv = (ROOT / "services/live_vision.py").read_text(encoding="utf-8")
        self.assertIn("gereksiz cümleler ASLA kurma", lv)

    def test_v41_version_badge_mascot_toggle_streaming_mail_guide_and_account_auth(self):
        # 1. Version badge + non-overlapping navbar + Vori on/off toggle + streaming + mail modal + account auth on PC
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        for tok in (
            "self._top_ver_lbl",
            "def _toggle_mascot_visibility(",
            "def write_ai_stream_chunk(",
            "def finish_ai_stream_turn(",
            "def _open_mail_integration_modal(",
            "def _ensure_startup_account_gate(",
            "def _open_account_auth_modal(",
            "pbkdf2_hmac",
        ):
            self.assertIn(tok, ui_src, f"ui.py v4.1 eksik: {tok}")

        mascot_src = (ROOT / "mascot_overlay.py").read_text(encoding="utf-8")
        ast.parse(mascot_src)
        self.assertIn("def set_visible(", mascot_src)

        # 2. Simultaneous speaking + writing & check_emails tool in main.py + tool_defs.py
        main_src = (ROOT / "main.py").read_text(encoding="utf-8")
        for tok in ("write_ai_stream_chunk", "finish_ai_stream_turn", "on_mascot_visibility_toggle", 'elif name == "check_emails":'):
            self.assertIn(tok, main_src, f"main.py v4.1 eksik: {tok}")
        td_src = (ROOT / "tool_defs.py").read_text(encoding="utf-8")
        ast.parse(td_src)
        self.assertIn('"name": "check_emails"', td_src)

        # 3. Mail test & Turkish setup guide
        ms_src = (ROOT / "services/mail_service.py").read_text(encoding="utf-8")
        ast.parse(ms_src)
        self.assertIn("MAIL_SETUP_GUIDE_TR", ms_src)
        self.assertIn("def test_mail_connection(", ms_src)

        # 4. Mobile: top version badge, Vori on/off toggle, Account Creation & Login tabs
        html = (ROOT / "mobile_ui/index.html").read_text(encoding="utf-8")
        for tok in ('id="topVerBadge"', "toggleMobileMascotVisibility", "switchMobileAuthTab", "doMobileRegister", 'id="authRegPane"'):
            self.assertIn(tok, html, f"mobile_ui/index.html v4.1 eksik: {tok}")

    def test_v42_zero_freeze_updater_atom_and_clean_ui(self):
        import hashlib
        import io
        import tempfile
        import xml.etree.ElementTree as ET
        from unittest import mock

        # 1. Atom XML fallback (GitHub API 403 durumunda limitsiz güncelleme çözümü) + varlık koruması
        from core import auto_updater
        sample_atom = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <title>V.O.R.I.O.N v4.5 "Platinum" (Demo)</title>
            <link rel="alternate" type="text/html" href="https://github.com/fgud2383/Vorion/releases/tag/v4.5"/>
            <content type="html">&lt;ul&gt;&lt;li&gt;Atom test yeniligi&lt;/li&gt;&lt;/ul&gt;</content>
          </entry>
        </feed>"""
        with mock.patch.object(auto_updater, "_url_exists", return_value=True):
            parsed = auto_updater._parse_atom_releases(sample_atom)
            self.assertEqual(parsed["tag_name"], "v4.5")
            self.assertTrue(any(a["name"] == "VORION-4.5-Windows-Setup.exe" for a in parsed["assets"]))
            self.assertTrue(any(a["name"] == "SHA256SUMS.txt" for a in parsed["assets"]))

        # Kurulum paketi henüz derleniyorsa (varlık yoksa) erken güncelleme bildirimi çıkmamalı!
        with mock.patch.object(auto_updater, "_fetch_latest_release_entry", return_value={
            "tag_name": "v9.9",
            "name": "Building...",
            "assets": [{"name": "VORION-9.9-Android.apk", "browser_download_url": "https://github.com/x.apk"}],
        }):
            chk_incomplete = auto_updater.check_for_updates(current_version="4.2")
            self.assertFalse(chk_incomplete["available"])

        # SHA-256 doğrulama + ayrık Windows kurulum köprüsü testi
        payload = b"MZ-vorion-42-installer"
        digest = hashlib.sha256(payload).hexdigest()
        sums_bytes = f"{digest}  VORION-4.2-Windows-Setup.exe\n".encode("ascii")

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

        with mock.patch.object(auto_updater, "_fetch_bytes", return_value=sums_bytes), \
             mock.patch.object(auto_updater, "backup_user_data_before_update", return_value=None), \
             mock.patch.object(auto_updater.urllib.request, "urlopen", return_value=_FakeResp(payload)), \
             mock.patch.object(auto_updater, "_launch_windows_installer_trampoline") as mock_tramp:
            ok, msg = auto_updater.download_and_launch_installer(
                "https://github.com/fgud2383/Vorion/releases/download/v4.2/VORION-4.2-Windows-Setup.exe",
                asset_name="VORION-4.2-Windows-Setup.exe",
                sha256sums_url="https://github.com/fgud2383/Vorion/releases/download/v4.2/SHA256SUMS.txt",
            )
            self.assertTrue(ok, msg)
            if auto_updater.sys.platform.startswith("win"):
                mock_tramp.assert_called_once()

        # 2. Android sıfır-donma asenkron köprü + izin sonrası otomatik APK kurulum + ic_stat_vorion
        ma_src = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        for tok in (
            "nativePcFetchAsync",
            "callStandaloneAIAsync",
            "callStandaloneVisionAsync",
            "getAllContactsAsync",
            "resolveAsyncCallback",
            "pendingApkUrl",
            "R.drawable.ic_stat_vorion",
        ):
            self.assertIn(tok, ma_src, f"MainActivity.java v4.2 eksik: {tok}")

        fg_src = (ROOT / "android_app/app/src/main/java/com/vorionrobotics/vorion/VorionForegroundService.java").read_text(encoding="utf-8")
        self.assertIn("V.O.R.I.O.N v4.4 Aktif", fg_src)
        self.assertIn("R.drawable.ic_stat_vorion", fg_src)

        fp_xml = (ROOT / "android_app/app/src/main/res/xml/file_paths.xml").read_text(encoding="utf-8")
        ET.fromstring(fp_xml)
        self.assertIn("external-files-path", fp_xml)

        # 3. Mobil JS/HTML: asenkron köprü, Atom XML yedeği, uyarlanabilir yoklama (setInterval 1800 kaldırıldı!)
        js_src = (ROOT / "mobile_ui/vorion_modules.js").read_text(encoding="utf-8")
        html_src = (ROOT / "mobile_ui/index.html").read_text(encoding="utf-8")
        self.assertIn("__vorionAsyncCall", js_src)
        self.assertIn("_checkViaAtom", js_src)
        self.assertIn("scheduleAdaptivePoll", html_src)
        self.assertNotIn("}, 1800);", html_src)

        # 4. Masaüstü UI: resource_path tanımlı, başlangıç hesap ekranı aktif, v4.1 klasik tasarım + sohbet özellikleri tam
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        ast.parse(ui_src)
        self.assertIn("self._ensure_startup_account_gate()", ui_src)
        for tok in (
            "resource_path",
            "def _on_zen_paste(",
            "def _attach_chat_files(",
            "def _begin_edit_message(",
            "def show_ai_activity(",
            "def _hard_exit_for_update(",
            '"📋 Panodan Yapıştır"',
        ):
            self.assertIn(tok, ui_src, f"ui.py v4.4 eksik: {tok}")

    def test_v43_mascot_math_study_isolation_theme_and_remote_ui(self):
        """v4.3: Vori maskot aç/kapat, Unicode matematik formülleri, sohbet bazlı dosya izolasyonu, modern tema & mobil erişim."""
        import tempfile
        from services.math_formatter import format_math_in_text
        from actions import study_assistant as sa

        # 1. Unicode matematik formül motoru
        sample = (
            r"$$\text{\% Bağıl Hata} = \left(\frac{\text{Mutlak Belirsizlik}}{\text{Ölçülen Değer}}\right) \times 100$$"
            "\n"
            r"Bilimsel gösterim: $a \times 10^n$ ($1 \le a < 10$), hata $\pm 0.5\text{ cm}$, "
            r"$418.5 \rightarrow 418$, kök $\sqrt{x^2 + y^2}$."
        )
        out = format_math_in_text(sample)
        self.assertNotIn("$$", out)
        self.assertNotIn(r"\frac", out)
        self.assertNotIn(r"\text", out)
        self.assertNotIn(r"\times", out)
        self.assertNotIn(r"\le", out)
        self.assertNotIn(r"\rightarrow", out)
        self.assertIn("×", out)
        self.assertIn("≤", out)
        self.assertIn("±", out)
        self.assertIn("→", out)
        self.assertIn("ⁿ", out)
        self.assertIn("√(", out)

        # 2. Vori Maskot aç/kapat düzeltmesi (_closed & _clear_bubble, bozuk _alive / _hide_bubble yok)
        mascot_src = (ROOT / "mascot_overlay.py").read_text(encoding="utf-8")
        ast.parse(mascot_src)
        self.assertNotIn("self._alive", mascot_src)
        self.assertNotIn("self._hide_bubble", mascot_src)
        self.assertIn("self._clear_bubble()", mascot_src)
        self.assertIn("win.withdraw()", mascot_src)
        self.assertIn("win.deiconify()", mascot_src)

        # 3. Ders & Notlar sohbet bazlı dosya izolasyonu
        with tempfile.TemporaryDirectory() as td:
            orig_dir = sa.STUDY_DIR
            orig_files = sa.FILES_DIR
            orig_meta = sa.META_FILE
            orig_chats = sa.CHATS_FILE
            try:
                sa.STUDY_DIR = Path(td)
                sa.FILES_DIR = Path(td) / "files"
                sa.META_FILE = Path(td) / "library.json"
                sa.CHATS_FILE = Path(td) / "chats.json"
                sa.FILES_DIR.mkdir(parents=True, exist_ok=True)
                c1 = sa.create_chat("Fizik 1")
                c2 = sa.create_chat("Matematik 2")
                self.assertEqual(sa.get_chat_file_ids(c1["id"]), [])
                sa.attach_file_to_chat(c1["id"], "f_pdf_1")
                self.assertEqual(sa.get_chat_file_ids(c1["id"]), ["f_pdf_1"])
                self.assertEqual(sa.get_chat_file_ids(c2["id"]), [])
                sa.detach_file_from_chat(c1["id"], "f_pdf_1")
                self.assertEqual(sa.get_chat_file_ids(c1["id"]), [])
            finally:
                sa.STUDY_DIR = orig_dir
                sa.FILES_DIR = orig_files
                sa.META_FILE = orig_meta
                sa.CHATS_FILE = orig_chats

        # 4. Modern görsel tema seçici, klasik v4.1 üst bar & temiz sekmeli Mobil Erişim
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertIn("self._theme_popup_win", ui_src)
        self.assertIn("format_math_in_text", ui_src)
        self.assertNotIn("Sol kutu:", ui_src)
        self.assertNotIn("QR Eşleştirme Üret", ui_src)
        self.assertIn("📷  QR Kod ile Telefonu Eşleştir", ui_src)
        self.assertIn("def _rm_input(", ui_src)

    def test_v44_auth_gate_whatsapp_focus_guard_youtube_and_mobile_studio(self):
        """v4.4: Tam pencere giriş ekranı, kitap okuma odak kilidi, WhatsApp ek/etiket eşleşme, Pomodoro FocusGuard, YouTube & Mobil Stüdyo."""
        import re as _re
        import tempfile
        from actions import whatsapp as wa
        from services import focus_guard, youtube_downloader
        from tool_defs import TOOL_DECLARATIONS

        # 1. WhatsApp: Türkçe yönelme eki ('Agalara' -> '(G)AGALAR', 'Efeye' -> 'Efe') ve tek harfli yanlış eşleşme koruması
        with tempfile.TemporaryDirectory() as td:
            orig_pb = wa.PHONEBOOK_FILE
            try:
                wa.PHONEBOOK_FILE = Path(td) / "phone_book.json"
                synced = wa.sync_phone_contacts([
                    {"name": "E Roket4.sınıf", "phone": "+905551112233"},
                    {"name": "(G)AGALAR", "phone": "+905554445566"},
                    {"name": "Kaan Tetik", "phone": "05441234567"},
                ])
                self.assertEqual(synced, 3)
                # 'Efe' artık 'E Roket4.sınıf' ile YANLIŞ eşleşmemeli!
                self.assertIsNone(wa._find_contact("Efe"))
                # 'Agalara' ve 'Agalar' -> '(G)AGALAR' ile tam eşleşmeli ve telefon numarasını okuyabilmeli!
                hit_agalar = wa._find_contact("Agalara")
                self.assertIsNotNone(hit_agalar)
                self.assertEqual(hit_agalar["display_name"], "(G)AGALAR")
                self.assertEqual(wa._extract_entry_phone(hit_agalar), "+905554445566")
                # 'Kaana' -> 'Kaan Tetik'
                hit_kaan = wa._find_contact("Kaana")
                self.assertIsNotNone(hit_kaan)
                self.assertEqual(hit_kaan["display_name"], "Kaan Tetik")
            finally:
                wa.PHONEBOOK_FILE = orig_pb

        # 2. Pomodoro FocusGuard modülü ve Mascot set_focus_lock
        self.assertFalse(focus_guard.FOCUS_GUARD.is_active)
        mascot_src = (ROOT / "mascot_overlay.py").read_text(encoding="utf-8")
        self.assertIn("def set_focus_lock(", mascot_src)
        self.assertIn("self._focus_locked", mascot_src)

        # 3. YouTube İndirici: kanonik URL, çoklu istemci yedeği, tool_defs & PyInstaller collect_submodules
        yt_src = (ROOT / "services/youtube_downloader.py").read_text(encoding="utf-8")
        self.assertIn("mobile_fallback", yt_src)
        self.assertIn("def _find_ffmpeg_binary(", yt_src)
        tool_names = {t["name"] for t in TOOL_DECLARATIONS}
        self.assertIn("download_youtube_video", tool_names)
        spec_src = (ROOT / "VORION.spec").read_text(encoding="utf-8")
        self.assertIn('collect_submodules("yt_dlp")', spec_src)

        # 4. Tam pencere açılış giriş ekranı (solda Giriş Yap, sağda Hesap Oluştur) & Gelişmiş Ayarlar linkleri
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertIn("gate.place(relx=0, rely=0, relwidth=1, relheight=1)", ui_src)
        idx_login = ui_src.index('btn_log_tab = tk.Button(tab_bar, text="🔐 Giriş Yap"')
        idx_reg = ui_src.index('btn_reg_tab = tk.Button(tab_bar, text="✨ Hesap Oluştur"')
        self.assertLess(idx_login, idx_reg, "Giriş Yap sekmesi solda (önce) tanımlı olmalı!")
        self.assertIn("https://console.cloud.google.com/apis/credentials", ui_src)
        self.assertIn("FOCUS_GUARD.activate(", ui_src)

        # 5. Mobil arayüz: sıfır window.prompt(), modern #mediaStudioModal, window.pcIsOnline senkronu & QR otomatik doldurma
        html_src = (ROOT / "mobile_ui/index.html").read_text(encoding="utf-8")
        js_src = (ROOT / "mobile_ui/vorion_modules.js").read_text(encoding="utf-8")
        # Kod içinde çalıştırılabilir `prompt(` çağrısı kalmamış olmalı (yalnızca yorum satırlarında geçebilir)
        code_no_comments = _re.sub(r"<!--[\s\S]*?-->|//[^\n]*", "", html_src)
        self.assertIsNone(_re.search(r"(?<![a-zA-Z0-9_])prompt\s*\(", code_no_comments))
        self.assertIn('id="mediaStudioModal"', html_src)
        self.assertIn('id="vorionInputModal"', html_src)
        self.assertIn("window.pcIsOnline = pcIsOnline;", html_src)
        self.assertIn("window.token = token;", html_src)
        self.assertIn("pcApiFetch('/api/pc_shutdown'", js_src)
        rs_src = (ROOT / "remote_server.py").read_text(encoding="utf-8")
        self.assertIn("def _build_mobile_autofill_bundle(", rs_src)


if __name__ == "__main__":
    unittest.main()
