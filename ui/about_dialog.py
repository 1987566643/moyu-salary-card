"""About dialog with app identity, shortcuts, config folder shortcut, and GitHub link."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.config import get_config_path
from core.meta import APP_DESCRIPTION, APP_NAME, APP_VERSION, LICENSE_NAME, REPO_URL
from ui.icons import create_tray_icon
from ui.themes import SETTINGS_DIALOG_QSS


class AboutDialog(QDialog):
    """Modal About dialog showing version, shortcuts, config folder, and repo URL."""

    def __init__(self, always_on_top: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"关于 {APP_NAME}")
        self.setModal(True)
        self.setFixedWidth(400)
        if always_on_top:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self.setStyleSheet(SETTINGS_DIALOG_QSS)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(14)

        # Header row: icon + title + version pill + description
        header = QHBoxLayout()
        header.setSpacing(14)

        icon_label = QLabel(self)
        icon_label.setPixmap(create_tray_icon(64).pixmap(64, 64))
        icon_label.setFixedSize(64, 64)
        header.addWidget(icon_label, 0, Qt.AlignTop)

        title_col = QVBoxLayout()
        title_col.setSpacing(5)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        name_label = QLabel(APP_NAME, self)
        name_label.setStyleSheet("font-size: 18px; font-weight: 700; color: #F8FAFC;")
        version_label = QLabel(f"v{APP_VERSION}", self)
        version_label.setStyleSheet(
            "background-color: #2A251B; color: #E8C067; border: 1px solid #6E5826; "
            "border-radius: 6px; padding: 1px 7px; font-size: 11px; font-weight: 700;"
        )
        title_row.addWidget(name_label)
        title_row.addWidget(version_label)
        title_row.addStretch(1)
        title_col.addLayout(title_row)

        desc_label = QLabel(APP_DESCRIPTION, self)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #9CA6B8; font-size: 12px; line-height: 1.45;")
        title_col.addWidget(desc_label)
        header.addLayout(title_col, 1)
        root.addLayout(header)

        # Shortcuts & tips card
        tips_box = QFrame(self)
        tips_box.setStyleSheet(
            "QFrame { background-color: #1B1F2B; border: 1px solid #2A3042; border-radius: 10px; }"
        )
        tips_layout = QVBoxLayout(tips_box)
        tips_layout.setContentsMargins(14, 12, 14, 12)
        tips_layout.setSpacing(6)

        tips_title = QLabel("常用操作与隐私说明", tips_box)
        tips_title.setStyleSheet("color: #E8C067; font-weight: 600; font-size: 12px; border: none;")
        tips_layout.addWidget(tips_title)

        tips_text = QLabel(
            "• 左键拖拽：自由移动并吸附屏幕边缘\n"
            "• Ctrl + 滚轮：快速调节卡片透明度\n"
            "• 轻点右侧动效：触发招财猫 / 木鱼 / 撒币互动\n"
            "• 全局老板键（默认 Alt+Q）：瞬间隐藏或恢复显示\n"
            f"• 开源协议：{LICENSE_NAME}（所有薪资数据仅保存于本地）",
            tips_box,
        )
        tips_text.setStyleSheet("color: #CBD5E1; font-size: 12px; border: none;")
        tips_layout.addWidget(tips_text)
        root.addWidget(tips_box)

        # Footer buttons
        footer = QHBoxLayout()
        footer.setSpacing(8)

        open_cfg_btn = QPushButton("打开配置目录", self)
        open_cfg_btn.clicked.connect(self._open_config_dir)

        github_btn = QPushButton("GitHub 开源主页", self)
        github_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(REPO_URL)))

        close_btn = QPushButton("关闭", self)
        close_btn.setObjectName("primaryButton")
        close_btn.clicked.connect(self.accept)

        footer.addWidget(open_cfg_btn)
        footer.addWidget(github_btn)
        footer.addStretch(1)
        footer.addWidget(close_btn)
        root.addLayout(footer)

    @staticmethod
    def _open_config_dir() -> None:
        cfg_dir = get_config_path().parent
        cfg_dir.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(cfg_dir)))
