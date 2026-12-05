"""Application entry point for Moyu Salary Card (摸鱼薪资卡)."""

from __future__ import annotations

import argparse
import ctypes
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import sys
import traceback

from PySide6.QtCore import QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox

from core.autostart import is_autostart_enabled, set_autostart_enabled
from core.config import AppConfig, get_config_path, load_config, save_config
from core.hotkey import GlobalHotkeyManager
from core.meta import APP_AUMID, APP_ID, APP_NAME, APP_VERSION
from ui.about_dialog import AboutDialog
from ui.icons import create_tray_icon
from ui.salary_card import SalaryCard
from ui.settings_dialog import SettingsDialog
from ui.themes import THEME_ORDER
from ui.tray import TrayController

SINGLE_INSTANCE_KEY = "MoyuSalaryCard_SingleInstance_v1"


def _set_windows_app_user_model_id() -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_AUMID)
    except Exception:
        pass


def _install_crash_logger() -> None:
    default_hook = sys.excepthook

    def _hook(exc_type, exc_value, exc_tb) -> None:
        try:
            log_path = get_config_path().parent / "error.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(f"[{stamp}] Unhandled exception:\n{tb_text}\n")
        except Exception:
            pass
        if default_hook is not None:
            default_hook(exc_type, exc_value, exc_tb)

    sys.excepthook = _hook


