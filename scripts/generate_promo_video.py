"""Generate a 1080p 30fps promotional MP4 video with synced stereo audio."""

from __future__ import annotations

from datetime import datetime, timedelta
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import wave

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

WIDTH = 1920
HEIGHT = 1080
FPS = 30
DURATION_SEC = 26.0
TOTAL_FRAMES = int(round(DURATION_SEC * FPS))
SAMPLE_RATE = 44100

PROMO_DIR = ROOT / "promo"
OUTPUT_MP4 = PROMO_DIR / "moyu-salary-card-promo.mp4"
TEMP_WAV = PROMO_DIR / "_soundtrack.wav"

BASE_WORK_TIME = datetime(2026, 12, 4, 15, 38, 12)


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
    u = clamp01(t)
    return QColor(
        int(lerp(c1.red(), c2.red(), u)),
        int(lerp(c1.green(), c2.green(), u)),
        int(lerp(c1.blue(), c2.blue(), u)),
        int(lerp(c1.alpha(), c2.alpha(), u)),
    )


def ease_out_cubic(t: float) -> float:
    u = clamp01(t)
    return 1.0 - (1.0 - u) ** 3


def ease_in_out_cubic(t: float) -> float:
    u = clamp01(t)
    if u < 0.5:
        return 4.0 * u * u * u
    return 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def ease_out_back(t: float) -> float:
    u = clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)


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


def resolve_ffmpeg_exe() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def render_widget_hi_dpi(widget: QWidget, app: QApplication, scale: float) -> QImage:
    """Render a QWidget cleanly at `scale` resolution into a transparent QImage."""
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


class CardSim:
    """Deterministic simulation wrapper around a real SalaryCard widget."""

    def __init__(self, app: QApplication, theme_key: str, interval_ms: int) -> None:
        self.app = app
        self.theme_key = theme_key
        self.interval_sec = interval_ms / 1000.0
        cfg = AppConfig(
            monthly_salary=18000.0,
            theme=theme_key,
            opacity=1.0,
            always_on_top=False,
            coin_animation=True,
            rolling_digits=True,
            sound_enabled=False,
            refresh_interval_ms=interval_ms,
        )
        self.card = SalaryCard(cfg)
        self.card._tick_timer.stop()
        self.card.apply_theme(theme_key)
        self.sim_elapsed = 0.0
        self.next_tick_at = 0.25
        self.card.refresh_snapshot(trigger_anim=False, now=BASE_WORK_TIME)
        self.card.show()
        app.processEvents()

    def step(
        self,
        dt: float,
        active: bool,
        global_t: float,
        sfx_events: list[tuple[str, float]],
    ) -> None:
        if active:
            self.sim_elapsed += dt
            while self.sim_elapsed >= self.next_tick_at:
                self.next_tick_at += self.interval_sec
                now_dt = BASE_WORK_TIME + timedelta(seconds=self.sim_elapsed)
                self.card.refresh_snapshot(trigger_anim=True, now=now_dt)
                if self.theme_key == "muyu":
                    sfx_events.append(("muyu", global_t))
                elif self.theme_key in ("playful", "pet", "cyber"):
                    sfx_events.append(("coin", global_t + 0.25))

        self.card._amount_widget.advance(dt)
        self.card._stage.advance(dt)
        self.card.update()

    def poke(self, global_t: float, sfx_events: list[tuple[str, float]]) -> None:
        kind = self.card._stage.trigger_poke()
        if kind == "muyu":
            self.sim_elapsed += max(0.25, self.interval_sec * 0.5)
            self.card.refresh_amount_for_knock(BASE_WORK_TIME + timedelta(seconds=self.sim_elapsed))
            sfx_events.append(("muyu", global_t))
        else:
            sfx_events.append(("coin", global_t + 0.24))


def draw_pill(
    p: QPainter,
    x: float,
    y: float,
    text: str,
    bg: QColor,
    fg: QColor,
    font_px: int = 20,
    pad_x: float = 20.0,
    height: float = 42.0,
    border: QColor | None = None,
) -> float:
    font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    font.setPixelSize(font_px)
    p.setFont(font)
    w = p.fontMetrics().horizontalAdvance(text) + pad_x * 2.0
    p.setPen(QPen(border, 1.5) if border is not None else Qt.NoPen)
    p.setBrush(bg)
    p.drawRoundedRect(QRectF(x, y, w, height), height / 2.0, height / 2.0)
    p.setPen(fg)
    p.drawText(QRectF(x, y, w, height), Qt.AlignCenter, text)
    return w


def draw_emblem_coin_bag(p: QPainter, cx: float, cy: float, size: float) -> None:
    """Draw a high-resolution glowing vector coin-bag emblem matching assets/icon.svg."""
    p.save()
    p.translate(cx, cy)
    scale = size / 128.0
    p.scale(scale, scale)
    p.translate(-64.0, -64.0)

    # Rounded dark-amber emblem badge
    bg = QLinearGradient(12, 12, 116, 116)
    bg.setColorAt(0.0, QColor("#2D2114"))
    bg.setColorAt(1.0, QColor("#18120B"))
    p.setPen(QPen(QColor("#F59E0B"), 2.5))
    p.setBrush(bg)
    p.drawRoundedRect(QRectF(8, 8, 112, 112), 28, 28)

    # Bag body
    bag_grad = QLinearGradient(64, 38, 64, 108)
    bag_grad.setColorAt(0.0, QColor("#FDE68A"))
    bag_grad.setColorAt(0.5, QColor("#F59E0B"))
    bag_grad.setColorAt(1.0, QColor("#B45309"))
    bag = QPainterPath()
    bag.moveTo(46, 44)
    bag.cubicTo(30, 56, 26, 86, 36, 98)
    bag.cubicTo(45, 107, 83, 107, 92, 98)
    bag.cubicTo(102, 86, 98, 56, 82, 44)
    bag.closeSubpath()
    p.setPen(QPen(QColor("#92400E"), 2.5))
    p.setBrush(bag_grad)
    p.drawPath(bag)

    # Ruffled pouch top
    top = QPainterPath()
    top.moveTo(44, 44)
    top.quadTo(40, 31, 51, 31)
    top.quadTo(64, 34, 77, 31)
    top.quadTo(88, 31, 84, 44)
    top.closeSubpath()
    p.drawPath(top)

    # Red ribbon & bow
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#EF4444"))
    p.drawRoundedRect(QRectF(42, 41, 44, 6), 3, 3)

    # Floating gold coin above bag
    coin_g = QLinearGradient(54, 15, 74, 35)
    coin_g.setColorAt(0.0, QColor("#FEF08A"))
    coin_g.setColorAt(1.0, QColor("#D97706"))
    p.setPen(QPen(QColor("#B45309"), 2.0))
    p.setBrush(coin_g)
    p.drawEllipse(QPointF(64, 24), 10, 10)

    # Currency symbol on bag
    f = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    f.setPixelSize(30)
    p.setFont(f)
    p.setPen(QColor("#78350F"))
    p.drawText(QRectF(36, 56, 56, 40), Qt.AlignCenter, "¥")
    p.restore()


