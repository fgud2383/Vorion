"""
VORION v2.0 — Faz 2, 3, 4 ve Statik Güvenlik Taraması (Faz 5) Test Paketi
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from actions.file_organizer import organize_folder_safe
from core.clipboard_history import SmartClipboardHistory, looks_sensitive
from core.local_rag import LocalMiniRAG
from core.themes import list_themes
from core.voice_profiles import PERSONALITY_PROFILES


class TestVorionV2ModulesAndStaticSecurity(unittest.TestCase):
    def test_mini_rag_indexing_citations_and_path_traversal_block(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "allowed"
            outside = Path(td) / "secret_outside"
            root.mkdir()
            outside.mkdir()

            doc = root / "esp32_datasheet.md"
            doc.write_text(
                "ESP32-S3 çalışma voltajı 3.3V ve maksimum GPIO akımı 40mA değerindedir.\n"
                "Wi-Fi 2.4 GHz ve Bluetooth 5 LE destekler.",
                encoding="utf-8",
            )
            secret_doc = outside / "private.txt"
            secret_doc.write_text("GIZLI_VERI", encoding="utf-8")

            rag = LocalMiniRAG(allowed_folders=[root], index_path=Path(td) / "rag_idx.json")
            ok_in, _ = rag.index_file(doc)
            self.assertTrue(ok_in)

            # Path Traversal denemesi kesinlikle reddedilmeli
            traversal_path = root / ".." / "secret_outside" / "private.txt"
            ok_out, msg_out = rag.index_file(traversal_path)
            self.assertFalse(ok_out)
            self.assertIn("engellendi", msg_out.lower())

            ans = rag.answer_query("ESP32 çalışma voltajı ve GPIO akımı nedir?")
            self.assertIn("esp32_datasheet.md", ans)
            self.assertIn("3.3V", ans)

    def test_file_organizer_categorization_and_traversal_block(self):
        with tempfile.TemporaryDirectory() as td:
            dl = Path(td) / "Downloads"
            outside = Path(td) / "WindowsSystem"
            dl.mkdir()
            outside.mkdir()

            (dl / "notlar.pdf").write_bytes(b"%PDF-1.4")
            (dl / "parca.stl").write_text("solid part", encoding="utf-8")
            (dl / "foto.png").write_bytes(b"PNG")

            res = organize_folder_safe(target_folder=dl, allowed_roots=[dl])
            self.assertIn("3 dosya düzenlendi", res)
            self.assertTrue((dl / "PDF_Belgeler" / "notlar.pdf").exists())
            self.assertTrue((dl / "3D_Modeller" / "parca.stl").exists())
            self.assertTrue((dl / "Gorseller" / "foto.png").exists())

            with self.assertRaises(ValueError):
                organize_folder_safe(target_folder=dl / ".." / "WindowsSystem", allowed_roots=[dl])

    def test_clipboard_history_filters_sensitive_secrets(self):
        hist = SmartClipboardHistory(maxlen=20, filter_sensitive=True)
        self.assertTrue(hist.record("https://github.com/fgud2383/Vorion"))
        self.assertTrue(hist.record("Normal not metni"))
        # API key ve parola benzeri metinler filtrelenmeli
        self.assertFalse(hist.record("AIzaSyD1234567890abcdefghijklmnopqrs12345"))
        self.assertFalse(hist.record("password=SuperSecret123"))
        self.assertTrue(looks_sensitive("ghp_1234567890abcdefghijklmnop"))
        self.assertEqual(hist.find_latest(kind="url"), "https://github.com/fgud2383/Vorion")
        self.assertEqual(len(hist.list_items()), 2)

    def test_themes_and_voice_profiles_loaded(self):
        themes = list_themes()
        self.assertIn("obsidian_amber", themes)
        self.assertIn("cyberpunk_neon", themes)
        self.assertIn("retro_terminal", themes)
        self.assertIn("technical", PERSONALITY_PROFILES)
        self.assertIn("witty", PERSONALITY_PROFILES)
        self.assertIn("concise", PERSONALITY_PROFILES)

    def test_static_security_scan_no_hardcoded_secrets_or_rce(self):
        repo_root = Path(".")
        secret_re = re.compile(r"AIzaSy[0-9A-Za-z\-_]{30,}|ghp_[0-9A-Za-z]{30,}")
        scan_files = (
            list(repo_root.glob("*.py"))
            + list((repo_root / "core").glob("*.py"))
            + list((repo_root / "actions").glob("*.py"))
            + [repo_root / "mobile_ui" / "index.html"]
            + list((repo_root / "android_app").rglob("*.java"))
        )
        for f in scan_files:
            if not f.exists():
                continue
            txt = f.read_text(encoding="utf-8", errors="replace")
            self.assertIsNone(secret_re.search(txt), f"Açık API anahtarı tespit edildi: {f}")

        # Bulut komut dağıtıcısında AST düzeyinde asla shell=True / os.system çağrısı olmamalı
        import ast
        disp_tree = ast.parse((repo_root / "core" / "command_dispatcher.py").read_text(encoding="utf-8"))
        for node in ast.walk(disp_tree):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        self.fail("core/command_dispatcher.py içinde yasaklı shell=True çağrısı tespit edildi!")
                if isinstance(node.func, ast.Attribute) and node.func.attr == "system":
                    self.fail("core/command_dispatcher.py içinde yasaklı os.system çağrısı tespit edildi!")

        # Android WebView sertleştirme doğrulaması
        ma_txt = (repo_root / "android_app" / "app" / "src" / "main" / "java" / "com" / "vorionrobotics" / "vorion" / "MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("setAllowFileAccess(false)", ma_txt)
        self.assertIn("setAllowUniversalAccessFromFileURLs(false)", ma_txt)
        manifest_txt = (repo_root / "android_app" / "app" / "src" / "main" / "AndroidManifest.xml").read_text(encoding="utf-8")
        self.assertIn('android:networkSecurityConfig="@xml/network_security_config"', manifest_txt)

        # .gitignore hassas dosya koruması
        gi_txt = (repo_root / ".gitignore").read_text(encoding="utf-8")
        for req_entry in ("config/api_keys.json", ".env", "security_audit.log", "memory/used_nonces.json"):
            self.assertIn(req_entry, gi_txt)


if __name__ == "__main__":
    unittest.main()
