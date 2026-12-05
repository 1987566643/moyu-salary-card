"""Tests for SalaryStageWidget, RollingAmountWidget, SoundPlayer, and card interval."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from core.calculator import WorkStatus
from core.config import AppConfig
from core.sound import SoundPlayer
from ui.rolling_amount import RollingAmountWidget
from ui.salary_card import SalaryCard
from ui.stages import SalaryStageWidget

_APP = QApplication.instance() or QApplication([])


class StageWidgetTests(unittest.TestCase):
    def test_all_four_styles_tick_poke_and_settle(self) -> None:
        styles = ("bag_playful", "pet", "cyber", "muyu")
        stage = SalaryStageWidget()
        for style in styles:
            with self.subTest(style=style):
                stage.set_style(style)
                stage.set_progress(0.6)
                stage.trigger_tick("+¥0.03", count=1)
                expected_kind = "muyu" if style == "muyu" else "coin"
                self.assertEqual(stage.trigger_poke(), expected_kind)
                self.assertTrue(stage.is_animating)

                for _ in range(180):
                    if not stage.advance(0.016):
                        break
                self.assertFalse(stage.advance(0.016))
                stage.clear_animations()

    def test_muyu_knocks_directly_with_zero_falling_coins(self) -> None:
        stage = SalaryStageWidget()
        stage.set_style("muyu")
        stage.trigger_tick("+¥0.03", count=1)
        self.assertEqual(len(stage._coins), 0)
        self.assertGreater(stage._mallet_anim, 0.0)
        self.assertGreater(stage._ripple, 0.0)
        self.assertTrue(any(t.text == "+¥0.03" for t in stage._toasts))

        stage.trigger_poke()
        first_quip = stage._toasts[-1].text
        stage.trigger_poke()
        second_quip = stage._toasts[-1].text
        self.assertEqual(len(stage._coins), 0)
        self.assertNotEqual(first_quip, second_quip)
        stage.clear_animations()

    def test_pet_status_updates(self) -> None:
        stage = SalaryStageWidget()
        stage.set_style("pet")
        for status in (
            WorkStatus.WORKING,
            WorkStatus.LUNCH,
            WorkStatus.AFTER_WORK,
            WorkStatus.REST_DAY,
            WorkStatus.BEFORE_WORK,
        ):
            stage.set_status(status)
            stage.repaint()
        stage.clear_animations()


class CardRefreshIntervalTests(unittest.TestCase):
    def test_all_themes_including_muyu_respect_configurable_interval(self) -> None:
        cfg = AppConfig(theme="playful", refresh_interval_ms=200)
        card = SalaryCard(cfg)
        self.assertEqual(card.effective_refresh_interval_ms(), 200)

        for key in ("playful", "pet", "cyber", "muyu", "stealth"):
            card.apply_theme(key)
            self.assertEqual(card.effective_refresh_interval_ms(), 200)

        card.apply_theme("muyu")
        card.set_refresh_interval_ms(500)
        self.assertEqual(card.effective_refresh_interval_ms(), 500)
        card.close()

    def test_muyu_knock_updates_amount_and_paints_cleanly(self) -> None:
        cfg = AppConfig(theme="muyu", monthly_salary=18000.0)
        card = SalaryCard(cfg)
        self.assertEqual(cfg.decimals, 4)
        self.assertEqual(len(card._amount_widget.text.split(".")[1]), 4)

        self.assertEqual(card._stage.trigger_poke(), "muyu")
        card.refresh_amount_for_knock()
        self.assertEqual(len(card._amount_widget.text.split(".")[1]), 4)

        for mallet_pos in (0.75, 0.0):
            card._stage._mallet_anim = mallet_pos
            card._stage.repaint()
        card.close()


class RollingAmountTests(unittest.TestCase):
    def test_rolling_digits_advance_and_settle(self) -> None:
        widget = RollingAmountWidget()
        widget.set_text("241.38", animate=False)
        widget.set_text("241.41", animate=True)
        self.assertTrue(widget.is_animating)
        for _ in range(60):
            if not widget.advance(0.016):
                break
        self.assertFalse(widget.advance(0.016))
        widget.snap()


class SoundPlayerTests(unittest.TestCase):
    def test_synthesized_wav_headers_valid(self) -> None:
        player = SoundPlayer()
        for data in (player.coin_wav, player.muyu_wav):
            self.assertGreater(len(data), 100)
            self.assertEqual(data[:4], b"RIFF")
            self.assertEqual(data[8:12], b"WAVE")

    def test_play_uses_filename_async_never_memory_async(self) -> None:
        if sys.platform != "win32":
            self.skipTest("winsound is Windows-only")
        import winsound

        with tempfile.TemporaryDirectory() as tmp:
            player = SoundPlayer(cache_dir=Path(tmp))
            with patch("core.sound.winsound.PlaySound") as mock_play:
                player.play_coin()
                player.play_muyu()

            self.assertEqual(mock_play.call_count, 2)
            for call in mock_play.call_args_list:
                wav_arg, flags = call.args
                self.assertTrue(Path(wav_arg).is_file())
                self.assertTrue(wav_arg.endswith(".wav"))
                self.assertTrue(flags & winsound.SND_FILENAME)
                self.assertTrue(flags & winsound.SND_ASYNC)
                self.assertTrue(flags & winsound.SND_NODEFAULT)
                self.assertFalse(flags & winsound.SND_MEMORY)


if __name__ == "__main__":
    unittest.main()
