"""Settings dialog with live salary rate preview and hotkey recorder."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, QTime, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSlider,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from core.calculator import SalaryCalculator
from core.config import AppConfig
from core.hotkey import canonicalize_hotkey, parse_hotkey
from ui.themes import SETTINGS_DIALOG_QSS, THEME_ORDER, get_theme


class HotkeyEdit(QLineEdit):
    """Line edit that records a key combination when focused."""

    def __init__(self, initial_hotkey: str, parent: QWidget | None = None) -> None:
        super().__init__(initial_hotkey, parent)
        self.setReadOnly(True)
        self.setPlaceholderText("按下快捷键组合，例如 Alt+Q")
        self.setToolTip("点击此处并按下目标组合键（如 Alt+Q、Ctrl+Alt+H）")

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        if key in (
            Qt.Key_unknown,
            Qt.Key_Control,
            Qt.Key_Shift,
            Qt.Key_Alt,
            Qt.Key_Meta,
            Qt.Key_AltGr,
        ):
            event.accept()
            return

        if key in (Qt.Key_Backspace, Qt.Key_Delete):
            self.setText("")
            event.accept()
            return

        mods = event.modifiers()
        parts: list[str] = []
        if mods & Qt.ControlModifier:
            parts.append("Ctrl")
        if mods & Qt.AltModifier:
            parts.append("Alt")
        if mods & Qt.ShiftModifier:
            parts.append("Shift")
        if mods & Qt.MetaModifier:
            parts.append("Win")

        key_name = self._qt_key_to_name(key)
        if key_name is None:
            event.accept()
            return

        candidate = "+".join([*parts, key_name])
        try:
            canonical = canonicalize_hotkey(candidate)
        except ValueError:
            event.accept()
            return
        self.setText(canonical)
        event.accept()

    @staticmethod
    def _qt_key_to_name(key: int) -> str | None:
        if Qt.Key_A <= key <= Qt.Key_Z:
            return chr(key)
        if Qt.Key_0 <= key <= Qt.Key_9:
            return chr(key)
        if Qt.Key_F1 <= key <= Qt.Key_F12:
            return f"F{key - Qt.Key_F1 + 1}"
        if key == Qt.Key_Space:
            return "Space"
        if key == Qt.Key_Tab:
            return "Tab"
        if key in (Qt.Key_QuoteLeft, Qt.Key_AsciiTilde):
            return "~"
        return None


class SettingsDialog(QDialog):
    """Modal configuration dialog for salary rules, schedule, theme, and Boss Key."""

    preview_opacity_changed = Signal(float)
    preview_theme_changed = Signal(str)
    preview_coin_animation_changed = Signal(bool)
    preview_rolling_digits_changed = Signal(bool)
    preview_sound_enabled_changed = Signal(bool)
    preview_refresh_interval_changed = Signal(int)

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._original_config = config.normalized()
        self._saved_config: AppConfig | None = None

        self.setWindowTitle("摸鱼薪资卡 · 设置")
        self.setModal(True)
        self.setMinimumWidth(440)
        if self._original_config.always_on_top:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setStyleSheet(SETTINGS_DIALOG_QSS)

        self._build_ui()
        self._load_from_config(self._original_config)
        self._update_summary_banner()

    @property
    def saved_config(self) -> AppConfig | None:
        return self._saved_config

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # Group 1: Salary & Pay Days
        salary_group = QGroupBox("薪资与计薪", self)
        salary_form = QFormLayout(salary_group)
        salary_form.setSpacing(8)
        salary_form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self._salary_spin = QDoubleSpinBox(salary_group)
        self._salary_spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self._salary_spin.setRange(0.0, 9_999_999.0)
        self._salary_spin.setDecimals(2)
        self._salary_spin.setSingleStep(500.0)
        salary_form.addRow("税前/实发月薪：", self._salary_spin)

        days_row = QHBoxLayout()
        days_row.setSpacing(8)
        self._radio_fixed_days = QRadioButton("固定计薪天数", salary_group)
        self._fixed_days_spin = QDoubleSpinBox(salary_group)
        self._fixed_days_spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self._fixed_days_spin.setRange(1.0, 31.0)
        self._fixed_days_spin.setDecimals(2)
        self._fixed_days_spin.setSingleStep(0.25)
        self._fixed_days_spin.setFixedWidth(72)
        self._radio_calendar_days = QRadioButton("按当月工作日", salary_group)
        days_row.addWidget(self._radio_fixed_days)
        days_row.addWidget(self._fixed_days_spin)
        days_row.addWidget(self._radio_calendar_days)
        days_row.addStretch(1)
        salary_form.addRow("月计薪天数：", days_row)

        fmt_row = QHBoxLayout()
        fmt_row.setSpacing(10)
        self._currency_combo = QComboBox(salary_group)
        self._currency_combo.setEditable(True)
        self._currency_combo.addItems(["¥", "$", "€", "HK$", "£"])
        self._currency_combo.setFixedWidth(84)

        self._decimals_combo = QComboBox(salary_group)
        self._decimals_combo.addItem("2 位小数", 2)
        self._decimals_combo.addItem("3 位小数", 3)
        self._decimals_combo.addItem("4 位小数", 4)
        self._decimals_combo.setFixedWidth(100)

        fmt_row.addWidget(self._currency_combo)
        fmt_row.addWidget(QLabel("精度：", salary_group))
        fmt_row.addWidget(self._decimals_combo)
        fmt_row.addStretch(1)
        salary_form.addRow("货币与精度：", fmt_row)

        self._summary_banner = QLabel("", salary_group)
        self._summary_banner.setStyleSheet(
            "background-color: #12151D; color: #E8C067; border: 1px solid #2A3042; "
            "border-radius: 6px; padding: 7px 10px; font-size: 12px; font-weight: 600;"
        )
        salary_form.addRow(self._summary_banner)
        root.addWidget(salary_group)

        # Group 2: Schedule & Lunch Break
        schedule_group = QGroupBox("工时与午休", self)
        schedule_form = QFormLayout(schedule_group)
        schedule_form.setSpacing(8)
        schedule_form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self._week_combo = QComboBox(schedule_group)
        self._week_combo.addItem("双休（周一至周五）", "mon_fri")
        self._week_combo.addItem("单休（周一至周六）", "mon_sat")
        self._week_combo.addItem("每天（无休）", "every_day")
        schedule_form.addRow("工作日安排：", self._week_combo)

        work_time_row = QHBoxLayout()
        work_time_row.setSpacing(8)
        self._work_start_edit = QTimeEdit(schedule_group)
        self._work_start_edit.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self._work_start_edit.setDisplayFormat("HH:mm")
        self._work_start_edit.setFixedWidth(76)
        self._work_end_edit = QTimeEdit(schedule_group)
        self._work_end_edit.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self._work_end_edit.setDisplayFormat("HH:mm")
        self._work_end_edit.setFixedWidth(76)
        work_time_row.addWidget(self._work_start_edit)
        work_time_row.addWidget(QLabel("至", schedule_group))
        work_time_row.addWidget(self._work_end_edit)
        work_time_row.addStretch(1)
        schedule_form.addRow("上下班时间：", work_time_row)

        lunch_row = QHBoxLayout()
        lunch_row.setSpacing(8)
        self._lunch_check = QCheckBox("扣除午休", schedule_group)
        self._lunch_start_edit = QTimeEdit(schedule_group)
        self._lunch_start_edit.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self._lunch_start_edit.setDisplayFormat("HH:mm")
        self._lunch_start_edit.setFixedWidth(76)
        self._lunch_end_edit = QTimeEdit(schedule_group)
        self._lunch_end_edit.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self._lunch_end_edit.setDisplayFormat("HH:mm")
        self._lunch_end_edit.setFixedWidth(76)
        lunch_row.addWidget(self._lunch_check)
        lunch_row.addWidget(self._lunch_start_edit)
        lunch_row.addWidget(QLabel("至", schedule_group))
        lunch_row.addWidget(self._lunch_end_edit)
        lunch_row.addStretch(1)
        schedule_form.addRow("午休时间：", lunch_row)

        self._schedule_warning = QLabel("", schedule_group)
        self._schedule_warning.setStyleSheet("color: #F87171; font-size: 11px;")
        self._schedule_warning.setVisible(False)
        schedule_form.addRow(self._schedule_warning)
        root.addWidget(schedule_group)

        # Group 3: Appearance & Stealth
        look_group = QGroupBox("外观与隐身", self)
        look_form = QFormLayout(look_group)
        look_form.setSpacing(8)
        look_form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        theme_row = QHBoxLayout()
        theme_row.setSpacing(10)
        self._theme_combo = QComboBox(look_group)
        for key in THEME_ORDER:
            self._theme_combo.addItem(get_theme(key).display_name, key)
        self._topmost_check = QCheckBox("窗口始终置顶", look_group)
        self._autostart_check = QCheckBox("开机自动运行", look_group)
        theme_row.addWidget(self._theme_combo)
        theme_row.addWidget(self._topmost_check)
        theme_row.addWidget(self._autostart_check)
        theme_row.addStretch(1)
        look_form.addRow("视觉主题：", theme_row)

        fx_row = QHBoxLayout()
        fx_row.setSpacing(12)
        self._coin_anim_check = QCheckBox("右侧动效", look_group)
        self._rolling_check = QCheckBox("数字滚动", look_group)
        self._sound_check = QCheckBox("落币轻音效（耳机）", look_group)
        fx_row.addWidget(self._coin_anim_check)
        fx_row.addWidget(self._rolling_check)
        fx_row.addWidget(self._sound_check)
        fx_row.addStretch(1)
        look_form.addRow("交互与动效：", fx_row)

        freq_row = QHBoxLayout()
        freq_row.setSpacing(8)
        self._freq_slider = QSlider(Qt.Horizontal, look_group)
        self._freq_slider.setRange(100, 1000)
        self._freq_slider.setSingleStep(50)
        self._freq_slider.setPageStep(100)
        self._freq_value_label = QLabel("1.00 秒", look_group)
        self._freq_value_label.setFixedWidth(52)
        freq_hint = QLabel("木鱼固定1秒", look_group)
        freq_hint.setStyleSheet("color: #7D8699; font-size: 11px;")
        freq_row.addWidget(self._freq_slider, 1)
        freq_row.addWidget(self._freq_value_label)
        freq_row.addWidget(freq_hint)
        look_form.addRow("跳钱间隔：", freq_row)

        opacity_row = QHBoxLayout()
        opacity_row.setSpacing(8)
        self._opacity_slider = QSlider(Qt.Horizontal, look_group)
        self._opacity_slider.setRange(25, 100)
        self._opacity_value_label = QLabel("94%", look_group)
        self._opacity_value_label.setFixedWidth(38)
        opacity_row.addWidget(self._opacity_slider, 1)
        opacity_row.addWidget(self._opacity_value_label)
        look_form.addRow("卡片透明度：", opacity_row)

        hotkey_row = QHBoxLayout()
        hotkey_row.setSpacing(8)
        self._hotkey_edit = HotkeyEdit(self._original_config.boss_key, look_group)
        self._reset_hotkey_btn = QPushButton("恢复默认", look_group)
        self._reset_hotkey_btn.clicked.connect(lambda: self._hotkey_edit.setText("Alt+Q"))
        hotkey_row.addWidget(self._hotkey_edit, 1)
        hotkey_row.addWidget(self._reset_hotkey_btn)
        look_form.addRow("全局老板键：", hotkey_row)
        root.addWidget(look_group)

        # Footer buttons
        footer = QHBoxLayout()
        footer.addStretch(1)
        self._cancel_btn = QPushButton("取消", self)
        self._save_btn = QPushButton("保存并应用", self)
        self._save_btn.setObjectName("primaryButton")
        self._cancel_btn.clicked.connect(self.reject)
        self._save_btn.clicked.connect(self._on_save)
        footer.addWidget(self._cancel_btn)
        footer.addWidget(self._save_btn)
        root.addLayout(footer)

        # Wire live preview and summary updates
        self._salary_spin.valueChanged.connect(self._update_summary_banner)
        self._radio_fixed_days.toggled.connect(self._on_days_mode_changed)
        self._fixed_days_spin.valueChanged.connect(self._update_summary_banner)
        self._currency_combo.currentTextChanged.connect(self._update_summary_banner)
        self._week_combo.currentIndexChanged.connect(self._update_summary_banner)
        self._work_start_edit.timeChanged.connect(self._update_summary_banner)
        self._work_end_edit.timeChanged.connect(self._update_summary_banner)
        self._lunch_check.toggled.connect(self._on_lunch_toggled)
        self._lunch_start_edit.timeChanged.connect(self._update_summary_banner)
        self._lunch_end_edit.timeChanged.connect(self._update_summary_banner)
        self._opacity_slider.valueChanged.connect(self._on_opacity_slider_changed)
        self._theme_combo.currentIndexChanged.connect(self._on_theme_combo_changed)
        self._coin_anim_check.toggled.connect(self.preview_coin_animation_changed.emit)
        self._rolling_check.toggled.connect(self.preview_rolling_digits_changed.emit)
        self._sound_check.toggled.connect(self.preview_sound_enabled_changed.emit)
        self._freq_slider.valueChanged.connect(self._on_freq_slider_changed)

    def _load_from_config(self, cfg: AppConfig) -> None:
        self._salary_spin.setValue(cfg.monthly_salary)
        if cfg.work_days_mode == "calendar_weekdays":
            self._radio_calendar_days.setChecked(True)
        else:
            self._radio_fixed_days.setChecked(True)
        self._fixed_days_spin.setValue(cfg.fixed_work_days)
        self._fixed_days_spin.setEnabled(cfg.work_days_mode != "calendar_weekdays")

        self._currency_combo.setCurrentText(cfg.currency_symbol)
        dec_idx = self._decimals_combo.findData(cfg.decimals)
        self._decimals_combo.setCurrentIndex(max(0, dec_idx))

        week_idx = self._week_combo.findData(cfg.work_week_mode)
        self._week_combo.setCurrentIndex(max(0, week_idx))

        self._work_start_edit.setTime(QTime.fromString(cfg.work_start, "HH:mm"))
        self._work_end_edit.setTime(QTime.fromString(cfg.work_end, "HH:mm"))
        self._lunch_check.setChecked(cfg.lunch_enabled)
        self._lunch_start_edit.setTime(QTime.fromString(cfg.lunch_start, "HH:mm"))
        self._lunch_end_edit.setTime(QTime.fromString(cfg.lunch_end, "HH:mm"))
        self._lunch_start_edit.setEnabled(cfg.lunch_enabled)
        self._lunch_end_edit.setEnabled(cfg.lunch_enabled)

        theme_idx = self._theme_combo.findData(cfg.theme)
        self._theme_combo.setCurrentIndex(max(0, theme_idx))
        self._topmost_check.setChecked(cfg.always_on_top)
        self._autostart_check.setChecked(cfg.auto_start)
        self._coin_anim_check.setChecked(cfg.coin_animation)
        self._rolling_check.setChecked(cfg.rolling_digits)
        self._sound_check.setChecked(cfg.sound_enabled)
        self._freq_slider.setValue(cfg.refresh_interval_ms)
        self._freq_value_label.setText(f"{cfg.refresh_interval_ms / 1000.0:.2f} 秒")

        pct = int(round(cfg.opacity * 100))
        self._opacity_slider.setValue(pct)
        self._opacity_value_label.setText(f"{pct}%")
        self._hotkey_edit.setText(cfg.boss_key)

    def _build_draft_config(self) -> AppConfig:
        return AppConfig(
            monthly_salary=self._salary_spin.value(),
            work_days_mode="fixed" if self._radio_fixed_days.isChecked() else "calendar_weekdays",
            fixed_work_days=self._fixed_days_spin.value(),
            work_week_mode=str(self._week_combo.currentData() or "mon_fri"),
            work_start=self._work_start_edit.time().toString("HH:mm"),
            work_end=self._work_end_edit.time().toString("HH:mm"),
            lunch_enabled=self._lunch_check.isChecked(),
            lunch_start=self._lunch_start_edit.time().toString("HH:mm"),
            lunch_end=self._lunch_end_edit.time().toString("HH:mm"),
            currency_symbol=self._currency_combo.currentText().strip() or "¥",
            decimals=int(self._decimals_combo.currentData() or 2),
            theme=str(self._theme_combo.currentData() or "playful"),
            always_on_top=self._topmost_check.isChecked(),
            opacity=round(self._opacity_slider.value() / 100.0, 2),
            boss_key=self._hotkey_edit.text().strip() or "Alt+Q",
            coin_animation=self._coin_anim_check.isChecked(),
            rolling_digits=self._rolling_check.isChecked(),
            sound_enabled=self._sound_check.isChecked(),
            refresh_interval_ms=self._freq_slider.value(),
            auto_start=self._autostart_check.isChecked(),
            window_x=self._original_config.window_x,
            window_y=self._original_config.window_y,
        ).normalized()

    def _on_days_mode_changed(self, fixed_checked: bool) -> None:
        self._fixed_days_spin.setEnabled(fixed_checked)
        self._update_summary_banner()

    def _on_lunch_toggled(self, checked: bool) -> None:
        self._lunch_start_edit.setEnabled(checked)
        self._lunch_end_edit.setEnabled(checked)
        self._update_summary_banner()

    def _on_opacity_slider_changed(self, value: int) -> None:
        self._opacity_value_label.setText(f"{value}%")
        self.preview_opacity_changed.emit(round(value / 100.0, 2))

    def _on_freq_slider_changed(self, value: int) -> None:
        self._freq_value_label.setText(f"{value / 1000.0:.2f} 秒")
        self.preview_refresh_interval_changed.emit(value)

    def _on_theme_combo_changed(self) -> None:
        key = str(self._theme_combo.currentData() or "dark")
        self.preview_theme_changed.emit(key)

    def _update_summary_banner(self) -> None:
        draft = self._build_draft_config()
        calc = SalaryCalculator(draft)
        snap = calc.calculate(datetime.now())
        cur = draft.currency_symbol

        invalid_shift = self._work_end_edit.time() <= self._work_start_edit.time()
        if invalid_shift:
            self._schedule_warning.setText("下班时间必须晚于上班时间")
            self._schedule_warning.setVisible(True)
        elif snap.effective_work_seconds <= 0:
            self._schedule_warning.setText("扣除午休后有效工作时长为 0，请检查时间段")
            self._schedule_warning.setVisible(True)
        else:
            self._schedule_warning.setVisible(False)

        self._summary_banner.setText(
            f"计薪 {snap.work_days:g} 天 · "
            f"日薪 {cur}{snap.daily_salary:,.2f} · "
            f"时薪 {cur}{snap.hourly_salary:,.2f} · "
            f"秒薪 {cur}{snap.per_second_salary:.4f}"
        )

    def _on_save(self) -> None:
        if self._work_end_edit.time() <= self._work_start_edit.time():
            QMessageBox.warning(self, "时间设置无效", "下班时间必须晚于上班时间。")
            return

        draft = self._build_draft_config()
        calc = SalaryCalculator(draft)
        if calc.calculate(datetime.now()).effective_work_seconds <= 0:
            QMessageBox.warning(self, "工时设置无效", "扣除午休后有效工作时长必须大于 0。")
            return

        try:
            parse_hotkey(draft.boss_key)
        except ValueError as exc:
            QMessageBox.warning(self, "老板键无效", str(exc))
            return

        self._saved_config = draft
        self.accept()