def draw_cursor(p: QPainter, x: float, y: float, press: float = 0.0) -> None:
    """Draw a crisp pointer cursor with optional click press scale."""
    p.save()
    p.translate(x, y)
    sc = 1.0 - 0.16 * clamp01(press)
    p.scale(sc, sc)

    arrow = QPainterPath()
    arrow.moveTo(0, 0)
    arrow.lineTo(0, 34)
    arrow.lineTo(9, 26)
    arrow.lineTo(16, 40)
    arrow.lineTo(22, 37)
    arrow.lineTo(15, 23)
    arrow.lineTo(26, 22)
    arrow.closeSubpath()

    # Soft shadow
    p.save()
    p.translate(2, 3)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(0, 0, 0, 130))
    p.drawPath(arrow)
    p.restore()

    p.setPen(QPen(QColor("#0F172A"), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor("#FFFFFF"))
    p.drawPath(arrow)
    p.restore()


def draw_keycap(
    p: QPainter,
    cx: float,
    cy: float,
    w: float,
    h: float,
    label: str,
    pressed: float,
    accent: QColor,
) -> None:
    """Draw a sleek tactile glass keycap."""
    y_off = 5.0 * clamp01(pressed)
    rect = QRectF(cx - w / 2.0, cy - h / 2.0 + y_off, w, h)

    # Key base depth
    if pressed < 0.9:
        base = QRectF(rect.left(), rect.top() + 6.0 * (1.0 - pressed), w, h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(15, 23, 42, 230))
        p.drawRoundedRect(base, 14, 14)

    bg = lerp_color(QColor(30, 41, 59, 240), QColor(accent.red(), accent.green(), accent.blue(), 110), pressed)
    border = lerp_color(QColor(148, 163, 184, 110), accent, pressed)
    p.setPen(QPen(border, 2.2))
    p.setBrush(bg)
    p.drawRoundedRect(rect, 14, 14)

    font = QFont("Consolas", -1, QFont.Bold)
    font.setPixelSize(30)
    p.setFont(font)
    p.setPen(QColor("#F8FAFC"))
    p.drawText(rect, Qt.AlignCenter, label)


def scene_palette(t: float) -> tuple[QColor, QColor, QColor]:
    """Smoothly blend background top/bottom/glow colors across storyboard scenes."""
    keyframes: list[tuple[float, str, str, str]] = [
        (0.0, "#121622", "#090B11", "#F59E0B"),
        (3.5, "#1C140C", "#0E0A06", "#F59E0B"),
        (7.5, "#211210", "#100807", "#FB7185"),
        (11.2, "#1C090D", "#0A0507", "#EF4444"),
        (15.0, "#240B0C", "#100506", "#F59E0B"),
        (18.8, "#101622", "#080B12", "#38BDF8"),
        (22.8, "#151927", "#0A0C13", "#F59E0B"),
        (26.0, "#151927", "#0A0C13", "#F59E0B"),
    ]
    for idx in range(len(keyframes) - 1):
        t0, a0, b0, g0 = keyframes[idx]
        t1, a1, b1, g1 = keyframes[idx + 1]
        if t <= t1:
            span = max(0.001, t1 - t0)
            u = ease_in_out_cubic((t - t0) / min(0.75, span)) if (t - t0) < 0.75 else 1.0
            # Blend from previous palette during first 0.75s of each scene
            if idx == 0:
                return QColor(a0), QColor(b0), QColor(g0)
            _, prev_a, prev_b, prev_g = keyframes[idx - 1]
            # Smoothly transition into current scene's palette
            blend = clamp01((t - t0) / 0.7)
            return (
                lerp_color(QColor(prev_a), QColor(a0), ease_in_out_cubic(blend)),
                lerp_color(QColor(prev_b), QColor(b0), ease_in_out_cubic(blend)),
                lerp_color(QColor(prev_g), QColor(g0), ease_in_out_cubic(blend)),
            )
    _, a_last, b_last, g_last = keyframes[-1]
    return QColor(a_last), QColor(b_last), QColor(g_last)


def draw_background(p: QPainter, t: float, top_c: QColor, bot_c: QColor, glow_c: QColor) -> None:
    grad = QLinearGradient(0, 0, WIDTH, HEIGHT)
    grad.setColorAt(0.0, top_c)
    grad.setColorAt(1.0, bot_c)
    p.fillRect(0, 0, WIDTH, HEIGHT, grad)

    # Ambient moving radial glow
    gx = WIDTH * (0.58 + 0.08 * math.sin(t * 0.5))
    gy = HEIGHT * (0.48 + 0.05 * math.cos(t * 0.4))
    rg = QRadialGradient(QPointF(gx, gy), 760)
    c1 = QColor(glow_c)
    c1.setAlpha(60)
    c2 = QColor(glow_c)
    c2.setAlpha(0)
    rg.setColorAt(0.0, c1)
    rg.setColorAt(1.0, c2)
    p.fillRect(0, 0, WIDTH, HEIGHT, rg)

    # Subtle dot grid
    p.setPen(QPen(QColor(255, 255, 255, 13), 1.5))
    for x in range(48, WIDTH, 48):
        for y in range(48, HEIGHT, 48):
            p.drawPoint(x, y)

    # Drifting golden bokeh particles
    for i in range(26):
        seed = i * 1.6180339
        px = ((seed * 417.0 + t * (16.0 + (i % 5) * 6.0)) % (WIDTH + 120)) - 60
        py = ((seed * 271.0 - t * (12.0 + (i % 4) * 5.0)) % (HEIGHT + 120)) - 60
        rad = 2.0 + (i % 4) * 1.6
        alpha = int(26 + 24 * math.sin(t * 1.4 + seed * 3.0))
        col = QColor(glow_c)
        col.setAlpha(max(8, min(70, alpha)))
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawEllipse(QPointF(px, py), rad, rad)


def draw_chapter_bar(p: QPainter, t: float, accent: QColor) -> None:
    chapters = (
        ("00", "INTRO", 0.0, 3.5),
        ("01", "轻松趣味", 3.5, 7.5),
        ("02", "招财萌宠", 7.5, 11.2),
        ("03", "红盘行情", 11.2, 15.0),
        ("04", "电子木鱼", 15.0, 18.8),
        ("05", "老板键隐身", 18.8, 22.8),
        ("06", "开源下载", 22.8, 26.0),
    )
    bar_y = HEIGHT - 54.0
    start_x = 120.0
    total_w = WIDTH - 240.0
    gap = 12.0
    seg_w = (total_w - gap * (len(chapters) - 1)) / len(chapters)

    font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    font.setPixelSize(14)
    p.setFont(font)

    for idx, (code, label, s, e) in enumerate(chapters):
        x = start_x + idx * (seg_w + gap)
        is_active = s <= t < e
        is_done = t >= e
        # Track
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 24))
        p.drawRoundedRect(QRectF(x, bar_y, seg_w, 5), 2.5, 2.5)

        if is_done:
            p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 170))
            p.drawRoundedRect(QRectF(x, bar_y, seg_w, 5), 2.5, 2.5)
        elif is_active:
            prog = clamp01((t - s) / (e - s))
            p.setBrush(accent)
            p.drawRoundedRect(QRectF(x, bar_y, seg_w * prog, 5), 2.5, 2.5)

        p.setPen(QColor("#F8FAFC") if is_active else QColor(148, 163, 184, 150))
        p.drawText(QRectF(x, bar_y - 26, seg_w, 22), Qt.AlignCenter, f"{code} {label}")


