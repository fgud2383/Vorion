import ast
import unittest
from pathlib import Path
from unittest.mock import patch


class TestVorionV250Desktop(unittest.TestCase):
    def test_ui_py_valid_syntax_and_v250_symbols(self):
        src = Path("ui.py").read_text(encoding="utf-8")
        ast.parse(src)
        for token in (
            "DESKTOP_THEMES",
            "_zen_stage",
            "_open_plus_popover",
            "_render_zen_url_card",
            "_toggle_view_mode",
            "_set_desktop_theme",
            "show_update_banner",
            "show_morning_brief",
            "_open_qr_pairing_modal",
            "_open_pc_agent_dialog",
            "_toggle_live_screen_guide",
            "_open_mcp_dialog",
            "_open_rag_dialog",
            "_toggle_study_focus_mode",
            "verify_desktop_pin",
        ):
            self.assertIn(token, src)

    def test_desktop_ui_smoke_zen_themes_widgets_and_url_card(self):
        import ui
        try:
            with patch.object(ui, "save_app_config", side_effect=lambda d: d):
                app = ui.VorionUI()
        except Exception as exc:
            self.skipTest(f"Tkinter display not available: {exc}")

        try:
            app.root.update()
            # Varsayılan görünüm Zen olmalı (config override yoksa)
            self.assertTrue(hasattr(app, "_zen_stage"))
            self.assertTrue(hasattr(app, "_cmd_grid"))

            # 4 temanın hepsine hatasız geçiş
            with patch.object(ui, "save_app_config", side_effect=lambda d: d):
                for tid in ("amoled", "light", "sepia", "dark-gold"):
                    app._set_desktop_theme(tid)
                    app.root.update()

                # Zen <-> Komuta geçişi
                app._toggle_view_mode()
                app.root.update()
                app._toggle_view_mode()
                app.root.update()

                # Widget sıralama ve sıfırlama
                orig = list(app._left_widget_order)
                app._move_left_widget("time", 1)
                self.assertEqual(app._left_widget_order[1], "time")
                app._reset_left_widgets()
                self.assertEqual(app._left_widget_order, orig)

                # Ders & Notlar Tam Ekran Sunum/Odak modu
                app._switch_nav("study")
                app._toggle_study_focus_mode()
                self.assertTrue(app._study_focus_mode)
                app._toggle_study_focus_mode()
                self.assertFalse(app._study_focus_mode)

            # URL Önizleme kartı ve çift sohbet akışı (write_log)
            app._render_zen_url_card({"kind": "web", "url": "https://example.com/makale", "video_id": ""})
            app._append_zen_message("VORION: **Başlık** test yanıtı `kod` içeren uzun açıklama metni.", "ai")
            app.root.update()
            zen_txt = app._zen_chat_text.get("1.0", "end")
            self.assertIn("Başlık", zen_txt)

            # PIN doğrulama hash testi
            h = app._hash_desktop_pin("1234", "somesalt")
            self.assertEqual(len(h), 64)
            with patch.object(ui, "get_app_config_value", side_effect=lambda k, d="": h if k == "desktop_pin_hash" else ("somesalt" if k == "desktop_pin_salt" else d)):
                self.assertTrue(app.verify_desktop_pin("1234"))
                self.assertFalse(app.verify_desktop_pin("9999"))
        finally:
            try:
                app.root.destroy()
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main()
