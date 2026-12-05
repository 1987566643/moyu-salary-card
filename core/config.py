"""Application configuration persistence and validation."""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path

VALID_WORK_DAYS_MODES = ("fixed", "calendar_weekdays")
VALID_WORK_WEEK_MODES = ("mon_fri", "mon_sat", "every_day")
VALID_THEMES = ("playful", "pet", "cyber", "muyu", "stealth")
VALID_DECIMALS = (2, 3, 4)

_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _normalize_hhmm(value: object, default: str) -> str:
    if isinstance(value, str):
        text = value.strip()
        if _HHMM_RE.match(text):
            return text
    return default


def _clamp_float(value: object, default: float, min_val: float, max_val: float) -> float:
    try:
        num = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    if num != num:  # NaN check
        return default
    return max(min_val, min(max_val, num))


def _clamp_int(value: object, default: int, min_val: int, max_val: int) -> int:
    try:
        num = int(round(float(value)))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return max(min_val, min(max_val, num))


def _clamp_int_choice(value: object, default: int, allowed: tuple[int, ...]) -> int:
    try:
        num = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default
    return num if num in allowed else default


def _optional_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


@dataclass
class AppConfig:
    """User configuration for salary calculation, appearance, and hotkeys."""

    monthly_salary: float = 12000.0
    work_days_mode: str = "fixed"
    fixed_work_days: float = 21.75
    work_week_mode: str = "mon_fri"
    work_start: str = "09:00"
    work_end: str = "18:00"
    lunch_enabled: bool = True
    lunch_start: str = "12:00"
    lunch_end: str = "13:30"
    currency_symbol: str = "¥"
    decimals: int = 4
    theme: str = "playful"
    always_on_top: bool = True
    opacity: float = 0.94
    boss_key: str = "Alt+Q"
    coin_animation: bool = True
    rolling_digits: bool = True
    sound_enabled: bool = False
    refresh_interval_ms: int = 1000
    auto_start: bool = False
    window_x: int | None = None
    window_y: int | None = None

    def normalized(self) -> AppConfig:
        """Return a copy with all fields clamped and validated."""
        currency = str(self.currency_symbol).strip() if self.currency_symbol is not None else "¥"
        if not currency:
            currency = "¥"
        currency = currency[:6]

        boss_key = str(self.boss_key).strip() if self.boss_key is not None else "Alt+Q"
        if not boss_key:
            boss_key = "Alt+Q"

        return AppConfig(
            monthly_salary=_clamp_float(self.monthly_salary, 12000.0, 0.0, 100_000_000.0),
            work_days_mode=(
                self.work_days_mode if self.work_days_mode in VALID_WORK_DAYS_MODES else "fixed"
            ),
            fixed_work_days=_clamp_float(self.fixed_work_days, 21.75, 1.0, 31.0),
            work_week_mode=(
                self.work_week_mode if self.work_week_mode in VALID_WORK_WEEK_MODES else "mon_fri"
            ),
            work_start=_normalize_hhmm(self.work_start, "09:00"),
            work_end=_normalize_hhmm(self.work_end, "18:00"),
            lunch_enabled=bool(self.lunch_enabled),
            lunch_start=_normalize_hhmm(self.lunch_start, "12:00"),
            lunch_end=_normalize_hhmm(self.lunch_end, "13:30"),
            currency_symbol=currency,
            decimals=_clamp_int_choice(self.decimals, 4, VALID_DECIMALS),
            theme=self.theme if self.theme in VALID_THEMES else "playful",
            always_on_top=bool(self.always_on_top),
            opacity=round(_clamp_float(self.opacity, 0.94, 0.25, 1.0), 2),
            boss_key=boss_key,
            coin_animation=bool(self.coin_animation),
            rolling_digits=bool(self.rolling_digits),
            sound_enabled=bool(self.sound_enabled),
            refresh_interval_ms=_clamp_int(self.refresh_interval_ms, 1000, 100, 1000),
            auto_start=bool(self.auto_start),
            window_x=_optional_int(self.window_x),
            window_y=_optional_int(self.window_y),
        )


def get_config_path() -> Path:
    """Return the platform-appropriate configuration file path."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "MoyuSalaryCard" / "config.json"
    return Path.home() / ".moyu_salary_card" / "config.json"


def load_config(path: Path | None = None) -> AppConfig:
    """Load configuration from disk, falling back to safe defaults on errors."""
    target = path or get_config_path()
    if not target.exists():
        return AppConfig()
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return AppConfig()
    if not isinstance(raw, dict):
        return AppConfig()

    valid_keys = {f.name for f in fields(AppConfig)}
    filtered = {k: v for k, v in raw.items() if k in valid_keys}
    try:
        cfg = AppConfig(**filtered)
    except TypeError:
        return AppConfig()
    return cfg.normalized()


def save_config(cfg: AppConfig, path: Path | None = None) -> None:
    """Atomically persist validated configuration to disk."""
    target = path or get_config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    normalized = cfg.normalized()
    payload = json.dumps(asdict(normalized), ensure_ascii=False, indent=2)

    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent),
        prefix=".config_",
        suffix=".tmp",
        text=True,
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
