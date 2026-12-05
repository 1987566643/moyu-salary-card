"""Real-time salary calculation engine."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from core.config import AppConfig


class WorkStatus(str, Enum):
    """Current workday earning state."""

    WORKING = "working"
    LUNCH = "lunch"
    BEFORE_WORK = "before_work"
    AFTER_WORK = "after_work"
    REST_DAY = "rest_day"
    DEMO = "demo"


@dataclass(frozen=True)
class SalarySnapshot:
    """Immutable salary calculation result for a given timestamp."""

    status: WorkStatus
    earned_today: float
    daily_salary: float
    hourly_salary: float
    per_second_salary: float
    work_days: float
    effective_work_seconds: int
    elapsed_work_seconds: int
    progress: float
    is_ticking: bool


def parse_hhmm(value: str) -> int:
    """Convert 'HH:MM' into seconds since midnight."""
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid HH:MM string: {value!r}")
    hour = int(parts[0])
    minute = int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Time out of range: {value!r}")
    return hour * 3600 + minute * 60


def _active_weekdays_for_mode(work_week_mode: str) -> set[int]:
    if work_week_mode == "mon_sat":
        return {0, 1, 2, 3, 4, 5}
    if work_week_mode == "every_day":
        return {0, 1, 2, 3, 4, 5, 6}
    return {0, 1, 2, 3, 4}


class SalaryCalculator:
    """Computes daily, hourly, per-second, and real-time earned salary."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config.normalized()
        self._work_start_sec = parse_hhmm(self.config.work_start)
        self._work_end_sec = parse_hhmm(self.config.work_end)
        self._lunch_start_sec, self._lunch_end_sec = self._resolve_lunch_window()
        self._effective_work_seconds = self._compute_effective_work_seconds()

    def _resolve_lunch_window(self) -> tuple[int, int]:
        if not self.config.lunch_enabled or self._work_end_sec <= self._work_start_sec:
            return (0, 0)
        raw_start = parse_hhmm(self.config.lunch_start)
        raw_end = parse_hhmm(self.config.lunch_end)
        clamped_start = max(self._work_start_sec, raw_start)
        clamped_end = min(self._work_end_sec, raw_end)
        if clamped_end <= clamped_start:
            return (0, 0)
        return (clamped_start, clamped_end)

    def _compute_effective_work_seconds(self) -> int:
        if self._work_end_sec <= self._work_start_sec:
            return 0
        total = self._work_end_sec - self._work_start_sec
        lunch_len = self._lunch_end_sec - self._lunch_start_sec
        return max(0, total - lunch_len)

    def get_work_days(self, now: datetime) -> float:
        """Return effective monthly pay days for rate calculation."""
        if self.config.work_days_mode == "calendar_weekdays":
            active = _active_weekdays_for_mode(self.config.work_week_mode)
            _, days_in_month = calendar.monthrange(now.year, now.month)
            count = sum(
                1
                for day in range(1, days_in_month + 1)
                if datetime(now.year, now.month, day).weekday() in active
            )
            return float(max(1, count))
        return max(1.0, self.config.fixed_work_days)

    def is_workday(self, now: datetime) -> bool:
        """Return whether the given date is a scheduled workday."""
        return now.weekday() in _active_weekdays_for_mode(self.config.work_week_mode)

    def _compute_rates(self, now: datetime) -> tuple[float, float, float, float]:
        work_days = self.get_work_days(now)
        daily_salary = self.config.monthly_salary / work_days
        if self._effective_work_seconds <= 0:
            return (work_days, daily_salary, 0.0, 0.0)
        per_second = daily_salary / self._effective_work_seconds
        hourly = per_second * 3600.0
        return (work_days, daily_salary, hourly, per_second)

    def calculate(self, now: datetime) -> SalarySnapshot:
        """Calculate real-time earned salary and progress for timestamp `now`."""
        work_days, daily_salary, hourly_salary, per_second = self._compute_rates(now)

        if self._effective_work_seconds <= 0:
            return SalarySnapshot(
                status=WorkStatus.BEFORE_WORK,
                earned_today=0.0,
                daily_salary=daily_salary,
                hourly_salary=0.0,
                per_second_salary=0.0,
                work_days=work_days,
                effective_work_seconds=0,
                elapsed_work_seconds=0,
                progress=0.0,
                is_ticking=False,
            )

        if not self.is_workday(now):
            return SalarySnapshot(
                status=WorkStatus.REST_DAY,
                earned_today=0.0,
                daily_salary=daily_salary,
                hourly_salary=hourly_salary,
                per_second_salary=per_second,
                work_days=work_days,
                effective_work_seconds=self._effective_work_seconds,
                elapsed_work_seconds=0,
                progress=0.0,
                is_ticking=False,
            )

        t_sec = now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1_000_000.0
        lunch_len = self._lunch_end_sec - self._lunch_start_sec
        has_lunch = lunch_len > 0

        if t_sec < self._work_start_sec:
            return SalarySnapshot(
                status=WorkStatus.BEFORE_WORK,
                earned_today=0.0,
                daily_salary=daily_salary,
                hourly_salary=hourly_salary,
                per_second_salary=per_second,
                work_days=work_days,
                effective_work_seconds=self._effective_work_seconds,
                elapsed_work_seconds=0,
                progress=0.0,
                is_ticking=False,
            )

        if t_sec >= self._work_end_sec:
            return SalarySnapshot(
                status=WorkStatus.AFTER_WORK,
                earned_today=daily_salary,
                daily_salary=daily_salary,
                hourly_salary=hourly_salary,
                per_second_salary=per_second,
                work_days=work_days,
                effective_work_seconds=self._effective_work_seconds,
                elapsed_work_seconds=self._effective_work_seconds,
                progress=1.0,
                is_ticking=False,
            )

        if has_lunch and self._lunch_start_sec <= t_sec < self._lunch_end_sec:
            elapsed = self._lunch_start_sec - self._work_start_sec
            earned = per_second * elapsed
            progress = min(1.0, max(0.0, elapsed / self._effective_work_seconds))
            return SalarySnapshot(
                status=WorkStatus.LUNCH,
                earned_today=earned,
                daily_salary=daily_salary,
                hourly_salary=hourly_salary,
                per_second_salary=per_second,
                work_days=work_days,
                effective_work_seconds=self._effective_work_seconds,
                elapsed_work_seconds=elapsed,
                progress=progress,
                is_ticking=False,
            )

        elapsed_float = t_sec - self._work_start_sec
        if has_lunch and t_sec >= self._lunch_end_sec:
            elapsed_float -= lunch_len
        elapsed_float = max(0.0, min(float(self._effective_work_seconds), elapsed_float))
        earned = per_second * elapsed_float
        progress = min(1.0, max(0.0, elapsed_float / self._effective_work_seconds))

        return SalarySnapshot(
            status=WorkStatus.WORKING,
            earned_today=earned,
            daily_salary=daily_salary,
            hourly_salary=hourly_salary,
            per_second_salary=per_second,
            work_days=work_days,
            effective_work_seconds=self._effective_work_seconds,
            elapsed_work_seconds=int(elapsed_float),
            progress=progress,
            is_ticking=True,
        )

    def calculate_demo(self, elapsed_demo_seconds: float, now: datetime) -> SalarySnapshot:
        """Return a live-ticking preview snapshot regardless of current wall-clock hour."""
        work_days, daily_salary, hourly_salary, per_second = self._compute_rates(now)
        if self._effective_work_seconds <= 0:
            return SalarySnapshot(
                status=WorkStatus.DEMO,
                earned_today=0.0,
                daily_salary=daily_salary,
                hourly_salary=0.0,
                per_second_salary=0.0,
                work_days=work_days,
                effective_work_seconds=0,
                elapsed_work_seconds=0,
                progress=0.0,
                is_ticking=False,
            )

        base = float(int(self._effective_work_seconds * 0.35))
        elapsed_float = (base + max(0.0, float(elapsed_demo_seconds))) % self._effective_work_seconds
        earned = per_second * elapsed_float
        progress = min(1.0, max(0.0, elapsed_float / self._effective_work_seconds))
        return SalarySnapshot(
            status=WorkStatus.DEMO,
            earned_today=earned,
            daily_salary=daily_salary,
            hourly_salary=hourly_salary,
            per_second_salary=per_second,
            work_days=work_days,
            effective_work_seconds=self._effective_work_seconds,
            elapsed_work_seconds=int(elapsed_float),
            progress=progress,
            is_ticking=True,
        )
