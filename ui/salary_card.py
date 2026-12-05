"""Frameless translucent floating salary card widget."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime
import sys
import time

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QCursor,
    QGuiApplication,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.calculator import SalaryCalculator, SalarySnapshot, WorkStatus
from core.config import AppConfig
from core.sound import SoundPlayer
from ui.icons import create_tool_icon
from ui.rolling_amount import RollingAmountWidget
from ui.stages import SalaryStageWidget
from ui.themes import MENU_QSS, THEME_ORDER, ThemeSpec, get_theme, next_theme_key

if sys.platform == "win32":
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _user32.SetWindowPos.argtypes = [
        wintypes.HWND,
        wintypes.HWND,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    _user32.SetWindowPos.restype = wintypes.BOOL
    _HWND_TOPMOST = wintypes.HWND(-1)
    _HWND_NOTOPMOST = wintypes.HWND(-2)
    _SWP_NOMOVE = 0x0002
    _SWP_NOSIZE = 0x0001
    _SWP_NOACTIVATE = 0x0010
else:  # pragma: no cover
    _user32 = None


def _set_win32_topmost(hwnd_int: int, topmost: bool) -> None:
    if _user32 is None or not hwnd_int:
        return
    insert_after = _HWND_TOPMOST if topmost else _HWND_NOTOPMOST
    _user32.SetWindowPos(
        wintypes.HWND(hwnd_int),
        insert_after,
        0,
        0,
        0,
        0,
        _SWP_NOMOVE | _SWP_NOSIZE | _SWP_NOACTIVATE,
    )


class _StatusDot(QWidget):
    """Tiny circular indicator dot."""

    def __init__(self, diameter: int = 8, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._color = QColor("#4ADE80")
        self._diameter = diameter
        self.setFixedSize(diameter + 2, diameter + 2)

    def set_color(self, color_hex: str) -> None:
        self._color = QColor(color_hex)
        self.update()

    def set_diameter(self, diameter: int) -> None:
        self._diameter = diameter
        self.setFixedSize(diameter + 2, diameter + 2)
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(self._color)
        offset = (self.width() - self._diameter) / 2.0
        painter.drawEllipse(QRectF(offset, offset, self._diameter, self._diameter))


class SalaryCard(QWidget):
    """Floating desktop widget displaying live per-second earned salary."""

    theme_changed = Signal(str)
    always_on_top_changed = Signal(bool)
    opacity_changed = Signal(float)
    position_changed = Signal(int, int)
    demo_mode_changed = Signal(bool)
    coin_animation_changed = Signal(bool)
    rolling_digits_changed = Signal(bool)
    sound_enabled_changed = Signal(bool)
    refresh_interval_changed = Signal(int)
    auto_start_changed = Signal(bool)
    open_settings_requested = Signal()
    open_about_requested = Signal()
    hide_requested = Signal()
    quit_requested = Signal()

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config.normalized()
        self._calculator = SalaryCalculator(self._config)
        self._theme: ThemeSpec = get_theme(self._config.theme)
        self._sound = SoundPlayer()
        self._demo_mode = False
        self._demo_start_monotonic = time.monotonic()
        self._demo_last_sec = -1
        self._last_wall_key: tuple[int, int, int] | None = None
        self._last_tick_mono = time.monotonic()
        self._snapshot: SalarySnapshot = self._calculator.calculate(datetime.now())
        self._tick_counter = 0

        self._hovered = False
        self._dragging = False
        self._drag_offset = QPoint()
        self._press_global_pos = QPoint()
        self._positioned = False

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self._tick_timer = QTimer(self)
        self._tick_timer.setInterval(200)
        self._tick_timer.timeout.connect(self._on_tick_check)

        self._build_ui()
        self.apply_config(self._config, reposition=False)
        self._tick_timer.start()

    def _build_ui(self) -> None:
        self._root_layout = QVBoxLayout(self)
        self._root_layout.setSpacing(0)

        # Standard card widgets (dark & playful)
        self._standard_container = QWidget(self)
        self._standard_container.setMouseTracking(True)
        std_layout = QVBoxLayout(self._standard_container)
        std_layout.setContentsMargins(0, 0, 0, 0)
        std_layout.setSpacing(2)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(6)

        self._status_pill = QWidget(self._standard_container)
        self._status_pill.setObjectName("statusPill")
        pill_layout = QHBoxLayout(self._status_pill)
        pill_layout.setContentsMargins(0, 0, 0, 0)
        pill_layout.setSpacing(5)
        self._status_dot = _StatusDot(7, self._status_pill)
        self._status_label = QLabel("搬砖进账中", self._status_pill)
        pill_layout.addWidget(self._status_dot)
        pill_layout.addWidget(self._status_label)
        top_row.addWidget(self._status_pill)
        top_row.addStretch(1)

        self._std_buttons_box = QWidget(self._standard_container)
        btn_layout = QHBoxLayout(self._std_buttons_box)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(3)

        self._btn_theme = self._make_tool_btn("切换主题")
        self._btn_pin = self._make_tool_btn("置顶开关")
        self._btn_settings = self._make_tool_btn("设置")
        self._btn_hide = self._make_tool_btn("隐藏 (老板键)")
        self._btn_quit = self._make_tool_btn("关闭退出")

        self._btn_theme.clicked.connect(self._cycle_theme)
        self._btn_pin.clicked.connect(self._toggle_always_on_top)
        self._btn_settings.clicked.connect(self.open_settings_requested.emit)
        self._btn_hide.clicked.connect(self.hide_requested.emit)
        self._btn_quit.clicked.connect(self.quit_requested.emit)

        for btn in (
            self._btn_theme,
            self._btn_pin,
            self._btn_settings,
            self._btn_hide,
            self._btn_quit,
        ):
            btn_layout.addWidget(btn)

        self._std_buttons_box.setVisible(False)
        top_row.addWidget(self._std_buttons_box)
        std_layout.addLayout(top_row)

        # Body row: left text column + right CoinBagWidget
        body_row = QHBoxLayout()
        body_row.setContentsMargins(0, 0, 0, 0)
        body_row.setSpacing(8)

        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(2)

        # Hero amount row
        hero_row = QHBoxLayout()
        hero_row.setContentsMargins(0, 2, 0, 2)
        hero_row.setSpacing(4)
        self._currency_label = QLabel("¥", self._standard_container)
        self._currency_label.setAlignment(Qt.AlignBottom | Qt.AlignLeft)
        self._amount_widget = RollingAmountWidget(self._standard_container)
        hero_row.addWidget(self._currency_label)
        hero_row.addWidget(self._amount_widget, 1)
        left_col.addLayout(hero_row)

        # Bottom metadata row
        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        meta_row.setSpacing(6)
        self._rate_label = QLabel("+¥0.000/秒", self._standard_container)
        self._target_label = QLabel("日薪 ¥0.00", self._standard_container)
        self._target_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        meta_row.addWidget(self._rate_label)
        meta_row.addStretch(1)
        meta_row.addWidget(self._target_label)
        left_col.addLayout(meta_row)

        self._stage = SalaryStageWidget(self._standard_container)
        body_row.addLayout(left_col, 1)
        body_row.addWidget(self._stage, 0, Qt.AlignRight | Qt.AlignBottom)
        std_layout.addLayout(body_row)

        self._root_layout.addWidget(self._standard_container)

        # Compact stealth strip widgets
        self._compact_container = QWidget(self)
        self._compact_container.setMouseTracking(True)
        cmp_layout = QHBoxLayout(self._compact_container)
        cmp_layout.setContentsMargins(0, 0, 0, 0)
        cmp_layout.setSpacing(6)

        self._cmp_dot = _StatusDot(6, self._compact_container)
        self._cmp_tag = QLabel("SYS", self._compact_container)
        self._cmp_amount = QLabel("¥0.00", self._compact_container)

        cmp_layout.addWidget(self._cmp_dot)
        cmp_layout.addWidget(self._cmp_tag)
        cmp_layout.addWidget(self._cmp_amount, 1)

        self._cmp_buttons_box = QWidget(self._compact_container)
        cmp_btn_layout = QHBoxLayout(self._cmp_buttons_box)
        cmp_btn_layout.setContentsMargins(0, 0, 0, 0)
        cmp_btn_layout.setSpacing(2)
        self._cmp_btn_theme = self._make_tool_btn("切换主题", size=18)
        self._cmp_btn_settings = self._make_tool_btn("设置", size=18)
        self._cmp_btn_hide = self._make_tool_btn("隐藏 (老板键)", size=18)
        self._cmp_btn_quit = self._make_tool_btn("关闭退出", size=18)
        self._cmp_btn_theme.clicked.connect(self._cycle_theme)
        self._cmp_btn_settings.clicked.connect(self.open_settings_requested.emit)
        self._cmp_btn_hide.clicked.connect(self.hide_requested.emit)
        self._cmp_btn_quit.clicked.connect(self.quit_requested.emit)
        for btn in (
            self._cmp_btn_theme,
            self._cmp_btn_settings,
            self._cmp_btn_hide,
            self._cmp_btn_quit,
        ):
            cmp_btn_layout.addWidget(btn)
        self._cmp_buttons_box.setVisible(False)
        cmp_layout.addWidget(self._cmp_buttons_box)

        self._root_layout.addWidget(self._compact_container)

    def _make_tool_btn(self, tooltip: str, size: int = 21) -> QPushButton:
        btn = QPushButton(self)
        btn.setFixedSize(size, size)
        btn.setIconSize(QSize(size - 8, size - 8))
        btn.setCursor(Qt.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.setFocusPolicy(Qt.NoFocus)
        return btn

    def apply_config(self, config: AppConfig, reposition: bool = False) -> None:
        """Update calculator, theme, opacity, and topmost flags from config."""
        self._config = config.normalized()
        self._calculator = SalaryCalculator(self._config)
        self._amount_widget.set_rolling_enabled(self._config.rolling_digits)
        self.apply_theme(self._config.theme)
        self.setWindowOpacity(self._config.opacity)
        _set_win32_topmost(int(self.winId()), self._config.always_on_top)
        if reposition or not self._positioned:
            self.restore_or_default_position()
        self.refresh_snapshot(trigger_anim=False)

    def apply_theme(self, theme_key: str) -> None:
        """Apply visual styling and geometry for the specified theme."""
        self._theme = get_theme(theme_key)
        self._config.theme = self._theme.key

        m = self._theme.shadow_margin
        stage_visible = self._is_stage_visible()
        if self._theme.compact_mode:
            active_w = self._theme.card_width
            active_h = self._theme.card_height
        else:
            active_w = self._theme.card_width if stage_visible else (self._theme.card_width - 70)
            active_h = self._theme.card_height
        self.setFixedSize(active_w + m * 2, active_h + m * 2)

        if self._theme.compact_mode:
            self._root_layout.setContentsMargins(m + 12, m + 6, m + 10, m + 6)
            self._standard_container.setVisible(False)
            self._compact_container.setVisible(True)
        else:
            self._root_layout.setContentsMargins(m + 16, m + 11, m + 14, m + 14)
            self._compact_container.setVisible(False)
            self._standard_container.setVisible(True)

        self._stage.setVisible(stage_visible)
        if stage_visible:
            self._stage.set_style(self._theme.stage_style)
            self._stage.set_status(self._snapshot.status)
            self._stage.set_currency_symbol(self._config.currency_symbol)
            self._stage.set_progress(self._snapshot.progress)
        else:
            self._stage.clear_animations()

        self._apply_theme_typography_and_colors()
        self._refresh_tool_icons()
        self._sync_tick_timer()
        self._update_display(animate_digits=False)
        self.update()

    def effective_refresh_interval_ms(self) -> int:
        """Return active jump/knock interval in ms (configurable across all themes)."""
        return self._config.refresh_interval_ms

    def _sync_tick_timer(self) -> None:
        eff_ms = self.effective_refresh_interval_ms()
        self._tick_timer.setInterval(25 if eff_ms < 1000 else 200)
        self._amount_widget.set_roll_duration(min(0.22, (eff_ms / 1000.0) * 0.72))

    def _is_stage_visible(self) -> bool:
        return bool(self._theme.stage_style != "none" and self._config.coin_animation)

    def _apply_theme_typography_and_colors(self) -> None:
        t = self._theme
        ui_font = '"Microsoft YaHei UI", "Segoe UI", sans-serif'
        mono_font = '"Cascadia Mono", "Consolas", "Microsoft YaHei UI", monospace'

        if t.pill_style:
            radius = "4px" if t.border_style == "pixel" else "9px"
            self._status_pill.layout().setContentsMargins(7, 2, 8, 2)
            self._status_pill.setStyleSheet(
                f"QWidget#statusPill {{ background-color: {t.status_pill_bg}; border-radius: {radius}; }}"
            )
            self._status_label.setStyleSheet(
                f"background: transparent; color: {t.secondary_text}; font-family: {ui_font}; font-size: 11px; font-weight: 600;"
            )
        else:
            self._status_pill.layout().setContentsMargins(0, 0, 0, 0)
            self._status_pill.setStyleSheet("QWidget#statusPill { background: transparent; }")
            self._status_label.setStyleSheet(
                f"background: transparent; color: {t.secondary_text}; font-family: {ui_font}; font-size: 11px; font-weight: 500;"
            )

        self._currency_label.setStyleSheet(
            f"color: {t.currency_text}; font-family: {mono_font}; font-size: 18px; font-weight: 700; padding-bottom: 3px;"
        )
        self._rate_label.setStyleSheet(
            f"color: {t.secondary_text}; font-family: {mono_font}; font-size: 11px;"
        )
        self._target_label.setStyleSheet(
            f"color: {t.secondary_text}; font-family: {ui_font}; font-size: 11px;"
        )

        self._cmp_tag.setStyleSheet(
            f"color: {t.secondary_text}; font-family: {mono_font}; font-size: 10px; font-weight: 600;"
        )
        self._cmp_amount.setStyleSheet(
            f"color: {t.primary_text}; font-family: {mono_font}; font-size: 15px; font-weight: 600;"
        )

        btn_qss = f"""
            QPushButton {{
                background-color: {t.hover_btn_bg};
                border: none;
                border-radius: 6px;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: {t.hover_btn_hover_bg};
            }}
        """
        for btn in (
            self._btn_theme,
            self._btn_pin,
            self._btn_settings,
            self._btn_hide,
            self._cmp_btn_theme,
            self._cmp_btn_settings,
            self._cmp_btn_hide,
        ):
            btn.setStyleSheet(btn_qss)

        quit_qss = f"""
            QPushButton {{
                background-color: {t.hover_btn_bg};
                border: none;
                border-radius: 6px;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: #C8EF4444;
            }}
        """
        self._btn_quit.setStyleSheet(quit_qss)
        self._cmp_btn_quit.setStyleSheet(quit_qss)

    def _refresh_tool_icons(self) -> None:
        fg = QColor(self._theme.hover_btn_fg)
        accent = QColor(self._theme.accent_color)
        self._btn_theme.setIcon(create_tool_icon("theme", fg))
        self._btn_pin.setIcon(
            create_tool_icon(
                "pin_filled" if self._config.always_on_top else "pin",
                accent if self._config.always_on_top else fg,
            )
        )
        self._btn_settings.setIcon(create_tool_icon("settings", fg))
        self._btn_hide.setIcon(create_tool_icon("hide", fg))
        self._btn_quit.setIcon(create_tool_icon("close", fg))

        self._cmp_btn_theme.setIcon(create_tool_icon("theme", fg, size=12))
        self._cmp_btn_settings.setIcon(create_tool_icon("settings", fg, size=12))
        self._cmp_btn_hide.setIcon(create_tool_icon("hide", fg, size=12))
        self._cmp_btn_quit.setIcon(create_tool_icon("close", fg, size=12))

    def set_demo_mode(self, enabled: bool) -> None:
        """Toggle live ticking preview mode."""
        if self._demo_mode == enabled:
            return
        self._demo_mode = enabled
        self._demo_start_monotonic = time.monotonic()
        self._demo_last_sec = -1
        self._last_wall_key = None
        self.demo_mode_changed.emit(enabled)
        self.refresh_snapshot(trigger_anim=False)

    @property
    def is_demo_mode(self) -> bool:
        return self._demo_mode

    def _on_tick_check(self) -> None:
        eff_ms = self.effective_refresh_interval_ms()
        now = datetime.now()
        if eff_ms < 1000:
            now_mono = time.monotonic()
            if now_mono - self._last_tick_mono >= eff_ms / 1000.0:
                self._last_tick_mono = now_mono
                self.refresh_snapshot(trigger_anim=True, now=now)
            return

        if self._demo_mode:
            elapsed_sec = int(time.monotonic() - self._demo_start_monotonic)
            if elapsed_sec != self._demo_last_sec:
                self._demo_last_sec = elapsed_sec
                self.refresh_snapshot(trigger_anim=True, now=now)
        else:
            wall_key = (now.hour, now.minute, now.second)
            if wall_key != self._last_wall_key:
                self._last_wall_key = wall_key
                self.refresh_snapshot(trigger_anim=True, now=now)

    def refresh_snapshot(self, trigger_anim: bool = False, now: datetime | None = None) -> None:
        """Recalculate current salary snapshot and update labels."""
        now_dt = now or datetime.now()
        if self._demo_mode:
            elapsed_float = time.monotonic() - self._demo_start_monotonic
            self._snapshot = self._calculator.calculate_demo(elapsed_float, now_dt)
        else:
            self._snapshot = self._calculator.calculate(now_dt)

        self._update_display(animate_digits=trigger_anim)

        eff_ms = self.effective_refresh_interval_ms()
        if self._is_stage_visible():
            self._stage.set_status(self._snapshot.status)
            self._stage.set_progress(self._snapshot.progress)
            if trigger_anim and self._snapshot.is_ticking:
                self._tick_counter += 1
                jump_delta = self._snapshot.per_second_salary * (eff_ms / 1000.0)
                if 0.0 < jump_delta < 0.01:
                    dec = 4
                else:
                    dec = max(2, min(4, self._config.decimals))
                toast = f"+{self._config.currency_symbol}{jump_delta:.{dec}f}"
                count = 2 if (self._theme.key != "muyu" and self._tick_counter % 10 == 0) else 1
                self._stage.trigger_tick(toast, count=count, milestone=False)

        if (
            trigger_anim
            and self._snapshot.is_ticking
            and self._config.sound_enabled
            and self._theme.stage_style != "none"
        ):
            self._sound.play_for_style(self._theme.stage_style)
        self.update()

    def refresh_amount_for_knock(self, now: datetime | None = None) -> None:
        """Recalculate and animate digits immediately for an interactive wooden-fish knock."""
        now_dt = now or datetime.now()
        if self._demo_mode:
            elapsed_float = time.monotonic() - self._demo_start_monotonic
            self._snapshot = self._calculator.calculate_demo(elapsed_float, now_dt)
        else:
            self._snapshot = self._calculator.calculate(now_dt)

        self._update_display(animate_digits=True)
        if self._is_stage_visible():
            self._stage.set_status(self._snapshot.status)
            self._stage.set_progress(self._snapshot.progress)
        self.update()

    def set_refresh_interval_ms(self, interval_ms: int) -> None:
        """Update configurable money-jump frequency (100..1000ms)."""
        clamped = max(100, min(1000, int(interval_ms)))
        if self._config.refresh_interval_ms == clamped:
            return
        self._config.refresh_interval_ms = clamped
        self._last_tick_mono = time.monotonic()
        self._sync_tick_timer()
        self.refresh_interval_changed.emit(clamped)

    def set_auto_start_checked(self, enabled: bool) -> None:
        """Sync cached auto_start state without emitting a toggle signal."""
        self._config.auto_start = bool(enabled)

    def set_coin_animation_enabled(self, enabled: bool) -> None:
        """Enable or disable the right-side animation stage immediately."""
        enabled_bool = bool(enabled)
        if self._config.coin_animation == enabled_bool:
            return
        self._config.coin_animation = enabled_bool
        self.apply_theme(self._theme.key)
        self._snap_to_screen_edges()
        self.coin_animation_changed.emit(enabled_bool)

    def set_rolling_digits_enabled(self, enabled: bool) -> None:
        """Enable or disable smooth odometer digit rolling."""
        enabled_bool = bool(enabled)
        if self._config.rolling_digits == enabled_bool:
            return
        self._config.rolling_digits = enabled_bool
        self._amount_widget.set_rolling_enabled(enabled_bool)
        self.rolling_digits_changed.emit(enabled_bool)

    def set_sound_enabled(self, enabled: bool) -> None:
        """Enable or disable gentle headphone tick sound effects."""
        enabled_bool = bool(enabled)
        if self._config.sound_enabled == enabled_bool:
            return
        self._config.sound_enabled = enabled_bool
        self.sound_enabled_changed.emit(enabled_bool)

    def prepare_preview_animation(self) -> None:
        """Stage a photogenic mid-action preview frame for static screenshots."""
        self._amount_widget.snap()
        if not self._is_stage_visible():
            return
        dec = max(2, min(3, self._config.decimals))
        toast = f"+{self._config.currency_symbol}{self._snapshot.per_second_salary:.{dec}f}"
        self._stage.set_status(self._snapshot.status)
        self._stage.set_progress(max(0.55, self._snapshot.progress))
        self._stage.set_preview_snapshot(toast)

    def _update_display(self, animate_digits: bool = False) -> None:
        snap = self._snapshot
        t = self._theme
        dec = self._config.decimals
        cur = self._config.currency_symbol

        dot_color = t.dot_colors.get(snap.status, "#94A3B8")
        status_text = t.status_labels.get(snap.status, "搬砖中")

        amount_str = f"{snap.earned_today:,.{dec}f}"

        # Standard card
        self._status_dot.set_color(dot_color)
        self._status_label.setText(status_text)
        self._currency_label.setText(cur)

        active_card_w = self.width() - 2 * t.shadow_margin
        max_text_width = active_card_w - (142 if self._is_stage_visible() else 60)
        self._amount_widget.set_style(
            t.primary_text,
            max_width=max_text_width,
            pixel_font=False,
        )
        self._amount_widget.set_text(amount_str, animate=animate_digits)

        rate_decimals = max(3, dec)
        self._rate_label.setText(f"+{cur}{snap.per_second_salary:.{rate_decimals}f}/秒")
        if snap.status == WorkStatus.AFTER_WORK:
            self._target_label.setText(f"全额到账 {cur}{snap.daily_salary:,.2f}")
        else:
            self._target_label.setText(f"日薪 {cur}{snap.daily_salary:,.2f}")

        # Compact stealth strip
        self._cmp_dot.set_color(dot_color)
        self._cmp_tag.setText(status_text)
        self._cmp_amount.setText(f"{cur}{amount_str}")

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        t = self._theme
        m = t.shadow_margin
        card_rect = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m)
        radius = float(t.border_radius)

        # Multi-layer soft rounded drop shadow inside widget margin
        r_rgb = t.shadow_rgb
        for layer in range(4, 0, -1):
            spread = layer * 2.2
            alpha = int(t.shadow_max_alpha * (1.0 - (layer - 1) / 4.2) * 0.35)
            shadow_rect = card_rect.adjusted(-spread, -spread + 1.5, spread, spread + 1.5)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(r_rgb[0], r_rgb[1], r_rgb[2], alpha))
            painter.drawRoundedRect(shadow_rect, radius + spread * 0.4, radius + spread * 0.4)

        # Card body fill
        card_path = QPainterPath()
        card_path.addRoundedRect(card_rect, radius, radius)

        bg_grad = QLinearGradient(card_rect.topLeft(), card_rect.bottomLeft())
        bg_grad.setColorAt(0.0, QColor(t.bg_top))
        bg_grad.setColorAt(1.0, QColor(t.bg_bottom))
        painter.fillPath(card_path, bg_grad)

        # Theme-specific card border framing
        if t.border_style == "cyber":
            painter.setPen(QPen(QColor(t.border_color), 1.0))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(card_path)
            # Glowing L-shaped stock-red HUD corner brackets
            painter.setPen(QPen(QColor("#FF4D4F"), 1.8, Qt.SolidLine, Qt.RoundCap))
            clen = 10.0
            l, r, top, b = card_rect.left() + 3, card_rect.right() - 3, card_rect.top() + 3, card_rect.bottom() - 3
            painter.drawLine(QPointF(l, top + clen), QPointF(l, top))
            painter.drawLine(QPointF(l, top), QPointF(l + clen, top))
            painter.drawLine(QPointF(r - clen, top), QPointF(r, top))
            painter.drawLine(QPointF(r, top), QPointF(r, top + clen))
            painter.drawLine(QPointF(l, b - clen), QPointF(l, b))
            painter.drawLine(QPointF(l, b), QPointF(l + clen, b))
            painter.drawLine(QPointF(r - clen, b), QPointF(r, b))
            painter.drawLine(QPointF(r, b), QPointF(r, b - clen))
        elif t.border_style == "lacquer":
            painter.setPen(QPen(QColor(t.border_color), 1.2))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(card_path)
            inner_rect = card_rect.adjusted(3.5, 3.5, -3.5, -3.5)
            inner_color = QColor("#FDE047")
            inner_color.setAlpha(95)
            painter.setPen(QPen(inner_color, 0.9))
            painter.drawRoundedRect(inner_rect, max(2.0, radius - 3.5), max(2.0, radius - 3.5))
        else:
            painter.setPen(QPen(QColor(t.border_color), 1.0))
            painter.setBrush(Qt.NoBrush)
            painter.drawPath(card_path)

        # Bottom progress bar inside standard cards
        if not t.compact_mode:
            bar_x = card_rect.left() + 16
            bar_w = card_rect.width() - 32
            bar_y = card_rect.bottom() - 8
            progress = max(0.0, min(1.0, self._snapshot.progress))

            bar_h = 3.0
            track_rect = QRectF(bar_x, bar_y, bar_w, bar_h)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(t.progress_track))
            painter.drawRoundedRect(track_rect, 1.5, 1.5)

            if progress > 0.0:
                fill_w = max(3.0, bar_w * progress)
                fill_rect = QRectF(bar_x, bar_y, fill_w, bar_h)
                painter.setBrush(QColor(t.accent_color))
                painter.drawRoundedRect(fill_rect, 1.5, 1.5)

    def _set_hovered(self, hovered: bool) -> None:
        if self._hovered == hovered:
            return
        self._hovered = hovered
        self._std_buttons_box.setVisible(hovered)
        self._cmp_buttons_box.setVisible(hovered)
        if self._theme.compact_mode:
            self._cmp_tag.setVisible(not hovered)

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._set_hovered(True)
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        if not self._dragging:
            self._set_hovered(False)
        super().leaveEvent(event)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        _set_win32_topmost(int(self.winId()), self._config.always_on_top)
        if not self._positioned:
            self.restore_or_default_position()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._press_global_pos = event.globalPosition().toPoint()
            self._drag_offset = self._press_global_pos - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._dragging and (event.buttons() & Qt.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            was_click = (
                event.globalPosition().toPoint() - self._press_global_pos
            ).manhattanLength() < 4
            if was_click and self._is_stage_visible():
                stage_pos = self._stage.mapFrom(self, event.position().toPoint())
                if self._stage.rect().contains(stage_pos):
                    kind = self._stage.trigger_poke()
                    if kind == "muyu":
                        self.refresh_amount_for_knock()
                    if self._config.sound_enabled:
                        self._sound.play_muyu() if kind == "muyu" else self._sound.play_coin()
            if not was_click:
                self._snap_to_screen_edges()
                self._config.window_x = self.x()
                self._config.window_y = self.y()
                self.position_changed.emit(self.x(), self.y())
            if not self.rect().contains(self.mapFromGlobal(QCursor.pos())):
                self._set_hovered(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:  # type: ignore[override]
        if event.modifiers() & Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta != 0:
                step = 0.05 if delta > 0 else -0.05
                new_opacity = round(max(0.25, min(1.0, self._config.opacity + step)), 2)
                if new_opacity != self._config.opacity:
                    self._config.opacity = new_opacity
                    self.setWindowOpacity(new_opacity)
                    self.opacity_changed.emit(new_opacity)
            event.accept()
            return
        super().wheelEvent(event)

    def contextMenuEvent(self, event) -> None:  # type: ignore[override]
        menu = QMenu(self)
        menu.setStyleSheet(MENU_QSS)

        theme_menu = menu.addMenu("切换主题")
        theme_group = QActionGroup(theme_menu)
        theme_group.setExclusive(True)
        for key in THEME_ORDER:
            spec = get_theme(key)
            act = QAction(spec.display_name, theme_menu, checkable=True)
            act.setChecked(self._theme.key == key)
            act.triggered.connect(lambda _checked=False, k=key: self._select_theme(k))
            theme_group.addAction(act)
            theme_menu.addAction(act)

        pin_act = QAction("置顶显示", menu, checkable=True)
        pin_act.setChecked(self._config.always_on_top)
        pin_act.triggered.connect(self._set_always_on_top)
        menu.addAction(pin_act)

        autostart_act = QAction("开机自动运行", menu, checkable=True)
        autostart_act.setChecked(self._config.auto_start)
        autostart_act.triggered.connect(self.auto_start_changed.emit)
        menu.addAction(autostart_act)

        opacity_menu = menu.addMenu("透明度")
        opacity_group = QActionGroup(opacity_menu)
        opacity_group.setExclusive(True)
        for pct in (100, 85, 65, 45):
            val = round(pct / 100.0, 2)
            act = QAction(f"{pct}%", opacity_menu, checkable=True)
            act.setChecked(abs(self._config.opacity - val) < 0.04)
            act.triggered.connect(lambda _checked=False, v=val: self._set_opacity(v))
            opacity_group.addAction(act)
            opacity_menu.addAction(act)

        demo_act = QAction("演示预览模式", menu, checkable=True)
        demo_act.setChecked(self._demo_mode)
        demo_act.triggered.connect(self.set_demo_mode)
        menu.addAction(demo_act)

        coin_act = QAction("右侧动效", menu, checkable=True)
        coin_act.setChecked(self._config.coin_animation)
        coin_act.triggered.connect(self.set_coin_animation_enabled)
        menu.addAction(coin_act)

        roll_act = QAction("数字滚动", menu, checkable=True)
        roll_act.setChecked(self._config.rolling_digits)
        roll_act.triggered.connect(self.set_rolling_digits_enabled)
        menu.addAction(roll_act)

        sound_act = QAction("落币轻音效（耳机）", menu, checkable=True)
        sound_act.setChecked(self._config.sound_enabled)
        sound_act.triggered.connect(self.set_sound_enabled)
        menu.addAction(sound_act)

        freq_menu = menu.addMenu("跳钱频率")
        freq_group = QActionGroup(freq_menu)
        freq_group.setExclusive(True)
        for ms, label in (
            (100, "0.1 秒 (10次/秒)"),
            (200, "0.2 秒 (5次/秒)"),
            (500, "0.5 秒 (2次/秒)"),
            (1000, "1.0 秒 (1次/秒)"),
        ):
            act = QAction(label, freq_menu, checkable=True)
            act.setChecked(abs(self._config.refresh_interval_ms - ms) < 40)
            act.triggered.connect(lambda _checked=False, v=ms: self.set_refresh_interval_ms(v))
            freq_group.addAction(act)
            freq_menu.addAction(act)

        menu.addSeparator()
        settings_act = QAction("薪资与设置...", menu)
        settings_act.triggered.connect(self.open_settings_requested.emit)
        menu.addAction(settings_act)

        about_act = QAction("关于...", menu)
        about_act.triggered.connect(self.open_about_requested.emit)
        menu.addAction(about_act)

        hide_act = QAction(f"隐藏 ({self._config.boss_key})", menu)
        hide_act.triggered.connect(self.hide_requested.emit)
        menu.addAction(hide_act)

        menu.addSeparator()
        quit_act = QAction("退出", menu)
        quit_act.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_act)

        menu.exec(event.globalPos())

    def _cycle_theme(self) -> None:
        self._select_theme(next_theme_key(self._theme.key))

    def _select_theme(self, key: str) -> None:
        if key == self._theme.key:
            return
        self.apply_theme(key)
        self._snap_to_screen_edges()
        self.theme_changed.emit(key)

    def _toggle_always_on_top(self) -> None:
        self._set_always_on_top(not self._config.always_on_top)

    def _set_always_on_top(self, enabled: bool) -> None:
        self._config.always_on_top = bool(enabled)
        _set_win32_topmost(int(self.winId()), self._config.always_on_top)
        self._refresh_tool_icons()
        self.always_on_top_changed.emit(self._config.always_on_top)

    def _set_opacity(self, opacity: float) -> None:
        clamped = round(max(0.25, min(1.0, opacity)), 2)
        self._config.opacity = clamped
        self.setWindowOpacity(clamped)
        self.opacity_changed.emit(clamped)

    def _snap_to_screen_edges(self) -> None:
        center = self.frameGeometry().center()
        screen = QGuiApplication.screenAt(center) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        m = self._theme.shadow_margin
        snap_dist = 12

        # Work in terms of visible card bounds (excluding shadow margin)
        vis_left = self.x() + m
        vis_top = self.y() + m
        vis_w = self.width() - 2 * m
        vis_h = self.height() - 2 * m

        if abs(vis_left - avail.left()) <= snap_dist:
            vis_left = avail.left()
        elif abs((vis_left + vis_w) - (avail.right() + 1)) <= snap_dist:
            vis_left = avail.right() + 1 - vis_w

        if abs(vis_top - avail.top()) <= snap_dist:
            vis_top = avail.top()
        elif abs((vis_top + vis_h) - (avail.bottom() + 1)) <= snap_dist:
            vis_top = avail.bottom() + 1 - vis_h

        # Keep visible card inside available screen bounds
        vis_left = max(avail.left(), min(vis_left, avail.right() + 1 - vis_w))
        vis_top = max(avail.top(), min(vis_top, avail.bottom() + 1 - vis_h))
        self.move(vis_left - m, vis_top - m)

    def restore_or_default_position(self) -> None:
        """Restore saved coordinates if visible on any screen, else place at bottom-right."""
        screens = QGuiApplication.screens()
        primary = QGuiApplication.primaryScreen()
        if primary is None and not screens:
            return

        x = self._config.window_x
        y = self._config.window_y
        if x is not None and y is not None:
            candidate = QRect(x, y, self.width(), self.height())
            for scr in screens:
                inter = candidate.intersected(scr.availableGeometry())
                if inter.width() >= 48 and inter.height() >= 32:
                    self.move(x, y)
                    self._positioned = True
                    return

        target_screen = primary or screens[0]
        avail = target_screen.availableGeometry()
        m = self._theme.shadow_margin
        margin_from_edge = 24
        default_x = avail.right() + 1 - (self.width() - m) - margin_from_edge
        default_y = avail.bottom() + 1 - (self.height() - m) - margin_from_edge
        self.move(default_x, default_y)
        self._positioned = True
