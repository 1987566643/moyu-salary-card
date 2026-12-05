"""Generate high-DPI showcase screenshots for README.md from real PySide6 widgets."""

from __future__ import annotations

from datetime import datetime
import math
import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
    QRegion,
)
from PySide6.QtWidgets import QApplication, QWidget

from core.config import AppConfig
from ui.salary_card import SalaryCard
from ui.settings_dialog import SettingsDialog
from ui.themes import get_theme

WORK_NOW = datetime(2026, 12, 4, 15, 38, 26)
OUT_DIR = ROOT / "assets" / "screenshots"

THEME_SHOWCASE_META: dict[str, dict[str, str]] = {
    "playful": {
        "index": "01",
        "title": "轻松趣味",
        "subtitle": "暖奶油卡片 · 60fps 金币落袋弹跳 · 轻点钱袋撒币",
        "bg1": "#1C140C",
        "bg2": "#110D08",
        "glow": "#F59E0B",
        "pill_bg": "#2EF59E0B",
        "pill_fg": "#FCD34D",
    },
    "pet": {
        "index": "02",
        "title": "招财萌宠",
        "subtitle": "矢量招财猫随工时切换表情 · 撸猫送爱心撒币",
        "bg1": "#201210",
        "bg2": "#120B0A",
        "glow": "#FB7185",
        "pill_bg": "#2EFB7185",
        "pill_fg": "#FDA4AF",
    },
    "cyber": {
        "index": "03",
        "title": "红盘行情",
        "subtitle": "A 股红盘终端伪装 · 实时上升红色 K 线与金库粒子",
        "bg1": "#1A0A0E",
        "bg2": "#0B0608",
        "glow": "#EF4444",
        "pill_bg": "#2EEF4444",
        "pill_fg": "#FCA5A5",
    },
    "muyu": {
        "index": "04",
        "title": "电子木鱼",
        "subtitle": "敲正上方 · 敲一下跳一次钱 · 频率可调 · 功德祝福弹幕",
        "bg1": "#230B0C",
        "bg2": "#110607",
        "glow": "#F59E0B",
        "pill_bg": "#2EF59E0B",
        "pill_fg": "#FDE047",
    },
    "stealth": {
        "index": "05",
        "title": "低调隐身",
        "subtitle": "极简低对比度状态条 · 无动画防偷窥 · Alt+Q 瞬间隐身",
        "bg1": "#12161E",
        "bg2": "#0A0D12",
        "glow": "#64748B",
        "pill_bg": "#2894A3B8",
        "pill_fg": "#CBD5E1",
    },
}


def render_widget_hi_dpi(widget: QWidget, app: QApplication, scale: float = 2.0) -> QImage:
    """Render a QWidget cleanly at `scale` resolution into a transparent ARGB32 QImage."""
    widget.show()
    app.processEvents()
    w = max(1, widget.width())
    h = max(1, widget.height())
    img = QImage(
        int(round(w * scale)),
        int(round(h * scale)),
        QImage.Format_ARGB32_Premultiplied,
    )
    img.fill(Qt.transparent)
    painter = QPainter(img)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.TextAntialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    painter.scale(scale, scale)
    widget.render(
        painter,
        QPoint(0, 0),
        QRegion(),
        QWidget.RenderFlag.DrawWindowBackground | QWidget.RenderFlag.DrawChildren,
    )
    painter.end()
    return img


def build_staged_card(app: QApplication, theme_key: str) -> SalaryCard:
    """Create a SalaryCard staged in active working hours with photogenic animation."""
    cfg = AppConfig(
        monthly_salary=18000.0,
        theme=theme_key,
        opacity=1.0,
        always_on_top=False,
        coin_animation=True,
        rolling_digits=True,
        sound_enabled=False,
        refresh_interval_ms=500 if theme_key == "muyu" else 400,
    )
    card = SalaryCard(cfg)
    card._tick_timer.stop()
    card.apply_theme(theme_key)
    card.refresh_snapshot(trigger_anim=False, now=WORK_NOW)
    card.prepare_preview_animation()
    if theme_key == "muyu" and card._stage._toasts:
        card._stage._toasts[0].text = "功德 +1"
        card._stage.update()
    elif theme_key == "playful" and card._stage._toasts:
        card._stage._toasts[0].y = 14.0
        card._stage.update()
    card.show()
    app.processEvents()
    return card