def draw_feature_scene_text(
    p: QPainter,
    local_t: float,
    dur: float,
    badge: str,
    title: str,
    subtitle: str,
    bullets: tuple[str, str, str],
    accent: QColor,
) -> float:
    """Draw left-side animated feature copy and return overall scene alpha."""
    fade_in = ease_out_cubic(local_t / 0.45)
    fade_out = 1.0 - ease_out_cubic((local_t - (dur - 0.35)) / 0.35) if local_t > dur - 0.35 else 1.0
    alpha = clamp01(min(fade_in, fade_out))

    p.save()
    p.setOpacity(alpha)
    slide_x = (1.0 - ease_out_cubic(local_t / 0.55)) * -44.0

    x0 = 132.0 + slide_x
    pill_bg = QColor(accent.red(), accent.green(), accent.blue(), 46)
    pill_fg = lerp_color(accent, QColor("#FFFFFF"), 0.45)
    draw_pill(p, x0, 226.0, badge, pill_bg, pill_fg, font_px=20, pad_x=20, height=42, border=QColor(accent.red(), accent.green(), accent.blue(), 110))

    h1_font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
    h1_font.setPixelSize(60)
    p.setFont(h1_font)
    p.setPen(QColor("#F8FAFC"))
    p.drawText(QRectF(x0, 288.0, 680, 78), Qt.AlignLeft | Qt.AlignVCenter, title)

    sub_font = QFont("Microsoft YaHei UI")
    sub_font.setPixelSize(24)
    p.setFont(sub_font)
    p.setPen(QColor(203, 213, 225, 220))
    p.drawText(QRectF(x0, 376.0, 680, 42), Qt.AlignLeft | Qt.AlignVCenter, subtitle)

    bul_font = QFont("Microsoft YaHei UI")
    bul_font.setPixelSize(22)
    for idx, line in enumerate(bullets):
        appear = ease_out_cubic((local_t - (0.28 + idx * 0.16)) / 0.35)
        p.save()
        p.setOpacity(alpha * appear)
        bx = x0 + (1.0 - appear) * 24.0
        by = 468.0 + idx * 62.0
        p.setPen(Qt.NoPen)
        p.setBrush(accent)
        p.drawEllipse(QPointF(bx + 8, by + 16), 5.5, 5.5)
        p.setFont(bul_font)
        p.setPen(QColor(226, 232, 240, 235))
        p.drawText(QRectF(bx + 28, by, 640, 34), Qt.AlignLeft | Qt.AlignVCenter, line)
        p.restore()

    p.restore()
    return alpha