class MoyuAppController:
    """Coordinates card, tray, settings dialog, config persistence, and Boss Key."""

    def __init__(self, app: QApplication, demo_mode: bool = False) -> None:
        self.app = app
        self.config: AppConfig = load_config()
        self.config.auto_start = is_autostart_enabled()
        self.card = SalaryCard(self.config)
        self.tray = TrayController(self.config)
        self.hotkey = GlobalHotkeyManager()
        self._settings_dialog: SettingsDialog | None = None

        if demo_mode:
            self.card.set_demo_mode(True)

        self._wire_signals()
        self._register_initial_hotkey()

        self.tray.show()
        self.card.show()
        self.tray.sync_state(
            self.config,
            card_visible=True,
            demo_mode=self.card.is_demo_mode,
        )

    def _wire_signals(self) -> None:
        self.card.theme_changed.connect(self._on_theme_changed)
        self.card.always_on_top_changed.connect(self._on_topmost_changed)
        self.card.opacity_changed.connect(self._on_opacity_changed)
        self.card.position_changed.connect(self._on_position_changed)
        self.card.demo_mode_changed.connect(self._on_demo_mode_changed)
        self.card.coin_animation_changed.connect(self._on_coin_animation_changed)
        self.card.rolling_digits_changed.connect(self._on_rolling_digits_changed)
        self.card.sound_enabled_changed.connect(self._on_sound_enabled_changed)
        self.card.refresh_interval_changed.connect(self._on_refresh_interval_changed)
        self.card.auto_start_changed.connect(self._on_auto_start_toggled)
        self.card.open_settings_requested.connect(self.open_settings)
        self.card.open_about_requested.connect(self.open_about)
        self.card.hide_requested.connect(self.hide_card)
        self.card.quit_requested.connect(self.quit_app)

        self.tray.toggle_visibility_requested.connect(self.toggle_card_visibility)
        self.tray.theme_selected.connect(self._on_tray_theme_selected)
        self.tray.always_on_top_toggled.connect(self._on_tray_topmost_toggled)
        self.tray.auto_start_toggled.connect(self._on_auto_start_toggled)
        self.tray.demo_mode_toggled.connect(self.card.set_demo_mode)
        self.tray.coin_animation_toggled.connect(self.card.set_coin_animation_enabled)
        self.tray.rolling_digits_toggled.connect(self.card.set_rolling_digits_enabled)
        self.tray.sound_enabled_toggled.connect(self.card.set_sound_enabled)
        self.tray.refresh_interval_selected.connect(self.card.set_refresh_interval_ms)
        self.tray.open_settings_requested.connect(self.open_settings)
        self.tray.open_about_requested.connect(self.open_about)
        self.tray.quit_requested.connect(self.quit_app)

        self.hotkey.triggered.connect(self.toggle_card_visibility)
        self.app.aboutToQuit.connect(self._on_about_to_quit)

    def _register_initial_hotkey(self) -> None:
        ok, err = self.hotkey.register(self.config.boss_key)
        if not ok and err:
            QTimer.singleShot(
                400,
                lambda: QMessageBox.warning(
                    self.card,
                    "老板键注册失败",
                    f"{err}\n\n你可以在「设置」中修改全局老板键。",
                ),
            )

    def toggle_card_visibility(self) -> None:
        if self.card.isVisible():
            self.hide_card()
        else:
            self.show_card()

    def hide_card(self) -> None:
        self.card.hide()
        self.tray.sync_state(self.config, card_visible=False)

    def show_card(self) -> None:
        self.card.show()
        self.card.raise_()
        self.card.apply_config(self.config, reposition=False)
        self.tray.sync_state(self.config, card_visible=True)

    def _on_theme_changed(self, theme_key: str) -> None:
        self.config.theme = theme_key
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_tray_theme_selected(self, theme_key: str) -> None:
        self.card.apply_theme(theme_key)
        self.config.theme = theme_key
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_topmost_changed(self, enabled: bool) -> None:
        self.config.always_on_top = enabled
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_tray_topmost_toggled(self, enabled: bool) -> None:
        self.config.always_on_top = enabled
        self.card.apply_config(self.config, reposition=False)
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_opacity_changed(self, opacity: float) -> None:
        self.config.opacity = opacity
        save_config(self.config)

    def _on_position_changed(self, x: int, y: int) -> None:
        self.config.window_x = x
        self.config.window_y = y
        save_config(self.config)

    def _on_demo_mode_changed(self, enabled: bool) -> None:
        self.tray.sync_state(self.config, demo_mode=enabled)

    def _on_coin_animation_changed(self, enabled: bool) -> None:
        self.config.coin_animation = enabled
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_rolling_digits_changed(self, enabled: bool) -> None:
        self.config.rolling_digits = enabled
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_sound_enabled_changed(self, enabled: bool) -> None:
        self.config.sound_enabled = enabled
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_refresh_interval_changed(self, interval_ms: int) -> None:
        self.config.refresh_interval_ms = interval_ms
        save_config(self.config)
        self.tray.sync_state(self.config)

    def _on_auto_start_toggled(self, enabled: bool) -> None:
        ok, err = set_autostart_enabled(enabled)
        if not ok:
            QMessageBox.warning(self.card, "开机自启设置失败", err)
            self.card.set_auto_start_checked(self.config.auto_start)
            self.tray.sync_state(self.config)
            return
        self.config.auto_start = enabled
        self.card.set_auto_start_checked(enabled)
        save_config(self.config)
        self.tray.sync_state(self.config)

    def open_settings(self) -> None:
        if self._settings_dialog is not None and self._settings_dialog.isVisible():
            self._settings_dialog.raise_()
            self._settings_dialog.activateWindow()
            return

        if not self.card.isVisible():
            self.show_card()

        saved_before = replace(self.config)
        dlg = SettingsDialog(self.config, parent=self.card)
        self._settings_dialog = dlg

        dlg.preview_opacity_changed.connect(self.card.setWindowOpacity)
        dlg.preview_theme_changed.connect(self.card.apply_theme)
        dlg.preview_coin_animation_changed.connect(self.card.set_coin_animation_enabled)
        dlg.preview_rolling_digits_changed.connect(self.card.set_rolling_digits_enabled)
        dlg.preview_sound_enabled_changed.connect(self.card.set_sound_enabled)
        dlg.preview_refresh_interval_changed.connect(self.card.set_refresh_interval_ms)

        accepted = dlg.exec() == SettingsDialog.Accepted
        self._settings_dialog = None

        if not accepted or dlg.saved_config is None:
            self.card.apply_config(saved_before, reposition=False)
            self.tray.sync_state(saved_before)
            return

        new_cfg = dlg.saved_config
        if new_cfg.auto_start != saved_before.auto_start:
            ok, err = set_autostart_enabled(new_cfg.auto_start)
            if not ok:
                QMessageBox.warning(self.card, "开机自启设置失败", err)
                new_cfg.auto_start = saved_before.auto_start

        if new_cfg.boss_key != saved_before.boss_key or not self.hotkey.is_registered:
            ok, err = self.hotkey.register(new_cfg.boss_key)
            if not ok:
                QMessageBox.warning(
                    self.card,
                    "老板键注册失败",
                    f"{err}\n将保留原老板键 {saved_before.boss_key}。",
                )
                new_cfg.boss_key = saved_before.boss_key
                self.hotkey.register(saved_before.boss_key)

        self.config = new_cfg
        save_config(self.config)
        self.card.apply_config(self.config, reposition=False)
        self.tray.sync_state(self.config)

    def open_about(self) -> None:
        if not self.card.isVisible():
            self.show_card()
        dlg = AboutDialog(always_on_top=self.config.always_on_top, parent=self.card)
        dlg.exec()

    def _on_about_to_quit(self) -> None:
        self.hotkey.cleanup()
        self.tray.hide()

    def quit_app(self) -> None:
        self.hotkey.cleanup()
        self.tray.hide()
        self.app.quit()


