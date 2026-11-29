import unittest
import wave
from pathlib import Path
from unittest.mock import MagicMock

from core.offline_commands import parse_duration_seconds, parse_timer_command, try_offline_command
from tool_defs import TOOL_DECLARATIONS


class TestTimerAndTypography(unittest.TestCase):
    def test_parse_duration_seconds(self):
        self.assertEqual(parse_duration_seconds("2dk lık zamanlayıcı kur"), 120)
        self.assertEqual(parse_duration_seconds("2 da kikalık zamanlayıcı çok"), 120)
        self.assertEqual(parse_duration_seconds("30 saniye geri sayım"), 30)
        self.assertEqual(parse_duration_seconds("45 sn"), 45)
        self.assertEqual(parse_duration_seconds("1 saat 15 dakika"), 4500)
        self.assertEqual(parse_duration_seconds("1 buçuk dakika"), 90)
        self.assertEqual(parse_duration_seconds("yarım saat"), 1800)
        self.assertEqual(parse_duration_seconds("beş dakikalık zamanlayıcı"), 300)

    def test_parse_timer_command_positive(self):
        self.assertEqual(parse_timer_command("2dk lık zamanlayıcı kur"), ("start", 120, ""))
        self.assertEqual(parse_timer_command("2 da kikalık zamanlayıcı çok."), ("start", 120, ""))
        self.assertEqual(parse_timer_command("2 Dakikalık Zamanlayıcı"), ("start", 120, ""))
        self.assertEqual(parse_timer_command("30 saniye say"), ("start", 30, ""))
        self.assertEqual(parse_timer_command("25 dk pomodoro başlat"), ("start", 1500, "Pomodoro"))
        self.assertEqual(parse_timer_command("zamanlayıcıyı durdur"), ("stop", 0, ""))
        self.assertEqual(parse_timer_command("kronometre başlat"), ("stopwatch", 0, ""))

    def test_parse_timer_command_does_not_steal_reminders(self):
        self.assertIsNone(parse_timer_command("Yarın sabah 9'da dişçiyi hatırlat"))
        self.assertIsNone(parse_timer_command("5 dakika sonra su içmeyi hatırlat"))
        self.assertIsNone(parse_timer_command("Bugün hava nasıl?"))

    def test_offline_command_routes_to_timer_fn(self):
        mock_timer = MagicMock(return_value="VORION zamanlayıcısı 2 dakika olarak başlatıldı.")
        res = try_offline_command("2dk lık zamanlayıcı kur", timer_fn=mock_timer)
        self.assertIn("2 dakika", res)
        mock_timer.assert_called_once_with(duration_seconds=120, label="", action="start")

    def test_set_timer_tool_declared(self):
        names = {t["name"] for t in TOOL_DECLARATIONS}
        self.assertIn("set_timer", names)

    def test_timer_alarm_wav_exists_and_valid(self):
        wav_path = Path("SFX/TimerAlarm.wav")
        self.assertTrue(wav_path.exists(), "SFX/TimerAlarm.wav eksik")
        with wave.open(str(wav_path), "rb") as wf:
            self.assertEqual(wf.getnchannels(), 1)
            self.assertEqual(wf.getframerate(), 44100)
            self.assertGreater(wf.getnframes(), 44100)

    def test_ui_typography_replaces_grift(self):
        import ui
        self.assertNotIn("Grift", ui.FONT_BODY_FAMILY)
        self.assertNotIn("Grift", ui.FONT_DISPLAY_FAMILY)
        self.assertEqual(ui.font_body(7)[1], 9)
        self.assertEqual(ui.font_body(8)[1], 9)
        self.assertEqual(ui.font_body(11)[1], 11)
        self.assertEqual(ui.font_body_bold(8)[1], 9)
        self.assertEqual(ui.VorionUI._format_duration_tr(120), "2 dakika")
        self.assertEqual(ui.VorionUI._format_duration_tr(30), "30 saniye")
        self.assertEqual(ui.VorionUI._format_duration_tr(3665), "1 saat 1 dakika 5 saniye")


if __name__ == "__main__":
    unittest.main()