def draw_card_pedestal(
    p: QPainter,
    card_img: QImage,
    cx: float,
    cy: float,
    accent: QColor,
    enter_u: float,
    alpha: float,
    zen_pulse: float = 0.0,
) -> QRectF:
    """Draw a glowing showcase glass pedestal with the 2.5x live SalaryCard centered."""
    p.save()
    p.setOpacity(alpha)

    sc = 0.90 + 0.10 * ease_out_back(enter_u)
    p.translate(cx, cy)
    p.scale(sc, sc)

    box_w = max(card_img.width() + 120.0, 960.0)
    box_h = max(card_img.height() + 140.0, 500.0)
    box_rect = QRectF(-box_w / 2.0, -box_h / 2.0, box_w, box_h)

    # Zen pulse shockwave behind pedestal (for wooden fish)
    if zen_pulse > 0.01:
        r = 140.0 + (1.0 - zen_pulse) * 260.0
        ring_col = QColor(accent)
        ring_col.setAlpha(int(120 * zen_pulse))
        p.setPen(QPen(ring_col, 3.0))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(0, 0), r, r * 0.65)

    # Glass pedestal card
    ped_grad = QLinearGradient(box_rect.topLeft(), box_rect.bottomRight())
    ped_grad.setColorAt(0.0, QColor(255, 255, 255, 16))
    ped_grad.setColorAt(1.0, QColor(255, 255, 255, 6))
    p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 85), 2.0))
    p.setBrush(ped_grad)
    p.drawRoundedRect(box_rect, 28, 28)

    # Radial glow behind card
    rg = QRadialGradient(QPointF(0, 0), box_w * 0.45)
    g1 = QColor(accent)
    g1.setAlpha(55)
    g2 = QColor(accent)
    g2.setAlpha(0)
    rg.setColorAt(0.0, g1)
    rg.setColorAt(1.0, g2)
    p.setPen(Qt.NoPen)
    p.setBrush(rg)
    p.drawRoundedRect(box_rect, 28, 28)

    p.drawImage(QPointF(-card_img.width() / 2.0, -card_img.height() / 2.0), card_img)
    p.restore()
    return QRectF(cx - card_img.width() / 2.0, cy - card_img.height() / 2.0, card_img.width(), card_img.height())


def synthesize_soundtrack(wav_path: Path, sfx_events: list[tuple[str, float]]) -> None:
    """Synthesize a clean 44.1kHz stereo synth backing track + synced SFX WAV."""
    total_samples = int(DURATION_SEC * SAMPLE_RATE)
    left = [0.0] * total_samples
    right = [0.0] * total_samples

    # 4-chord chill synth progression: Cmaj9 -> Am9 -> Fmaj9 -> G6 (2s per chord)
    chords = [
        (130.81, (261.63, 329.63, 392.00, 493.88, 587.33)),  # Cmaj9
        (110.00, (220.00, 261.63, 329.63, 392.00, 493.88)),  # Am9
        (87.31, (174.61, 220.00, 261.63, 329.63, 392.00)),   # Fmaj9
        (98.00, (196.00, 246.94, 293.66, 329.63, 440.00)),   # G6
    ]

    two_pi = 2.0 * math.pi
    for i in range(total_samples):
        t = i / SAMPLE_RATE
        # Global fade-in / fade-out
        master_env = clamp01(t / 0.8) * clamp01((DURATION_SEC - t) / 1.0)
        chord_idx = int(t // 2.0) % len(chords)
        chord_t = t % 2.0
        bass_f, notes = chords[chord_idx]

        # Warm pad envelope per 2s chord
        pad_env = clamp01(chord_t / 0.18) * clamp01((2.0 - chord_t) / 0.22 + 0.25)
        pad_val = 0.0
        for n_idx, freq in enumerate(notes):
            detune = 1.0 + (n_idx - 2) * 0.0012
            pad_val += math.sin(two_pi * freq * detune * t)
        pad_val = (pad_val / len(notes)) * 0.095 * pad_env

        # Gentle 120 BPM bass pulse (every 0.5s)
        beat_t = t % 0.5
        bass_env = clamp01(beat_t / 0.02) * math.exp(-beat_t * 5.2)
        bass_val = math.sin(two_pi * bass_f * t) * 0.11 * bass_env

        # Soft eighth-note arpeggio pluck (every 0.25s)
        arp_step = int(t / 0.25)
        arp_t = t % 0.25
        arp_freq = notes[arp_step % len(notes)] * 2.0
        arp_env = clamp01(arp_t / 0.006) * math.exp(-arp_t * 11.0)
        arp_val = math.sin(two_pi * arp_freq * t) * 0.042 * arp_env

        # Subtle stereo width on pad + arp
        pan = 0.18 * math.sin(t * 0.9)
        l_sig = (bass_val + pad_val * (1.0 - pan * 0.4) + arp_val * (0.9 - pan)) * master_env
        r_sig = (bass_val + pad_val * (1.0 + pan * 0.4) + arp_val * (0.9 + pan)) * master_env
        left[i] = l_sig
        right[i] = r_sig

    def add_sfx(start_sec: float, samples: list[float], gain_l: float, gain_r: float) -> None:
        start_idx = int(start_sec * SAMPLE_RATE)
        for j, s in enumerate(samples):
            idx = start_idx + j
            if 0 <= idx < total_samples:
                left[idx] += s * gain_l
                right[idx] += s * gain_r

    # Pre-synthesize crisp SFX buffers
    # 1. Coin ding (1760Hz + 2637Hz)
    coin_len = int(0.18 * SAMPLE_RATE)
    coin_buf = [
        min(1.0, j / max(1, int(0.004 * SAMPLE_RATE)))
        * math.exp(-(j / SAMPLE_RATE) * 22.0)
        * (
            0.65 * math.sin(two_pi * 1760.0 * (j / SAMPLE_RATE))
            + 0.35 * math.sin(two_pi * 2637.0 * (j / SAMPLE_RATE))
        )
        for j in range(coin_len)
    ]

    # 2. Wooden fish knock (440Hz hollow pitch-drop)
    muyu_len = int(0.14 * SAMPLE_RATE)
    muyu_buf = []
    for j in range(muyu_len):
        tt = j / SAMPLE_RATE
        env = min(1.0, j / max(1, int(0.003 * SAMPLE_RATE))) * math.exp(-tt * 30.0)
        freq = 440.0 + 140.0 * math.exp(-tt * 95.0)
        muyu_buf.append(
            env * (0.72 * math.sin(two_pi * freq * tt) + 0.28 * math.sin(two_pi * freq * 2.02 * tt))
        )

    # 3. Keycap click
    key_len = int(0.055 * SAMPLE_RATE)
    key_buf = [
        min(1.0, j / max(1, int(0.002 * SAMPLE_RATE)))
        * math.exp(-(j / SAMPLE_RATE) * 75.0)
        * (
            0.6 * math.sin(two_pi * 920.0 * (j / SAMPLE_RATE))
            + 0.4 * math.sin(two_pi * 1840.0 * (j / SAMPLE_RATE))
        )
        for j in range(key_len)
    ]

    # 4. Warm bell shimmer
    shim_len = int(0.65 * SAMPLE_RATE)
    shim_buf = [
        min(1.0, j / max(1, int(0.015 * SAMPLE_RATE)))
        * math.exp(-(j / SAMPLE_RATE) * 4.5)
        * (
            0.5 * math.sin(two_pi * 1046.5 * (j / SAMPLE_RATE))
            + 0.3 * math.sin(two_pi * 1318.5 * (j / SAMPLE_RATE))
            + 0.2 * math.sin(two_pi * 1568.0 * (j / SAMPLE_RATE))
        )
        for j in range(shim_len)
    ]

    for kind, t_sec in sfx_events:
        if kind == "coin":
            add_sfx(t_sec, coin_buf, 0.16, 0.22)
        elif kind == "muyu":
            add_sfx(t_sec, muyu_buf, 0.24, 0.30)
        elif kind == "key":
            add_sfx(t_sec, key_buf, 0.26, 0.26)
        elif kind == "shimmer":
            add_sfx(t_sec, shim_buf, 0.18, 0.18)

    pcm = bytearray()
    for i in range(total_samples):
        # Soft limiter to guarantee zero clipping
        l_val = math.tanh(left[i])
        r_val = math.tanh(right[i])
        pcm.extend(struct.pack("<hh", int(l_val * 32000), int(r_val * 32000)))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(pcm))


