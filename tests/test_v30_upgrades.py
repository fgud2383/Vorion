"""V.O.R.I.O.N v3.0 — Sistem Tepsisi, VAD, PIN Koruması, OAuth2, 60s QR, OCR, SM-2, Kaydedici, Kuyruk, Alt+Space & Ollama Testleri."""

import inspect
import math
import struct
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


class TestVorionV30Upgrades(unittest.TestCase):
    # 1. Real VAD (insan sesi spektrumu vs sessizlik & fan gürültüsü)
    def test_vad_distinguishes_speech_band_from_silence_and_hum(self):
        from core.vad_engine import VoiceActivityDetector
        vad = VoiceActivityDetector(sample_rate=16000, min_rms=200.0, onset_frames=1, hangover_sec=0.0)
        n = 1600  # 100ms @ 16kHz
        # Sessizlik -> False
        silence = struct.pack(f"<{n}h", *([0] * n))
        self.assertFalse(vad.is_speech(silence, now=1.0))

        # 60 Hz fan uğultusu (insan konuşma bandı 300-3400 Hz dışında) -> False
        hum = struct.pack(
            f"<{n}h",
            *[int(2500 * math.sin(2 * math.pi * 60 * i / 16000)) for i in range(n)],
        )
        self.assertFalse(vad.is_speech(hum, now=2.0))

        # 600 Hz + 1400 Hz insan konuşma formant bandı -> True
        speech = struct.pack(
            f"<{n}h",
            *[int(1800 * math.sin(2 * math.pi * 600 * i / 16000) + 1200 * math.sin(2 * math.pi * 1400 * i / 16000)) for i in range(n)],
        )
        self.assertTrue(vad.is_speech(speech, now=3.0))

    # 2. 4 Haneli PIN Brute-Force Kilidi (5 yanlış -> 30s -> 120s -> 600s)
    def test_pin_brute_force_escalating_lockout(self):
        from core import pin_security
        fake_cfg = {
            "desktop_pin_salt": "testsalt",
            "desktop_pin_hash": pin_security.hash_pin("1234", "testsalt"),
            "desktop_pin_failed_attempts": 0,
            "desktop_pin_lock_stage": 0,
            "desktop_pin_lock_until": 0,
        }
        with mock.patch.object(pin_security, "get_app_config_value", side_effect=lambda k, d=None: fake_cfg.get(k, d)), \
             mock.patch.object(pin_security, "save_app_config", side_effect=lambda u: fake_cfg.update(u)):
            t0 = 1000.0
            for i in range(4):
                r = pin_security.verify_pin_with_lockout("9999", now=t0)
                self.assertFalse(r["ok"])
                self.assertFalse(r["locked"])
            # 5. yanlış deneme -> 30 sn kilit
            r5 = pin_security.verify_pin_with_lockout("9999", now=t0)
            self.assertTrue(r5["locked"])
            self.assertEqual(r5["remaining_sec"], 30)

            # Kilitliyken doğru PIN bile reddedilir
            r_during = pin_security.verify_pin_with_lockout("1234", now=t0 + 10)
            self.assertFalse(r_during["ok"])
            self.assertTrue(r_during["locked"])

            # Süre dolduktan sonra doğru PIN açar ve sayacı sıfırlar
            r_ok = pin_security.verify_pin_with_lockout("1234", now=t0 + 35)
            self.assertTrue(r_ok["ok"])
            self.assertEqual(fake_cfg["desktop_pin_lock_stage"], 0)

    # 3. QR Eşleştirme Güvenliği (60 saniye TTL + tek kullanımlık)
    def test_qr_pairing_60s_ttl_and_single_use(self):
        from core.qr_pairing import OneTimeQRPairing, PAIRING_TTL_SECONDS
        import remote_server
        self.assertEqual(PAIRING_TTL_SECONDS, 60)
        sig = inspect.signature(remote_server.VorionRemoteServer.create_pair_uri)
        self.assertIn(sig.parameters["ttl_sec"].default, (60, 180))

        p = OneTimeQRPairing()
        b = p.create_pairing_bundle(device_shared_secret="super-secret-key-1234567890")
        # 61 sn sonra süresi dolmuş olmalı
        ok_exp, _ = p.decrypt_and_consume(b["qr_uri"], b["pin"], now_utc=b["expires_at"] + 1)
        self.assertFalse(ok_exp)
        # Geçerli sürede 1. kullanım başarılı, 2. kullanım reddedilir
        ok1, _ = p.decrypt_and_consume(b["qr_uri"], b["pin"], now_utc=b["expires_at"] - 10)
        self.assertTrue(ok1)
        ok2, _ = p.decrypt_and_consume(b["qr_uri"], b["pin"], now_utc=b["expires_at"] - 5)
        self.assertFalse(ok2)

    # 4. yt-dlp Otomatik Güncelleyici & Algoritma Hatası Algılama
    def test_yt_dlp_updater_helpers(self):
        from services import youtube_downloader
        self.assertTrue(youtube_downloader._looks_like_algo_error("HTTP Error 403: Forbidden"))
        self.assertTrue(youtube_downloader._looks_like_algo_error("Unable to extract nsig signature"))
        self.assertFalse(youtube_downloader._looks_like_algo_error("Disk full"))
        self.assertTrue(callable(youtube_downloader.update_yt_dlp))

    # 5. Taranmış PDF için pypdfium2 Görsel OCR Dönüştürücüsü
    def test_scanned_pdf_renders_to_jpeg_via_pypdfium2(self):
        from pypdf import PdfWriter
        from actions import study_assistant
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
            writer.write(tf)
            tmp_pdf = Path(tf.name)
        try:
            imgs = study_assistant._render_scanned_pdf_pages(tmp_pdf, max_pages=2)
            self.assertEqual(len(imgs), 1)
            self.assertTrue(imgs[0].startswith(b"\xff\xd8"))  # geçerli JPEG başlığı
        finally:
            tmp_pdf.unlink(missing_ok=True)

    # 6. Google Drive OAuth2 + PKCE
    def test_google_drive_oauth2_pkce_pair(self):
        from services import drive_service
        v, c = drive_service._make_pkce_pair()
        self.assertGreaterEqual(len(v), 40)
        self.assertNotEqual(v, c)
        res = drive_service.start_oauth_flow(client_id="")
        self.assertFalse(res["ok"])
        self.assertEqual(res["status"], "missing_client_id")

    # 7. SM-2 Aralıklı Tekrar (Spaced Repetition)
    def test_sm2_spaced_repetition_algorithm_and_due_cards(self):
        from services import spaced_repetition
        with tempfile.TemporaryDirectory() as td:
            db_p = Path(td) / "sr.json"
            t0 = 1_700_000_000.0
            c1 = spaced_repetition.record_review("Mitokondri nedir?", "Hücrenin enerji santrali", "easy", deck="Biyoloji", now=t0, db_path=db_p)
            self.assertEqual(c1["interval_days"], 1)
            c2 = spaced_repetition.record_review("Mitokondri nedir?", "Hücrenin enerji santrali", "easy", deck="Biyoloji", now=t0 + 86400, db_path=db_p)
            self.assertEqual(c2["interval_days"], 6)
            # Zor -> tekrar 1 güne düşer
            c3 = spaced_repetition.record_review("Mitokondri nedir?", "Hücrenin enerji santrali", "hard", deck="Biyoloji", now=t0 + 2 * 86400, db_path=db_p)
            self.assertEqual(c3["interval_days"], 1)
            due = spaced_repetition.get_due_cards(now=t0 + 4 * 86400, db_path=db_p)
            self.assertEqual(len(due), 1)
            self.assertEqual(due[0]["front"], "Mitokondri nedir?")

    # 8. İptal Edilebilir Görev Kuyruğu
    def test_task_queue_cancellation(self):
        from services import task_queue
        def _slow(cancel_check=None):
            for _ in range(40):
                if cancel_check and cancel_check():
                    return {"ok": False, "cancelled": True}
                time.sleep(0.02)
            return {"ok": True}
        tid = task_queue.submit("test_cancel", "İptal Testi", _slow)
        self.assertTrue(task_queue.cancel(tid))
        self.assertTrue(task_queue.is_cancelled(tid))
        time.sleep(0.15)
        snap = task_queue.get(tid)
        self.assertEqual(snap["status"], "cancelled")

    # 9. Ders & Toplantı Kaydedici + Ollama İstemcisi + UI Sembolleri
    def test_meeting_recorder_ollama_and_ui_symbols(self):
        from services import meeting_recorder, ollama_client
        self.assertFalse(meeting_recorder.RECORDER.is_recording)
        missing = meeting_recorder.analyze_recording(Path("nonexistent_12345.wav"))
        self.assertFalse(missing["ok"])
        self.assertTrue(callable(ollama_client.ask_ollama_with_rag))

        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        for sym in (
            "_init_system_tray",
            "_hide_to_tray",
            "_restore_from_tray",
            "_open_quick_command_palette",
            "_open_task_queue_popover",
            "_toggle_meeting_recorder",
            "_rate_flashcard_sm2",
            "_run_yt_dlp_update",
        ):
            self.assertIn(sym, ui_src)


if __name__ == "__main__":
    unittest.main()