def _draw_backdrop(
    painter: QPainter,
    width: int,
    height: int,
    bg1: str,
    bg2: str,
    glow_hex: str,
    draw_grid: bool = True,
) -> None:
    grad = QLinearGradient(0, 0, width, height)
    grad.setColorAt(0.0, QColor(bg1))
    grad.setColorAt(1.0, QColor(bg2))
    painter.fillRect(0, 0, width, height, grad)

    # Ambient radial glow
    glow = QColor(glow_hex)
    rg = QRadialGradient(QPointF(width * 0.52, height * 0.56), max(width, height) * 0.55)
    c_mid = QColor(glow)
    c_mid.setAlpha(46)
    c_edge = QColor(glow)
    c_edge.setAlpha(0)
    rg.setColorAt(0.0, c_mid)
    rg.setColorAt(1.0, c_edge)
    painter.fillRect(0, 0, width, height, rg)

    if draw_grid:
        painter.setPen(QPen(QColor(255, 255, 255, 11), 1.0))
        step = 32
        for x in range(step, width, step):
            for y in range(step, height, step):
                painter.drawPoint(x, y)

    # Subtle inner border
    painter.setPen(QPen(QColor(255, 255, 255, 24), 1.5))
    painter.setBrush(Qt.NoBrush)
    painter.drawRoundedRect(QRectF(1.0, 1.0, width - 2.0, height - 2.0), 18, 18)


def _draw_pill(
    painter: QPainter,
    x: float,
    y: float,
    text: str,
    bg_hex: str,
    fg_hex: str,
    font_px: int = 13,
    pad_x: float = 12.0,
    height: float = 28.0,
) -> float:
    font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    font.setPixelSize(font_px)
    painter.setFont(font)
    w = painter.fontMetrics().horizontalAdvance(text) + pad_x * 2.0
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(bg_hex))
    painter.drawRoundedRect(QRectF(x, y, w, height), height / 2.0, height / 2.0)
    painter.setPen(QColor(fg_hex))
    painter.drawText(QRectF(x, y, w, height), Qt.AlignCenter, text)
    return w


def render_theme_card_showcase(app: QApplication, theme_key: str) -> None:
    meta = THEME_SHOWCASE_META[theme_key]
    W, H = 960, 440
    canvas = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.transparent)

    p = QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    _draw_backdrop(p, W, H, meta["bg1"], meta["bg2"], meta["glow"])

    # Header pill + subtitle
    pill_w = _draw_pill(
        p,
        36,
        28,
        f"{meta['index']} · {meta['title']}",
        meta["pill_bg"],
        meta["pill_fg"],
        font_px=14,
        pad_x=14,
        height=30,
    )
    sub_font = QFont("Microsoft YaHei UI")
    sub_font.setPixelSize(15)
    p.setFont(sub_font)
    p.setPen(QColor(226, 232, 240, 210))
    p.drawText(
        QRectF(36 + pill_w + 14, 28, W - (36 + pill_w + 50), 30),
        Qt.AlignLeft | Qt.AlignVCenter,
        meta["subtitle"],
    )

    card = build_staged_card(app, theme_key)
    scale = 2.0 if theme_key != "stealth" else 2.4
    card_img = render_widget_hi_dpi(card, app, scale=scale)
    card.close()

    if theme_key == "stealth":
        # Frame stealth card inside a sleek dark desktop IDE mockup area
        mock_rect = QRectF(95, 92, W - 190, H - 134)
        p.setPen(QPen(QColor(255, 255, 255, 22), 1.2))
        p.setBrush(QColor(17, 21, 29, 220))
        p.drawRoundedRect(mock_rect, 14, 14)

        # Fake titlebar dots & muted code lines on the left
        for i, col in enumerate(("#475569", "#475569", "#475569")):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(col))
            p.drawEllipse(QPointF(mock_rect.left() + 20 + i * 14, mock_rect.top() + 18), 4.0, 4.0)

        code_widths = [240, 340, 190, 310, 270, 210, 295]
        for idx, cw in enumerate(code_widths):
            cy = mock_rect.top() + 52 + idx * 32
            p.setBrush(QColor(148, 163, 184, 34 if idx % 2 == 0 else 22))
            p.drawRoundedRect(QRectF(mock_rect.left() + 28, cy, cw, 11), 5, 5)

        # Dock stealth card cleanly at top-right of the mock window
        cx = mock_rect.right() - card_img.width() - 22
        cy = mock_rect.top() + 22
        p.drawImage(QPointF(cx, cy), card_img)

        hint_font = QFont("Microsoft YaHei UI")
        hint_font.setPixelSize(13)
        p.setFont(hint_font)
        p.setPen(QColor(148, 163, 184, 190))
        p.drawText(
            QRectF(mock_rect.left(), mock_rect.bottom() - 42, mock_rect.width() - 24, 28),
            Qt.AlignRight | Qt.AlignVCenter,
            "贴边停靠桌面角落 · 按 Alt + Q 一键隐身且不弹通知",
        )
    else:
        cx = (W - card_img.width()) / 2.0
        cy = 68 + (H - 68 - card_img.height()) / 2.0
        p.drawImage(QPointF(cx, cy), card_img)

    p.end()
    canvas.save(str(OUT_DIR / f"theme_{theme_key}.png"))