def qimage_rgb888_bytes(img: QImage) -> bytes:
    """Return tightly packed RGB24 bytes for ffmpeg stdin."""
    bpl = img.bytesPerLine()
    row_bytes = WIDTH * 3
    raw = bytes(img.constBits())
    if bpl == row_bytes:
        return raw[: row_bytes * HEIGHT]
    out = bytearray(row_bytes * HEIGHT)
    for y in range(HEIGHT):
        src_off = y * bpl
        dst_off = y * row_bytes
        out[dst_off : dst_off + row_bytes] = raw[src_off : src_off + row_bytes]
    return bytes(out)


def main() -> int:
    PROMO_DIR.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    load_windows_fonts(app)
    ffmpeg_exe = resolve_ffmpeg_exe()

    sims: dict[str, CardSim] = {
        "playful": CardSim(app, "playful", 400),
        "pet": CardSim(app, "pet", 420),
        "cyber": CardSim(app, "cyber", 250),
        "muyu": CardSim(app, "muyu", 500),
        "stealth": CardSim(app, "stealth", 500),
    }

    # Pre-schedule interactive cursor poke timestamps
    pokes: list[tuple[float, str]] = [
        (5.30, "playful"),
        (8.90, "pet"),
        (10.05, "pet"),
        (13.10, "cyber"),
        (16.90, "muyu"),
    ]
    poke_idx = 0

    sfx_events: list[tuple[str, float]] = [
        ("shimmer", 0.35),
        ("key", 20.30),
        ("key", 21.65),
        ("shimmer", 23.00),
    ]

    # Render frames into ffmpeg rawvideo stdin? We need SFX timestamps collected first,
    # or we run a fast two-step: render frames directly to a temp raw or render audio first?
    # Wait: SFX events are deterministic! Let's collect sfx_events while writing rawvideo
    # to a temporary file OR pipe frames first without audio? Piping 780 raw 1080p frames
    # to disk is ~4.5GB; instead we can spawn ffmpeg with TWO inputs? No, WAV is small (~4.5MB),
    # so let's run the deterministic simulation pass in <0.5s first to collect sfx_events &
    # synthesize TEMP_WAV, then reset sims and stream frames + TEMP_WAV directly into ffmpeg!
    dt = 1.0 / FPS
    for f_idx in range(TOTAL_FRAMES):
        t = f_idx * dt
        active_key = (
            "playful" if 3.5 <= t < 7.5 else
            "pet" if 7.5 <= t < 11.2 else
            "cyber" if 11.2 <= t < 15.0 else
            "muyu" if 15.0 <= t < 18.8 else
            "stealth" if 18.8 <= t < 22.8 else
            None
        )
        while poke_idx < len(pokes) and t >= pokes[poke_idx][0]:
            _, pkey = pokes[poke_idx]
            sims[pkey].poke(t, sfx_events)
            poke_idx += 1
        for key, sim in sims.items():
            sim.step(dt, active=(key == active_key or t >= 22.8), global_t=t, sfx_events=sfx_events)

    synthesize_soundtrack(TEMP_WAV, sfx_events)

    # Reset simulations identically for visual frame pass
    for sim in sims.values():
        sim.card.close()
    sims = {
        "playful": CardSim(app, "playful", 400),
        "pet": CardSim(app, "pet", 420),
        "cyber": CardSim(app, "cyber", 250),
        "muyu": CardSim(app, "muyu", 1000),
        "stealth": CardSim(app, "stealth", 500),
    }
    poke_idx = 0
    dummy_sfx: list[tuple[str, float]] = []

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(TEMP_WAV),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(OUTPUT_MP4),
    ]

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None

    frame_img = QImage(WIDTH, HEIGHT, QImage.Format_RGB888)
    zen_pulse = 0.0
    muyu_last_toasts = 0

    try:
        for f_idx in range(TOTAL_FRAMES):
            t = f_idx * dt
            active_key = (
                "playful" if 3.5 <= t < 7.5 else
                "pet" if 7.5 <= t < 11.2 else
                "cyber" if 11.2 <= t < 15.0 else
                "muyu" if 15.0 <= t < 18.8 else
                "stealth" if 18.8 <= t < 22.8 else
                None
            )
            while poke_idx < len(pokes) and t >= pokes[poke_idx][0]:
                _, pkey = pokes[poke_idx]
                sims[pkey].poke(t, dummy_sfx)
                if pkey == "muyu":
                    zen_pulse = 1.0
                poke_idx += 1

            for key, sim in sims.items():
                sim.step(dt, active=(key == active_key or t >= 22.8), global_t=t, sfx_events=dummy_sfx)

            if sims["muyu"].card._stage._mallet_anim > 0.92 and muyu_last_toasts == 0:
                zen_pulse = 1.0
            muyu_last_toasts = 1 if sims["muyu"].card._stage._mallet_anim > 0.85 else 0
            zen_pulse = max(0.0, zen_pulse - dt * 1.9)

            top_c, bot_c, glow_c = scene_palette(t)
            p = QPainter(frame_img)
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setRenderHint(QPainter.TextAntialiasing, True)
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            draw_background(p, t, top_c, bot_c, glow_c)

            # Scene 1: Hero Intro (0.0 - 3.5s)
            if t < 3.5:
                fade_out = 1.0 - ease_out_cubic((t - 3.1) / 0.4) if t > 3.1 else 1.0
                p.save()
                p.setOpacity(fade_out)
                pop = ease_out_back(t / 0.65)
                em_size = 186.0 * (0.4 + 0.6 * pop)
                # Halo rings
                for ring_i in range(2):
                    pulse = ((t * 0.65 + ring_i * 0.5) % 1.0)
                    r = 100.0 + pulse * 120.0
                    p.setPen(QPen(QColor(245, 158, 11, int(90 * (1.0 - pulse))), 2.5))
                    p.setBrush(Qt.NoBrush)
                    p.drawEllipse(QPointF(WIDTH / 2.0, 290.0), r, r)
                draw_emblem_coin_bag(p, WIDTH / 2.0, 290.0, em_size)

                t_u = ease_out_cubic((t - 0.25) / 0.5)
                title_font = QFont("Microsoft YaHei UI", -1, QFont.Bold)
                title_font.setPixelSize(82)
                p.setFont(title_font)
                p.setPen(QColor(248, 250, 252, int(255 * t_u)))
                p.drawText(
                    QRectF(0, 425 + (1.0 - t_u) * 28, WIDTH, 96),
                    Qt.AlignCenter,
                    "摸鱼薪资卡",
                )

                s_u = ease_out_cubic((t - 0.5) / 0.5)
                sub_font = QFont("Microsoft YaHei UI")
                sub_font.setPixelSize(30)
                p.setFont(sub_font)
                p.setPen(QColor(253, 230, 138, int(235 * s_u)))
                p.drawText(
                    QRectF(0, 535 + (1.0 - s_u) * 20, WIDTH, 44),
                    Qt.AlignCenter,
                    "让每一秒摸鱼，都看得见进账",
                )

                pills = (
                    ("⚡ 0.1s–1.0s 跳钱频率", "#2AF59E0B", "#FDE68A"),
                    ("🎨 5 套桌面主题动效", "#2AFB7185", "#FDA4AF"),
                    ("🥷 Alt+Q 全局老板键", "#2A38BDF8", "#BAE6FD"),
                )
                pill_x = 435.0
                for idx, (ptxt, pbg, pfg) in enumerate(pills):
                    pu = ease_out_cubic((t - (0.85 + idx * 0.2)) / 0.4)
                    p.save()
                    p.setOpacity(fade_out * pu)
                    pw = draw_pill(
                        p,
                        pill_x,
                        635.0 + (1.0 - pu) * 18.0,
                        ptxt,
                        QColor(pbg),
                        QColor(pfg),
                        font_px=20,
                        pad_x=24,
                        height=46,
                    )
                    p.restore()
                    pill_x += pw + 26.0
                p.restore()

            # Scene 2: Playful (3.5 - 7.5s)
            elif t < 7.5:
                lt = t - 3.5
                alpha = draw_feature_scene_text(
                    p,
                    lt,
                    4.0,
                    "01 · 轻松趣味模式",
                    "金币落袋 · 果冻弹跳",
                    "暖奶油桌面卡片，每半秒感受进账快乐",
                    (
                        "60fps 旋转金币落入钱袋与果冻回弹物理",
                        "机械里程表式数字平滑向上滚动",
                        "轻点钱袋触发 3 连撒币惊喜反馈",
                    ),
                    QColor("#F59E0B"),
                )
                cimg = render_widget_hi_dpi(sims["playful"].card, app, scale=2.5)
                crect = draw_card_pedestal(p, cimg, 1315.0, 505.0, QColor("#F59E0B"), lt / 0.6, alpha)
                # Animated cursor poke at t=5.30
                if 4.45 <= t <= 6.25:
                    cu = ease_in_out_cubic((t - 4.45) / 0.75)
                    cx0, cy0 = 1720.0, 740.0
                    tx, ty = crect.right() - 155.0, crect.center().y() + 26.0
                    px = lerp(cx0, tx, cu)
                    py = lerp(cy0, ty, cu)
                    press = max(0.0, 1.0 - abs(t - 5.30) / 0.14) if abs(t - 5.30) < 0.14 else 0.0
                    if 5.30 <= t <= 5.85:
                        ru = (t - 5.30) / 0.55
                        p.setPen(QPen(QColor(251, 191, 36, int(220 * (1.0 - ru))), 3.0))
                        p.setBrush(Qt.NoBrush)
                        p.drawEllipse(QPointF(tx, ty), 12 + ru * 54, 12 + ru * 54)
                    draw_cursor(p, px, py, press)

            # Scene 3: Pet (7.5 - 11.2s)
            elif t < 11.2:
                lt = t - 7.5
                alpha = draw_feature_scene_text(
                    p,
                    lt,
                    3.7,
                    "02 · 招财萌宠模式",
                    "招财猫陪伴 · 撸猫撒币",
                    "会随工作日状态换表情的桌面小招财猫",
                    (
                        "工作/午休/下班/周末自动切换猫猫表情",
                        "轻点猫猫挥爪招手，飘出粉色爱心与金币",
                        "底部实时日薪进度条，下班倒计时可视化",
                    ),
                    QColor("#FB7185"),
                )
                cimg = render_widget_hi_dpi(sims["pet"].card, app, scale=2.5)
                crect = draw_card_pedestal(p, cimg, 1315.0, 505.0, QColor("#FB7185"), lt / 0.6, alpha)
                if 8.15 <= t <= 10.75:
                    cu = ease_in_out_cubic((t - 8.15) / 0.65)
                    tx, ty = crect.right() - 150.0, crect.center().y() + 24.0
                    px = lerp(1690.0, tx, cu)
                    py = lerp(740.0, ty, cu)
                    press = 0.0
                    for pt in (8.90, 10.05):
                        if abs(t - pt) < 0.14:
                            press = max(press, 1.0 - abs(t - pt) / 0.14)
                        if pt <= t <= pt + 0.55:
                            ru = (t - pt) / 0.55
                            p.setPen(QPen(QColor(251, 113, 133, int(220 * (1.0 - ru))), 3.0))
                            p.setBrush(Qt.NoBrush)
                            p.drawEllipse(QPointF(tx, ty), 12 + ru * 54, 12 + ru * 54)
                    draw_cursor(p, px, py, press)

            # Scene 4: Cyber Red Stock (11.2 - 15.0s)
            elif t < 15.0:
                lt = t - 11.2
                # Background live market ticker strip
                p.save()
                p.setOpacity(0.18 * ease_out_cubic(lt / 0.4))
                tf = QFont("Consolas", -1, QFont.Bold)
                tf.setPixelSize(20)
                p.setFont(tf)
                p.setPen(QColor("#FF4D4F"))
                scroll_x = -(lt * 160.0) % 720.0
                ticker_txt = "MKT · LIVE   ▲ +¥0.031/SEC   SH000001 +2.88%   WORKDAY YIELD TRACKER   "
                for k in range(-1, 4):
                    p.drawText(QRectF(scroll_x + k * 720.0, 126, 720, 32), Qt.AlignLeft, ticker_txt)
                p.restore()

                alpha = draw_feature_scene_text(
                    p,
                    lt,
                    3.8,
                    "03 · 红盘行情模式",
                    "A 股终端伪装 · 高频暴涨",
                    "深红行情监控风格，办公桌上零违和感",
                    (
                        "支持 0.25s 高频跳钱与红色 K 线实时攀升",
                        "金色颗粒流向金库徽章，自带金融终端气场",
                        "数字滚动无卡顿，摸鱼像在盯大盘",
                    ),
                    QColor("#EF4444"),
                )
                cimg = render_widget_hi_dpi(sims["cyber"].card, app, scale=2.5)
                crect = draw_card_pedestal(p, cimg, 1315.0, 505.0, QColor("#EF4444"), lt / 0.6, alpha)
                if 12.4 <= t <= 14.0:
                    cu = ease_in_out_cubic((t - 12.4) / 0.6)
                    tx, ty = crect.right() - 150.0, crect.center().y() + 20.0
                    px = lerp(1680.0, tx, cu)
                    py = lerp(740.0, ty, cu)
                    press = 1.0 - abs(t - 13.10) / 0.14 if abs(t - 13.10) < 0.14 else 0.0
                    if 13.10 <= t <= 13.65:
                        ru = (t - 13.10) / 0.55
                        p.setPen(QPen(QColor(239, 68, 68, int(220 * (1.0 - ru))), 3.0))
                        p.setBrush(Qt.NoBrush)
                        p.drawEllipse(QPointF(tx, ty), 12 + ru * 54, 12 + ru * 54)
                    draw_cursor(p, px, py, press)

            # Scene 5: Electronic Wooden Fish (15.0 - 18.8s)
            elif t < 18.8:
                lt = t - 15.0
                alpha = draw_feature_scene_text(
                    p,
                    lt,
                    3.8,
                    "04 · 电子木鱼模式",
                    "敲正上方 · 一敲跳一次钱",
                    "朱红描金独奏木鱼，敲击与进账 1:1 实时同步",
                    (
                        "木槌直敲正上方，支持 0.1s–1.0s 自由调频",
                        "默认 4 位小数丝滑滚字，每秒都有灵动变化",
                        "手动轻点木鱼同样立即跳钱并弹出功德祝福",
                    ),
                    QColor("#F59E0B"),
                )
                cimg = render_widget_hi_dpi(sims["muyu"].card, app, scale=2.5)
                crect = draw_card_pedestal(
                    p, cimg, 1315.0, 505.0, QColor("#F59E0B"), lt / 0.6, alpha, zen_pulse=zen_pulse
                )
                if 16.2 <= t <= 17.8:
                    cu = ease_in_out_cubic((t - 16.2) / 0.6)
                    tx, ty = crect.right() - 152.0, crect.center().y() + 20.0
                    px = lerp(1690.0, tx, cu)
                    py = lerp(740.0, ty, cu)
                    press = 1.0 - abs(t - 16.90) / 0.14 if abs(t - 16.90) < 0.14 else 0.0
                    if 16.90 <= t <= 17.45:
                        ru = (t - 16.90) / 0.55
                        p.setPen(QPen(QColor(253, 224, 71, int(220 * (1.0 - ru))), 3.0))
                        p.setBrush(Qt.NoBrush)
                        p.drawEllipse(QPointF(tx, ty), 12 + ru * 54, 12 + ru * 54)
                    draw_cursor(p, px, py, press)

            # Scene 6: Stealth & Global Boss Key (18.8 - 22.8s)
            elif t < 22.8:
                lt = t - 18.8
                alpha = draw_feature_scene_text(
                    p,
                    lt,
                    4.0,
                    "05 · 低调隐身 & 老板键",
                    "一键隐身 · 绝不弹通知",
                    "极简窄条伪装，配合 Win32 全局热键瞬息消失",
                    (
                        "224×42 极简低对比度状态条，无动画防偷窥",
                        "系统级全局快捷键 Alt+Q（支持自定义组合键）",
                        "支持边缘吸附、Ctrl+滚轮调透明度与开机自启",
                    ),
                    QColor("#38BDF8"),
                )

                p.save()
                p.setOpacity(alpha)
                # Stylized dark IDE window mockup on right
                ide_rect = QRectF(865, 190, 910, 500)
                p.setPen(QPen(QColor(148, 163, 184, 70), 2.0))
                p.setBrush(QColor(15, 19, 28, 240))
                p.drawRoundedRect(ide_rect, 20, 20)

                # Titlebar
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(24, 30, 44, 240))
                p.drawRoundedRect(QRectF(ide_rect.left() + 1, ide_rect.top() + 1, ide_rect.width() - 2, 42), 19, 19)
                for i, col in enumerate(("#EF4444", "#F59E0B", "#22C55E")):
                    p.setBrush(QColor(col))
                    p.drawEllipse(QPointF(ide_rect.left() + 28 + i * 20, ide_rect.top() + 22), 6, 6)

                # Mock code lines inside IDE
                code_lens = (260, 410, 320, 480, 220, 390, 450, 280, 360)
                for idx, cw in enumerate(code_lens):
                    p.setBrush(QColor(148, 163, 184, 38 if idx % 3 == 0 else 22))
                    p.drawRoundedRect(QRectF(ide_rect.left() + 42, ide_rect.top() + 78 + idx * 42, cw, 13), 6, 6)

                # Boss key visibility toggle: hidden between 20.30s and 21.65s
                card_visible = not (20.30 <= t < 21.65)
                if card_visible:
                    s_img = render_widget_hi_dpi(sims["stealth"].card, app, scale=2.1)
                    sx = ide_rect.right() - s_img.width() - 28
                    sy = ide_rect.top() + 66
                    p.drawImage(QPointF(sx, sy), s_img)
                else:
                    draw_pill(
                        p,
                        ide_rect.right() - 290,
                        ide_rect.top() + 74,
                        "✓ 已瞬间隐身 · 零通知弹窗",
                        QColor(16, 185, 129, 45),
                        QColor("#6EE7B7"),
                        font_px=18,
                        pad_x=18,
                        height=40,
                        border=QColor("#10B981"),
                    )

                # Keycaps Alt + Q below IDE
                key_press = 0.0
                for kt in (20.30, 21.65):
                    if abs(t - kt) < 0.20:
                        key_press = max(key_press, 1.0 - abs(t - kt) / 0.20)
                draw_keycap(p, 1245, 780, 128, 74, "Alt", key_press, QColor("#38BDF8"))
                pf = QFont("Microsoft YaHei UI", -1, QFont.Bold)
                pf.setPixelSize(30)
                p.setFont(pf)
                p.setPen(QColor(148, 163, 184))
                p.drawText(QRectF(1315, 744, 40, 74), Qt.AlignCenter, "+")
                draw_keycap(p, 1415, 780, 108, 74, "Q", key_press, QColor("#38BDF8"))
                p.restore()

            # Scene 7: Finale All-5 Showcase (22.8 - 26.0s)
            else:
                lt = t - 22.8
                fade_in = ease_out_cubic(lt / 0.5)
                fade_out = 1.0 - ease_out_cubic((lt - 2.65) / 0.55) if lt > 2.65 else 1.0
                alpha = clamp01(min(fade_in, fade_out))

                p.save()
                p.setOpacity(alpha)

                # Top row: playful, pet, cyber
                top_row = (("playful", 420.0), ("pet", 960.0), ("cyber", 1500.0))
                for idx, (k, cx) in enumerate(top_row):
                    u = ease_out_back((lt - idx * 0.08) / 0.55)
                    cimg = render_widget_hi_dpi(sims[k].card, app, scale=1.35)
                    bob = math.sin(lt * 2.4 + idx) * 4.0
                    p.save()
                    p.translate(cx, 230.0 + bob + (1.0 - u) * 35.0)
                    p.scale(0.85 + 0.15 * clamp01(u), 0.85 + 0.15 * clamp01(u))
                    p.drawImage(QPointF(-cimg.width() / 2.0, -cimg.height() / 2.0), cimg)
                    p.restore()

                # Bottom row: muyu + stealth
                m_u = ease_out_back((lt - 0.24) / 0.55)
                mimg = render_widget_hi_dpi(sims["muyu"].card, app, scale=1.35)
                p.save()
                p.translate(650.0, 475.0 + math.cos(lt * 2.2) * 4.0 + (1.0 - m_u) * 35.0)
                p.drawImage(QPointF(-mimg.width() / 2.0, -mimg.height() / 2.0), mimg)
                p.restore()

                s_u = ease_out_back((lt - 0.32) / 0.55)
                simg = render_widget_hi_dpi(sims["stealth"].card, app, scale=1.65)
                p.save()
                p.translate(1260.0, 475.0 + math.sin(lt * 2.2) * 4.0 + (1.0 - s_u) * 35.0)
                p.drawImage(QPointF(-simg.width() / 2.0, -simg.height() / 2.0), simg)
                p.restore()

                # Closing CTA block
                cf = QFont("Microsoft YaHei UI", -1, QFont.Bold)
                cf.setPixelSize(54)
                p.setFont(cf)
                p.setPen(QColor("#F8FAFC"))
                p.drawText(QRectF(0, 650, WIDTH, 72), Qt.AlignCenter, "摸鱼薪资卡 · Moyu Salary Card")

                sf = QFont("Microsoft YaHei UI")
                sf.setPixelSize(24)
                p.setFont(sf)
                p.setPen(QColor("#FDE68A"))
                p.drawText(
                    QRectF(0, 732, WIDTH, 40),
                    Qt.AlignCenter,
                    "MIT 开源免费  ·  Windows 10 / 11  ·  纯本地零联网",
                )

                uf = QFont("Consolas", -1, QFont.Bold)
                uf.setPixelSize(22)
                p.setFont(uf)
                p.setPen(QColor("#94A3B8"))
                p.drawText(
                    QRectF(0, 782, WIDTH, 36),
                    Qt.AlignCenter,
                    "github.com/1987566643/moyu-salary-card",
                )
                p.restore()

            draw_chapter_bar(p, t, glow_c)
            p.end()

            proc.stdin.write(qimage_rgb888_bytes(frame_img))
    finally:
        for sim in sims.values():
            sim.card.close()
        if proc.stdin:
            proc.stdin.close()

    stdout_bytes, stderr_bytes = proc.communicate()
    if TEMP_WAV.exists():
        TEMP_WAV.unlink()

    if proc.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed with exit code {proc.returncode}:\n"
            f"{stderr_bytes.decode('utf-8', errors='replace')}"
        )

    size_mb = OUTPUT_MP4.stat().st_size / (1024.0 * 1024.0)
    print(f"Promo video generated: {OUTPUT_MP4} ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
