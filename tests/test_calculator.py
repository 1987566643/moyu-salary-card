"""Tests for core.calculator."""

from datetime import datetime
import unittest

from core.calculator import SalaryCalculator, WorkStatus
from core.config import AppConfig


class SalaryCalculatorTests(unittest.TestCase):
    def setUp(self) -> None:
        # 12,000 / 20 fixed days = 600/day; 09:00-18:00 minus 12:00-13:30 => 7.5h = 27000s
        self.cfg = AppConfig(
            monthly_salary=12000.0,
            work_days_mode="fixed",
            fixed_work_days=20.0,
            work_week_mode="mon_fri",
            work_start="09:00",
            work_end="18:00",
            lunch_enabled=True,
            lunch_start="12:00",
            lunch_end="13:30",
        )
        self.calc = SalaryCalculator(self.cfg)

    def test_before_work(self) -> None:
        snap = self.calc.calculate(datetime(2026, 12, 4, 8, 30, 0))  # Friday
        self.assertEqual(snap.status, WorkStatus.BEFORE_WORK)
        self.assertEqual(snap.earned_today, 0.0)
        self.assertEqual(snap.progress, 0.0)
        self.assertFalse(snap.is_ticking)

    def test_morning_working(self) -> None:
        # 10:30 = 1.5h elapsed out of 7.5h => 20% of 600 = 120.0
        snap = self.calc.calculate(datetime(2026, 12, 4, 10, 30, 0))
        self.assertEqual(snap.status, WorkStatus.WORKING)
        self.assertAlmostEqual(snap.earned_today, 120.0, places=6)
        self.assertAlmostEqual(snap.progress, 0.2, places=6)
        self.assertTrue(snap.is_ticking)

    def test_lunch_break_frozen(self) -> None:
        # 12:00-13:30 is lunch; 09:00-12:00 = 3h => 40% of 600 = 240.0
        snap1 = self.calc.calculate(datetime(2026, 12, 4, 12, 0, 0))
        snap2 = self.calc.calculate(datetime(2026, 12, 4, 13, 15, 0))
        self.assertEqual(snap1.status, WorkStatus.LUNCH)
        self.assertEqual(snap2.status, WorkStatus.LUNCH)
        self.assertAlmostEqual(snap1.earned_today, 240.0, places=6)
        self.assertAlmostEqual(snap2.earned_today, 240.0, places=6)
        self.assertFalse(snap1.is_ticking)

    def test_afternoon_working(self) -> None:
        # 15:00 = 3h morning + 1.5h afternoon = 4.5h / 7.5h = 60% of 600 = 360.0
        snap = self.calc.calculate(datetime(2026, 12, 4, 15, 0, 0))
        self.assertEqual(snap.status, WorkStatus.WORKING)
        self.assertAlmostEqual(snap.earned_today, 360.0, places=6)
        self.assertAlmostEqual(snap.progress, 0.6, places=6)
        self.assertTrue(snap.is_ticking)

    def test_after_work_capped(self) -> None:
        snap = self.calc.calculate(datetime(2026, 12, 4, 21, 0, 0))
        self.assertEqual(snap.status, WorkStatus.AFTER_WORK)
        self.assertAlmostEqual(snap.earned_today, 600.0, places=6)
        self.assertEqual(snap.progress, 1.0)
        self.assertFalse(snap.is_ticking)

    def test_work_week_modes(self) -> None:
        saturday = datetime(2026, 12, 5, 10, 0, 0)  # Saturday
        sunday = datetime(2026, 12, 6, 10, 0, 0)  # Sunday

        self.assertEqual(self.calc.calculate(saturday).status, WorkStatus.REST_DAY)
        self.assertEqual(self.calc.calculate(sunday).status, WorkStatus.REST_DAY)

        mon_sat_calc = SalaryCalculator(
            AppConfig(work_week_mode="mon_sat", monthly_salary=12000.0)
        )
        self.assertEqual(mon_sat_calc.calculate(saturday).status, WorkStatus.WORKING)
        self.assertEqual(mon_sat_calc.calculate(sunday).status, WorkStatus.REST_DAY)

        every_day_calc = SalaryCalculator(
            AppConfig(work_week_mode="every_day", monthly_salary=12000.0)
        )
        self.assertEqual(every_day_calc.calculate(sunday).status, WorkStatus.WORKING)

    def test_calendar_weekdays_dec_2026(self) -> None:
        # Dec 2026 has 31 days starting Tuesday -> 23 Mon-Fri weekdays
        cfg = AppConfig(
            monthly_salary=23000.0,
            work_days_mode="calendar_weekdays",
            work_week_mode="mon_fri",
        )
        calc = SalaryCalculator(cfg)
        snap = calc.calculate(datetime(2026, 12, 4, 18, 0, 0))
        self.assertEqual(snap.work_days, 23.0)
        self.assertAlmostEqual(snap.daily_salary, 1000.0, places=6)

    def test_lunch_disabled_and_outside_window(self) -> None:
        no_lunch = SalaryCalculator(
            AppConfig(
                monthly_salary=9000.0,
                fixed_work_days=20.0,
                work_start="09:00",
                work_end="18:00",
                lunch_enabled=False,
            )
        )
        # 9 hours total; 13:30 = 4.5h => 50% of 450 = 225.0
        snap = no_lunch.calculate(datetime(2026, 12, 4, 13, 30, 0))
        self.assertEqual(snap.status, WorkStatus.WORKING)
        self.assertAlmostEqual(snap.earned_today, 225.0, places=6)

        # Lunch completely outside work shift is ignored
        outside_lunch = SalaryCalculator(
            AppConfig(
                monthly_salary=9000.0,
                fixed_work_days=20.0,
                work_start="09:00",
                work_end="18:00",
                lunch_enabled=True,
                lunch_start="19:00",
                lunch_end="20:00",
            )
        )
        self.assertEqual(outside_lunch.calculate(datetime(2026, 12, 4, 13, 30, 0)).earned_today, 225.0)

    def test_invalid_shift_guard(self) -> None:
        bad = SalaryCalculator(AppConfig(work_start="18:00", work_end="09:00"))
        snap = bad.calculate(datetime(2026, 12, 4, 10, 0, 0))
        self.assertEqual(snap.effective_work_seconds, 0)
        self.assertEqual(snap.per_second_salary, 0.0)
        self.assertEqual(snap.earned_today, 0.0)

    def test_demo_mode_ticking(self) -> None:
        now = datetime(2026, 12, 6, 23, 0, 0)  # Sunday night
        s0 = self.calc.calculate_demo(0.0, now)
        s_sub = self.calc.calculate_demo(0.2, now)
        s1 = self.calc.calculate_demo(1.0, now)
        self.assertEqual(s0.status, WorkStatus.DEMO)
        self.assertTrue(s0.is_ticking)
        self.assertAlmostEqual(s1.earned_today - s0.earned_today, s0.per_second_salary, places=6)
        self.assertAlmostEqual(
            s_sub.earned_today - s0.earned_today, s0.per_second_salary * 0.2, places=6
        )

    def test_sub_second_precision(self) -> None:
        s_base = self.calc.calculate(datetime(2026, 12, 4, 10, 30, 0, 0))
        s_half = self.calc.calculate(datetime(2026, 12, 4, 10, 30, 0, 500_000))
        self.assertAlmostEqual(
            s_half.earned_today - s_base.earned_today, s_base.per_second_salary * 0.5, places=6
        )


if __name__ == "__main__":
    unittest.main()