def render_settings_showcase(app: QApplication) -> None:
    cfg = AppConfig(monthly_salary=18000.0, theme="playful", opacity=0.96, always_on_top=False)
    dlg = SettingsDialog(cfg)
    dlg.show()
    app.processEvents()
    hint = dlg.sizeHint()
    dlg.setFixedWidth(max(dlg.width(), hint.width() + 56, 520))
    dlg.adjustSize()
    app.processEvents()
    dlg_img = render_widget_hi_dpi(dlg, app, scale=1.5)
    dlg.close()

    pad = 44
    W = dlg_img.width() + pad * 2
    H = dlg_img.height() + pad * 2 + 44
    canvas = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.transparent)

    p = QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    _draw_backdrop(p, W, H, "#161B26", "#0D1017", "#E8C067")
    pw = _draw_pill(
        p,
        pad,
        22,
        "SETTINGS · 参数与交互配置",
        "#2EE8C067",
        "#FDE68A",
        font_px=13,
        pad_x=12,
        height=28,
    )
    sub_font = QFont("Microsoft YaHei UI")
    sub_font.setPixelSize(14)
    p.setFont(sub_font)
    p.setPen(QColor(203, 213, 225, 200))
    p.drawText(
        QRectF(pad + pw + 12, 22, W - (pad * 2 + pw + 12), 28),
        Qt.AlignLeft | Qt.AlignVCenter,
        "支持实时预览主题 / 跳钱频率 / 透明度 / 老板键与开机自启",
    )
    p.drawImage(QPointF(pad, 62), dlg_img)
    p.end()
    canvas.save(str(OUT_DIR / "settings_dialog.png"))


