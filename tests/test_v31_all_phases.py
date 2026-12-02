"""V.O.R.I.O.N v3.1 — Faz 2–6 Kapsamlı Modül & Güvenlik Denetim Testleri."""

import datetime
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


class TestVorionV31AllPhases(unittest.TestCase):
    # Faz 2: Çalışma Alanları (Workspaces)
    def test_workspaces_switch_and_list(self):
        from services import workspaces
        fake_cfg = {}
        with mock.patch.object(workspaces, "get_app_config_value", side_effect=lambda k, d=None: fake_cfg.get(k, d)), \
             mock.patch.object(workspaces, "save_app_config", side_effect=lambda u: fake_cfg.update(u)):
            ws = workspaces.list_workspaces()
            self.assertIn("okul", ws)
            self.assertIn("proje", ws)
            self.assertIn("kisisel", ws)
            res = workspaces.switch_workspace("okul")
            self.assertTrue(res["ok"])
            self.assertEqual(fake_cfg["active_workspace"], "okul")

    # Faz 3: Belge & Sunum Dışa Aktarıcı (PDF, DOCX, PPTX)
    def test_doc_exporter_pdf_docx_pptx(self):
        from services import doc_exporter
        md = "# Kuantum Özeti\n## Temel Kavramlar\n- Süperpozisyon\n- Dolanıklık\n## Sonuç\nÖnemli özet."
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            r_docx = doc_exporter.export_docx(md, title="Test Word", output_path=d / "out.docx")
            self.assertTrue(r_docx["ok"])
            with zipfile.ZipFile(r_docx["path"]) as zf:
                self.assertIn("word/document.xml", zf.namelist())

            r_pptx = doc_exporter.export_pptx(md, title="Test Sunum", output_path=d / "out.pptx")
            self.assertTrue(r_pptx["ok"])
            self.assertGreaterEqual(r_pptx["slides"], 2)
            with zipfile.ZipFile(r_pptx["path"]) as zf:
                self.assertIn("ppt/slides/slide1.xml", zf.namelist())

            r_pdf = doc_exporter.export_pdf(md, title="Test PDF", output_path=d / "out.pdf")
            self.assertTrue(r_pdf["ok"])
            self.assertTrue(Path(r_pdf["path"]).read_bytes().startswith(b"%PDF"))

    # Faz 4: İsviçre Çakısı Dosya Dönüştürücü + Path Traversal Koruması
    def test_swiss_knife_images_to_pdf_and_path_traversal_block(self):
        from PIL import Image
        from services import file_swiss_knife as fsk

        # Sistem dizinine Path Traversal girişimi reddedilmeli
        self.assertFalse(fsk.is_path_allowed("C:/Windows/System32/cmd.exe"))
        with self.assertRaises(PermissionError):
            fsk.remove_background("C:/Windows/System32/drivers/etc/hosts")

        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "a.png"
            p2 = Path(td) / "b.png"
            Image.new("RGB", (40, 40), (255, 255, 255)).save(p1)
            Image.new("RGB", (40, 40), (10, 20, 30)).save(p2)

            res_pdf = fsk.images_to_pdf([p1, p2], output_path=Path(td) / "merged.pdf")
            self.assertTrue(res_pdf["ok"])
            self.assertEqual(res_pdf["pages"], 2)

            res_bg = fsk.remove_background(p1, output_path=Path(td) / "nobg.png")
            self.assertTrue(res_bg["ok"])
            self.assertTrue(Path(res_bg["path"]).exists())

    # Faz 4: Voice-to-Action & Görsel Ekran Görüntüsü Arşivi
    def test_voice_to_action_and_screenshot_archive(self):
        from services import screenshot_archive, voice_to_action
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            res = voice_to_action.parse_and_distribute(
                "Yarın saat 14:30 doktor randevusu var. Akşam faturayı ödemeyi hatırlat. Yeni proje fikri olarak sesli asistan ekle.",
                use_ai=False,
                reminders_path=d / "rems.json",
                notes_path=d / "notes.json",
            )
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(res["calendar_count"], 1)
            self.assertGreaterEqual(res["reminders_count"], 1)
            self.assertGreaterEqual(res["notes_count"], 1)

            ar = screenshot_archive.archive_screenshot(
                b"\xff\xd8\xff\xe0fakejpg",
                description="Arduino devre şeması ve pin bağlantıları",
                tags=["devre", "şema", "arduino"],
                archive_dir=d / "shots",
                use_ai=False,
            )
            self.assertTrue(ar["ok"])
            found = screenshot_archive.search_screenshots("devre şeması", archive_dir=d / "shots")
            self.assertEqual(len(found), 1)
            self.assertIn("Arduino", found[0]["description"])

    # Faz 5: GitHub/Git Diff, Zamanlanmış Rutinler, E-posta Triyajı & Şifreli Harcama Kasası
    def test_dev_routines_email_and_encrypted_finance(self):
        from services import dev_github_tracker, email_triage, finance_tracker, routine_scheduler

        diff = dev_github_tracker.summarize_local_git_diff(ROOT)
        self.assertTrue(diff["ok"])

        self.assertTrue(email_triage.classify_email_importance("Final Sınavı Takvimi", "dekanlik@uni.edu.tr"))
        self.assertFalse(email_triage.classify_email_importance("Büyük İndirim Kampanya!", "noreply@shop.com"))
        draft = email_triage.draft_reply("Proje Teslimi", "Ahmet Yılmaz <a@b.com>")
        self.assertIn("Ahmet Yılmaz", draft)

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            rt_file = d / "routines.json"
            routine_scheduler.add_routine("Test Gece", "time", "organize_downloads", time_str="23:00", path=rt_file)
            due_time = routine_scheduler.evaluate_due_routines(
                now=datetime.datetime(2026, 12, 2, 23, 0), path=rt_file,
            )
            self.assertTrue(any(r["name"] == "Test Gece" for r in due_time))
            due_bat = routine_scheduler.evaluate_due_routines(
                battery_percent=15, plugged_in=False, path=rt_file,
            )
            self.assertTrue(any(r["action"] == "power_save" for r in due_bat))

            fin_file = d / "finance.enc"
            r1 = finance_tracker.parse_finance_command("Bugün 220 TL yemek harcadım", path=fin_file)
            self.assertIsNotNone(r1)
            self.assertTrue(r1["ok"])
            r2 = finance_tracker.parse_finance_command("Her ayın 15'inde Spotify yenileniyor", path=fin_file)
            self.assertIsNotNone(r2)
            self.assertTrue(r2["ok"])
            # Diskteki dosya düz metin OLMAMALI (şifreli Fernet AES)
            raw_bytes = fin_file.read_bytes()
            self.assertNotIn(b"Spotify", raw_bytes)
            self.assertNotIn(b"220", raw_bytes)

            summ = finance_tracker.monthly_summary(path=fin_file)
            self.assertEqual(summ["total"], 220.0)
            up = finance_tracker.upcoming_subscriptions(today=datetime.date(2026, 12, 14), path=fin_file)
            self.assertEqual(len(up), 1)
            self.assertEqual(up[0]["name"], "Spotify")
            self.assertEqual(up[0]["when"], "yarın")

    # Faz 6: Statik Güvenlik & Otomatik Güncelleme Yedeği + README Ekran Görüntüleri
    def test_static_security_no_shell_true_and_readme_screenshots(self):
        for py in (ROOT / "services").glob("*.py"):
            src = py.read_text(encoding="utf-8")
            self.assertNotIn("shell=True", src, f"Güvensiz shell=True bulundu: {py.name}")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("assets/screenshots/01_zen_sohbet.png", readme)
        self.assertIn("Şeffaflık Notu", readme)
        self.assertTrue((ROOT / ".env.example").exists())
        from core import auto_updater
        self.assertTrue(callable(auto_updater.backup_user_data_before_update))


if __name__ == "__main__":
    unittest.main()
