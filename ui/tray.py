"""System tray icon and menu controller."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from core.config import AppConfig
from ui.icons import create_tray_icon
from ui.themes import MENU_QSS, THEME_ORDER, get_theme


class TrayController(QObject):
    """Manages the Windows system tray icon and its context menu."""

    toggle_visibility_requested = Signal()
    theme_selected = Signal(str)
    always_on_top_toggled = Signal(bool)
    auto_start_toggled = Signal(bool)
    demo_mode_toggled = Signal(bool)
    coin_animation_toggled = Signal(bool)
    rolling_digits_toggled = Signal(bool)
    sound_enabled_toggled = Signal(bool)
    refresh_interval_selected = Signal(int)
    open_settings_requested = Signal()
    open_about_requested = Signal()
    quit_requested = Signal()

    def __init__(self, config: AppConfig, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._config = config.normalized()
        self._demo_mode = False
        self._card_visible = True

        self._tray = QSystemTrayIcon(create_tray_icon(), self)
        self._menu = QMenu()
        self._menu.setStyleSheet(MENU_QSS)

        self._toggle_action = QAction("隐藏卡片", self._menu)
        self._toggle_action.triggered.connect(self.toggle_visibility_requested.emit)
        self._menu.addAction(self._toggle_action)

        theme_menu = self._menu.addMenu("切换主题")
        self._theme_group = QActionGroup(theme_menu)
        self._theme_group.setExclusive(True)
        self._theme_actions: dict[str, QAction] = {}
        for key in THEME_ORDER:
            act = QAction(get_theme(key).display_name, theme_menu, checkable=True)
            act.triggered.connect(lambda _checked=False, k=key: self.theme_selected.emit(k))
            self._theme_group.addAction(act)
            theme_menu.addAction(act)
            self._theme_actions[key] = act

        self._pin_action = QAction("置顶显示", self._menu, checkable=True)
        self._pin_action.triggered.connect(self.always_on_top_toggled.emit)
        self._menu.addAction(self._pin_action)

        self._autostart_action = QAction("开机自动运行", self._menu, checkable=True)
        self._autostart_action.triggered.connect(self.auto_start_toggled.emit)
        self._menu.addAction(self._autostart_action)

        self._demo_action = QAction("演示预览模式", self._menu, checkable=True)
        self._demo_action.triggered.connect(self.demo_mode_toggled.emit)
        self._menu.addAction(self._demo_action)

        self._coin_anim_action = QAction("右侧动效", self._menu, checkable=True)
        self._coin_anim_action.triggered.connect(self.coin_animation_toggled.emit)
        self._menu.addAction(self._coin_anim_action)

        self._rolling_action = QAction("数字滚动", self._menu, checkable=True)
        self._rolling_action.triggered.connect(self.rolling_digits_toggled.emit)
        self._menu.addAction(self._rolling_action)

        self._sound_action = QAction("落币轻音效（耳机）", self._menu, checkable=True)
        self._sound_action.triggered.connect(self.sound_enabled_toggled.emit)
        self._menu.addAction(self._sound_action)

        freq_menu = self._menu.addMenu("跳钱频率")
        self._freq_group = QActionGroup(freq_menu)
        self._freq_group.setExclusive(True)
        self._freq_actions: dict[int, QAction] = {}
        for ms, label in (
            (100, "0.1 秒 (10次/秒)"),
            (200, "0.2 秒 (5次/秒)"),
            (500, "0.5 秒 (2次/秒)"),
            (1000, "1.0 秒 (1次/秒)"),
        ):
            act = QAction(label, freq_menu, checkable=True)
            act.triggered.connect(lambda _checked=False, v=ms: self.refresh_interval_selected.emit(v))
            self._freq_group.addAction(act)
            freq_menu.addAction(act)
            self._freq_actions[ms] = act

        self._menu.addSeparator()
        settings_action = QAction("薪资与设置...", self._menu)
        settings_action.triggered.connect(self.open_settings_requested.emit)
        self._menu.addAction(settings_action)

        about_action = QAction("关于 摸鱼薪资卡...", self._menu)
        about_action.triggered.connect(self.open_about_requested.emit)
        self._menu.addAction(about_action)

        self._menu.addSeparator()
        quit_action = QAction("退出", self._menu)
        quit_action.triggered.connect(self.quit_requested.emit)
        self._menu.addAction(quit_action)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)
        self.sync_state(self._config, card_visible=True, demo_mode=False)

    def show(self) -> None:
        self._tray.show()

    def hide(self) -> None:
        self._tray.hide()

    def sync_state(
        self,
        config: AppConfig,
        card_visible: bool | None = None,
        demo_mode: bool | None = None,
    ) -> None:
        """Synchronize tray tooltip and checkable menu items."""
        self._config = config.normalized()
        if card_visible is not None:
            self._card_visible = card_visible
        if demo_mode is not None:
            self._demo_mode = demo_mode

        self._tray.setToolTip(f"摸鱼薪资卡 ({self._config.boss_key} 隐藏/显示)")
        self._toggle_action.setText("隐藏卡片" if self._card_visible else "显示卡片")
        if self._config.theme in self._theme_actions:
            self._theme_actions[self._config.theme].setChecked(True)
        self._pin_action.setChecked(self._config.always_on_top)
        self._autostart_action.setChecked(self._config.auto_start)
        self._demo_action.setChecked(self._demo_mode)
        self._coin_anim_action.setChecked(self._config.coin_animation)
        self._rolling_action.setChecked(self._config.rolling_digits)
        self._sound_action.setChecked(self._config.sound_enabled)
        for ms, act in self._freq_actions.items():
            act.setChecked(abs(self._config.refresh_interval_ms - ms) < 40)

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.toggle_visibility_requested.emit()