def render_overview_banner(app: QApplication) -> None:
    W, H = 1440, 760
    canvas = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.transparent)

    p = QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    _draw_backdrop(p, W, H, "#141824", "#090B11", "#F59E0B")

    # Extra crimson accent glow on top-right
    rg2 = QRadialGradient(QPointF(W * 0.85, H * 0.25), 420)
    rg2.setColorAt(0.0, QColor(239, 68, 68, 36))
    rg2.setColorAt(1.0, QColor(239, 68, 68, 0))
    p.fillRect(0, 0, W, H, rg2)

    # Header block
    _draw_pill(
        p,
        56,
        36,
        "WINDOWS DESKTOP WIDGET · PYSIDE6 · MIT",
        "#2AF59E0B",
        "#FDE68A",
        font_px=12,
        pad_x=14,
        height=26,
    )

    title_font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    title_font.setPixelSize(38)
    p.setFont(title_font)
    p.setPen(QColor("#F8FAFC"))
    p.drawText(QRectF(56, 72, 920, 50), Qt.AlignLeft | Qt.AlignVCenter, "摸鱼薪资卡 · 5 大桌面动效模式")

    sub_font = QFont("Microsoft YaHei UI")
    sub_font.setPixelSize(17)
    p.setFont(sub_font)
    p.setPen(QColor(203, 213, 225, 210))
    p.drawText(
        QRectF(56, 124, 980, 28),
        Qt.AlignLeft | Qt.AlignVCenter,
        "每秒实时进账看得见  ·  0.1s–1.0s 可调跳钱频率  ·  Alt+Q 全局老板键一键隐身  ·  纯本地零联网",
    )

    # Render Row 1: playful, pet, cyber
    row1_keys = ("playful", "pet", "cyber")
    row1_centers = (255, 720, 1185)
    for key, cx in zip(row1_keys, row1_centers):
        card = build_staged_card(app, key)
        img = render_widget_hi_dpi(card, app, scale=1.18)
        card.close()
        x = cx - img.width() / 2.0
        y = 198.0
        p.drawImage(QPointF(x, y), img)

        meta = THEME_SHOWCASE_META[key]
        lbl_font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
        lbl_font.setPixelSize(14)
        p.setFont(lbl_font)
        p.setPen(QColor(meta["pill_fg"]))
        p.drawText(
            QRectF(cx - 180, y + img.height() + 8, 360, 24),
            Qt.AlignCenter,
            f"{meta['index']} · {meta['title']}",
        )

    # Render Row 2: muyu (left) + stealth dock preview (right)
    muyu_card = build_staged_card(app, "muyu")
    muyu_img = render_widget_hi_dpi(muyu_card, app, scale=1.22)
    muyu_card.close()
    mx = 460.0 - muyu_img.width() / 2.0
    my = 456.0
    p.drawImage(QPointF(mx, my), muyu_img)
    lbl_font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    lbl_font.setPixelSize(14)
    p.setFont(lbl_font)
    p.setPen(QColor(THEME_SHOWCASE_META["muyu"]["pill_fg"]))
    p.drawText(
        QRectF(460 - 180, my + muyu_img.height() + 8, 360, 24),
        Qt.AlignCenter,
        "04 · 电子木鱼",
    )

    # Stealth preview container on right
    stealth_box = QRectF(770, 464, 420, 174)
    p.setPen(QPen(QColor(255, 255, 255, 26), 1.2))
    p.setBrush(QColor(18, 22, 31, 215))
    p.drawRoundedRect(stealth_box, 14, 14)
    for idx, cw in enumerate((180, 250, 150)):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(148, 163, 184, 28))
        p.drawRoundedRect(QRectF(stealth_box.left() + 22, stealth_box.top() + 26 + idx * 24, cw, 9), 4, 4)

    stealth_card = build_staged_card(app, "stealth")
    stealth_img = render_widget_hi_dpi(stealth_card, app, scale=1.45)
    stealth_card.close()
    sx = stealth_box.right() - stealth_img.width() - 18
    sy = stealth_box.bottom() - stealth_img.height() - 16
    p.drawImage(QPointF(sx, sy), stealth_img)

    p.setFont(lbl_font)
    p.setPen(QColor(THEME_SHOWCASE_META["stealth"]["pill_fg"]))
    p.drawText(
        QRectF(stealth_box.center().x() - 180, my + muyu_img.height() + 8, 360, 24),
        Qt.AlignCenter,
        "05 · 低调隐身（极简窄条防偷窥）",
    )

    # Footer bar
    foot_font = QFont("Microsoft YaHei UI")
    foot_font.setPixelSize(13)
    p.setFont(foot_font)
    p.setPen(QColor(148, 163, 184, 180))
    p.drawText(
        QRectF(56, H - 46, W - 112, 26),
        Qt.AlignCenter,
        "支持机械数字滚动 · 耳机轻音效 · 双休/单休/工作日计薪 · 免费开源 github.com/1987566643/moyu-salary-card",
    )

    p.end()
    canvas.save(str(OUT_DIR / "overview_banner.png"))


def load_windows_fonts(app: QApplication) -> None:
    """Register Windows UI & monospace fonts explicitly for Qt offscreen rendering."""
    font_files = (
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
    )
    for font_path in font_files:
        if os.path.exists(font_path):
            QFontDatabase.addApplicationFont(font_path)
    if "Cascadia Mono" not in QFontDatabase.families():
        QFont.insertSubstitution("Cascadia Mono", "Consolas")
    app.setFont(QFont("Microsoft YaHei UI"))


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    load_windows_fonts(app)
    for key in ("playful", "pet", "cyber", "muyu", "stealth"):
        render_theme_card_showcase(app, key)
    render_settings_showcase(app)
    render_overview_banner(app)
    print(f"Generated showcase screenshots in {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
