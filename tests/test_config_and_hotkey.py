"""Tests for core.config and core.hotkey."""

from pathlib import Path
import tempfile
import unittest

from core.config import VALID_THEMES, AppConfig, load_config, save_config
from core.hotkey import MOD_ALT, MOD_CONTROL, MOD_NOREPEAT, MOD_SHIFT, canonicalize_hotkey, parse_hotkey


class ConfigTests(unittest.TestCase):
    def test_save_and_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            original = AppConfig(
                monthly_salary=18500.5,
                work_days_mode="calendar_weekdays",
                fixed_work_days=21.75,
                work_week_mode="mon_sat",
                work_start="09:30",
                work_end="18:30",
                lunch_enabled=False,
                currency_symbol="$",
                decimals=4,
                theme="stealth",
                always_on_top=False,
                opacity=0.72,
                boss_key="Ctrl+Alt+H",
                coin_animation=False,
                rolling_digits=False,
                sound_enabled=True,
                refresh_interval_ms=200,
                auto_start=True,
                window_x=120,
                window_y=340,
            )
            save_config(original, path)
            loaded = load_config(path)
            self.assertEqual(loaded, original)

    def test_five_themes_valid_and_removed_fallback(self) -> None:
        self.assertEqual(
            VALID_THEMES,
            ("playful", "pet", "cyber", "muyu", "stealth"),
        )
        for key in VALID_THEMES:
            cfg = AppConfig(theme=key).normalized()
            self.assertEqual(cfg.theme, key)
        for removed in ("dark", "jar", "pixel"):
            self.assertEqual(AppConfig(theme=removed).normalized().theme, "playful")

    def test_corrupt_json_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{broken json", encoding="utf-8")
            loaded = load_config(path)
            self.assertEqual(loaded, AppConfig())

    def test_clamping_and_unknown_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                '{"opacity": 0.05, "decimals": 9, "monthly_salary": -50, '
                '"theme": "neon", "refresh_interval_ms": 50, "unknown_field": 123}',
                encoding="utf-8",
            )
            loaded = load_config(path)
            self.assertEqual(loaded.opacity, 0.25)
            self.assertEqual(loaded.decimals, 4)
            self.assertEqual(AppConfig().decimals, 4)
            self.assertEqual(loaded.monthly_salary, 0.0)
            self.assertEqual(loaded.theme, "playful")
            self.assertEqual(loaded.refresh_interval_ms, 100)
            self.assertEqual(AppConfig(refresh_interval_ms=2500).normalized().refresh_interval_ms, 1000)


class HotkeyParserTests(unittest.TestCase):
    def test_valid_hotkeys(self) -> None:
        mods, vk = parse_hotkey("Alt+Q")
        self.assertEqual(mods, MOD_ALT | MOD_NOREPEAT)
        self.assertEqual(vk, ord("Q"))

        mods2, vk2 = parse_hotkey("ctrl + shift + f12")
        self.assertEqual(mods2, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT)
        self.assertEqual(vk2, 0x7B)
        self.assertEqual(canonicalize_hotkey("ctrl+alt+h"), "Ctrl+Alt+H")

        mods3, vk3 = parse_hotkey("F9")
        self.assertEqual(mods3, MOD_NOREPEAT)
        self.assertEqual(vk3, 0x78)

    def test_invalid_hotkeys_rejected(self) -> None:
        for bad in ("", "Ctrl+Alt", "Q", "Alt+Q+W", "Alt+UnknownKey"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_hotkey(bad)


if __name__ == "__main__":
    unittest.main()
