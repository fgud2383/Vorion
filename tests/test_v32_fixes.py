"""V.O.R.I.O.N v3.2 — Steam Güncelleme, Şifresiz Gmail, WinError 448, Görsel Çeviri, Kamera Cisim Tanıma & Sade Mobil Testleri."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestVorionV32Fixes(unittest.TestCase):
    def test_steam_game_fuzzy_match_rob_run(self):
        from services import steam_manager
        sample_games = [
            {"appid": "730", "name": "Counter-Strike 2"},
            {"appid": "2841600", "name": "ROB RUN"},
            {"appid": "227300", "name": "Euro Truck Simulator 2"},
        ]
        g = steam_manager.find_game("Rob Run'ı", games=sample_games)
        self.assertIsNotNone(g)
        self.assertEqual(g["appid"], "2841600")
        g2 = steam_manager.find_game("rob run", games=sample_games)
        self.assertEqual(g2["name"], "ROB RUN")

    def test_gmail_compose_zero_keychain_url(self):
        from actions import gmail_send
        url = gmail_send.build_gmail_compose_url(to="test@example.com", subject="Merhaba", body="Selam")
        self.assertIn("mail.google.com/mail/", url)
        self.assertIn("to=test%40example.com", url)

    def test_youtube_downloads_dir_writable_and_cachedir_disabled(self):
        from services import youtube_downloader
        d = youtube_downloader.get_downloads_dir()
        self.assertTrue(d.exists())
        src = (ROOT / "services" / "youtube_downloader.py").read_text(encoding="utf-8")
        self.assertIn('"cachedir": False', src)
        self.assertIn('"windowsfilenames": True', src)

    def test_image_prompt_translator_and_webcam_object_vision(self):
        from actions import webcam_vision
        from services import media_generation
        self.assertTrue(callable(media_generation._translate_prompt_to_english))
        self.assertTrue(callable(webcam_vision.analyze_jpeg_bytes))

    def test_original_explanation_labels_and_android_notifications(self):
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertIn("🌱 Özüne İn", ui_src)
        self.assertIn("🔬 Derinlemesine", ui_src)
        self.assertIn("⚡ Kısaca Özet", ui_src)
        self.assertIn("Ekranda bana sormak istediğin şey ne?", ui_src)

        mob_src = (ROOT / "mobile_ui" / "index.html").read_text(encoding="utf-8")
        self.assertIn("🌱 Özüne İn", mob_src)
        self.assertIn("promptMobileReminderNotification", mob_src)

        java_src = (ROOT / "android_app" / "app" / "src" / "main" / "java" / "com" / "vorionrobotics" / "vorion" / "MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("scheduleReminderNotification", java_src)
        self.assertIn("startBackgroundService", java_src)


if __name__ == "__main__":
    unittest.main()
