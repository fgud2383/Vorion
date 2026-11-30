"""V.O.R.I.O.N — 11 Maddelik Düzeltme & Geliştirme Doğrulama Testleri."""

import inspect
import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


class TestV251Fixes(unittest.TestCase):
    # 1 & 2. Türkçe Günlük Özet + RMS Sessizlik/Gürültü Eşiği
    def test_pcm16_rms_noise_gate(self):
        import main
        silent = struct.pack("<100h", *([0] * 100))
        loud = struct.pack("<100h", *([2500] * 100))
        self.assertLess(main.VorionLive._pcm16_rms(silent), 10.0)
        self.assertGreater(main.VorionLive._pcm16_rms(loud), 2000.0)

    def test_morning_brief_is_turkish(self):
        from services import morning_brief
        res = morning_brief.build_morning_brief()
        self.assertTrue(res.get("ok"))
        text = (res.get("title", "") + " " + res.get("text", "")).lower()
        self.assertNotIn("good morning", text)
        self.assertNotIn("weather", text)

    # 3. Beyaz Tkinter Pop-up (simpledialog) Tamamen Kaldırıldı
    def test_zero_simpledialog_in_ui(self):
        ui_src = (ROOT / "ui.py").read_text(encoding="utf-8")
        self.assertNotIn("simpledialog", ui_src)

    # 4. YouTube Video İndirme Modülü (yt-dlp)
    def test_youtube_downloader_validation_and_module(self):
        from services import url_analyzer, youtube_downloader
        self.assertEqual(url_analyzer.classify_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")["kind"], "youtube")
        self.assertEqual(url_analyzer.classify_url("https://youtu.be/dQw4w9WgXcQ")["kind"], "youtube")
        self.assertEqual(url_analyzer.classify_url("https://youtube.com/shorts/abc12345678")["kind"], "youtube")
        self.assertEqual(url_analyzer.classify_url("https://example.com/page")["kind"], "web")
        bad = youtube_downloader.download_youtube("https://example.com/not-yt")
        self.assertFalse(bad.get("ok"))

    # 5. Görüntü Üretimi 404 Model Kaldırıldı & Güncel Modeller
    def test_image_generation_no_deprecated_404_model(self):
        src = (ROOT / "services" / "media_generation.py").read_text(encoding="utf-8")
        self.assertNotIn("gemini-2.0-flash-exp-image-generation", src)
        self.assertIn("imagen-3.0-generate-002", src)
        self.assertIn("_generate_image_pollinations_fallback", src)

    # 6. Ders & Özet PDF Metin Çıkarımı (pypdf)
    def test_pdf_text_extraction_with_pypdf(self):
        from pypdf import PdfWriter
        from actions import study_assistant

        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
            writer.write(tf)
            tmp_pdf = Path(tf.name)
        try:
            extracted = study_assistant._extract_pdf_text(tmp_pdf)
            self.assertIsInstance(extracted, str)
        finally:
            tmp_pdf.unlink(missing_ok=True)

    # 7. Tam Esnek Pomodoro Süresi (Doğal Dil Komutları)
    def test_flexible_pomodoro_parsing(self):
        from core.offline_commands import parse_timer_command
        r1 = parse_timer_command("40 dakikalık pomodoro başlat")
        self.assertIsNotNone(r1)
        self.assertEqual(r1[1], 2400)
        r2 = parse_timer_command("12 dk odaklanalım")
        self.assertIsNotNone(r2)
        self.assertEqual(r2[1], 720)
        r3 = parse_timer_command("pomodoro başlat")
        self.assertIsNotNone(r3)
        self.assertEqual(r3[1], 1500)

    # 8. Canlı Ekran Rehberi Hızlı Sıkıştırma Parametreleri
    def test_live_vision_fast_capture_defaults(self):
        from services import live_vision
        sig = inspect.signature(live_vision.capture_screen_jpeg)
        self.assertLessEqual(sig.parameters["max_width"].default, 900)
        self.assertLessEqual(sig.parameters["quality"].default, 65)

    # 9. "Steam'i aç" / "Steami aç" / "Steam ı aç" Komut Çözümleme & Başlatma
    def test_steam_turkish_accusative_and_launch(self):
        from actions import open_app as oa
        from core.offline_commands import try_offline_command

        for raw in ("Steam'i", "Steami", "Steam ı", "steam"):
            self.assertEqual(oa._strip_turkish_accusative(raw), "steam", f"Ek temizlenemedi: {raw}")

        with mock.patch.object(oa, "_launch_steam_windows", return_value=(True, "Steam başlatıldı.")) as m_steam:
            for phrase in ("Steam'i aç", "Steami aç", "Steam ı aç", "steam aç"):
                m_steam.reset_mock()
                res = try_offline_command(phrase)
                self.assertIsNotNone(res, f"Offline parser eşleşmedi: {phrase}")
                self.assertIn("Steam", res)
                m_steam.assert_called_once()

    # 10. Komuta Paneli Sola/Sağa/Yukarı/Aşağı Serbest Sürükle-Bırak
    def test_command_panel_left_right_drag_and_reset(self):
        import ui
        try:
            with mock.patch.object(ui, "save_app_config", side_effect=lambda d: d):
                app = ui.VorionUI()
        except Exception as exc:
            self.skipTest(f"Tkinter display kullanılamıyor: {exc}")
        try:
            with mock.patch.object(ui, "save_app_config", side_effect=lambda d: d):
                app.root.update()
                self.assertIn("time", app._hud_layout["left"])
                self.assertIn("weather", app._hud_layout["right"])

                # Sol sütundaki 'time' kartını sağ sütuna taşı
                app._move_widget_column("time")
                self.assertNotIn("time", app._hud_layout["left"])
                self.assertIn("time", app._hud_layout["right"])

                # Sağ sütundaki 'weather' kartını sol sütuna en başa yerleştir
                app._place_widget_at("weather", "left", 0)
                self.assertEqual(app._hud_layout["left"][0], "weather")
                self.assertNotIn("weather", app._hud_layout["right"])

                # Varsayılana sıfırla
                app._reset_left_widgets()
                self.assertEqual(app._hud_layout["left"], ["time", "sys", "timer", "notes"])
                self.assertEqual(app._hud_layout["right"], ["weather", "sched", "chat"])
        finally:
            try:
                app.root.destroy()
            except Exception:
                pass

    # 11. Tüm Proje Genelinde Sıfır "Astra AI" İfadesi
    def test_zero_astra_ai_references_repo_wide(self):
        skip_dirs = {"venv", ".git", "build", "dist", "__pycache__", ".gradle"}
        exts = {".py", ".js", ".html", ".md", ".txt"}
        hits = []
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in skip_dirs]
            for fn in filenames:
                p = Path(dirpath) / fn
                if p.suffix.lower() not in exts:
                    continue
                if p.name == "test_v251_fixes.py":
                    continue
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                if "astra" in txt.lower():
                    hits.append(str(p.relative_to(ROOT)))
        self.assertEqual(hits, [], f"Astra referansı kalan dosyalar: {hits}")


if __name__ == "__main__":
    unittest.main()