def _notify_running_instance() -> bool:
    """Try to wake an existing instance; return True if one is running."""
    sock = QLocalSocket()
    sock.connectToServer(SINGLE_INSTANCE_KEY)
    if sock.waitForConnected(250):
        sock.write(b"SHOW")
        sock.flush()
        sock.waitForBytesWritten(250)
        sock.disconnectFromServer()
        return True
    return False


def _start_instance_server(controller: MoyuAppController) -> QLocalServer:
    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
    server = QLocalServer(controller.app)
    server.listen(SINGLE_INSTANCE_KEY)

    def _on_new_connection() -> None:
        conn = server.nextPendingConnection()
        if conn is None:
            return
        conn.waitForReadyRead(150)
        conn.readAll()
        conn.close()
        conn.deleteLater()
        controller.show_card()

    server.newConnection.connect(_on_new_connection)
    return server


def _render_screenshots(app: QApplication, output_dir: Path, demo_mode: bool) -> int:
    """Render all card themes + settings dialog to PNG files for verification."""
    output_dir.mkdir(parents=True, exist_ok=True)
    cfg = AppConfig(
        monthly_salary=15000.0,
        theme="playful",
        opacity=0.96,
        always_on_top=False,
    )
    card = SalaryCard(cfg)
    if demo_mode:
        card.set_demo_mode(True)

    for theme_key in THEME_ORDER:
        card.apply_theme(theme_key)
        card.refresh_snapshot(trigger_anim=False)
        card.prepare_preview_animation()
        card.show()
        app.processEvents()
        pixmap = card.grab()
        pixmap.save(str(output_dir / f"card_{theme_key}.png"))

    card.hide()
    dlg = SettingsDialog(cfg)
    dlg.show()
    app.processEvents()
    dlg.grab().save(str(output_dir / "settings_dialog.png"))
    dlg.close()

    about_dlg = AboutDialog(always_on_top=False)
    about_dlg.show()
    app.processEvents()
    about_dlg.grab().save(str(output_dir / "about_dialog.png"))
    about_dlg.close()
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument("--demo", action="store_true", help="启动演示预览模式")
    parser.add_argument(
        "--screenshot-dir",
        type=Path,
        default=None,
        help="渲染各主题与设置界面截图到指定目录后退出",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    _set_windows_app_user_model_id()
    _install_crash_logger()
    args = parse_args(sys.argv[1:] if argv is None else argv)

    app = QApplication(sys.argv if argv is None else [APP_ID, *argv])
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(APP_ID)
    app.setWindowIcon(create_tray_icon())

    if args.screenshot_dir is not None:
        return _render_screenshots(app, args.screenshot_dir, demo_mode=args.demo)

    app.setQuitOnLastWindowClosed(False)
    if _notify_running_instance():
        return 0

    controller = MoyuAppController(app, demo_mode=args.demo)
    _server = _start_instance_server(controller)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
