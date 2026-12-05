"""Tests for CoinBagWidget physics and lifecycle."""

import unittest

from PySide6.QtWidgets import QApplication

from ui.coin_bag import CoinBagWidget

_APP = QApplication.instance() or QApplication([])


class CoinBagTests(unittest.TestCase):
    def test_coin_drop_impacts_and_settles(self) -> None:
        bag = CoinBagWidget()
        bag.trigger_coin_drop("+¥0.03", count=1)
        self.assertEqual(len(bag._coins), 1)
        self.assertTrue(bag.is_animating)

        saw_sparkles = False
        saw_squash = False
        for _ in range(120):
            still_running = bag.advance(0.016)
            if bag._sparkles:
                saw_sparkles = True
            if bag._scale_x > 1.03:
                saw_squash = True
            if not still_running:
                break

        self.assertTrue(saw_sparkles)
        self.assertTrue(saw_squash)
        self.assertFalse(bag.advance(0.016))
        self.assertEqual(len(bag._coins), 0)
        self.assertEqual(len(bag._sparkles), 0)
        self.assertEqual(len(bag._toasts), 0)
        self.assertEqual(bag._scale_x, 1.0)
        self.assertEqual(bag._scale_y, 1.0)
        bag.clear_animations()

    def test_poke_burst_spawns_three_coins_and_squishes(self) -> None:
        bag = CoinBagWidget()
        bag.trigger_poke_burst()
        self.assertEqual(len(bag._coins), 3)
        self.assertLess(bag._vel_y, 0.0)
        self.assertGreater(bag._vel_x, 0.0)
        bag.clear_animations()


if __name__ == "__main__":
    unittest.main()
