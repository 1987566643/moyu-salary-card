"""Unified 60fps QPainter animation stage for bag_playful, pet, cyber, and muyu."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from core.calculator import WorkStatus
from ui.coin_bag import _BAG_PALETTES, _BagPalette

_ZEN_QUIPS: tuple[str, ...] = (
    "功德 +1",
    "老板不来 +1",
    "准点下班 +1",
    "带薪摸鱼 +1",
    "加薪 +1",
)


@dataclass
class _FallingCoin:
    start_x: float
    start_y: float
    target_x: float
    target_y: float
    radius: float
    spin_phase: float
    spin_speed: float
    delay: float
    elapsed: float = 0.0
    duration: float = 0.34
    impacted: bool = False
    toast_text: str = ""


@dataclass
class _Sparkle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    color: str
    elapsed: float = 0.0
    duration: float = 0.44
    kind: str = "star"  # "star" | "heart" | "dot"


@dataclass
class _FloatingToast:
    text: str
    x: float
    y: float
    color: str
    elapsed: float = 0.0
    duration: float = 0.72
    font_px: int = 11


class SalaryStageWidget(QWidget):
    """84x84 vector animation stage supporting money bag, lucky cat, red stock, and wooden fish."""

    WIDGET_W = 84
    WIDGET_H = 84
    CX = 42.0
    BASE_Y = 78.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(self.WIDGET_W, self.WIDGET_H)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self._style: str = "bag_playful"
        self._status: WorkStatus = WorkStatus.WORKING
        self._currency_symbol: str = "¥"
        self._progress: float = 0.0

        self._coins: list[_FallingCoin] = []
        self._sparkles: list[_Sparkle] = []
        self._toasts: list[_FloatingToast] = []

        # Spring physics & secondary style animations
        self._scale_x: float = 1.0
        self._scale_y: float = 1.0
        self._vel_x: float = 0.0
        self._vel_y: float = 0.0
        self._glow_alpha: float = 0.0

        self._paw_wave: float = 0.0
        self._mallet_anim: float = 0.0
        self._ripple: float = 0.0
        self._quip_index: int = 0
        self._cyber_points: list[float] = [
            0.14, 0.19, 0.17, 0.25, 0.30, 0.28, 0.38, 0.44, 0.43, 0.54, 0.62, 0.69, 0.78
        ]

        self._last_step_time: float = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame)

    @property
    def is_animating(self) -> bool:
        return self._timer.isActive()

    @property
    def stage_style(self) -> str:
        return self._style

    def set_style(self, stage_style: str) -> None:
        if stage_style == self._style:
            return
        self._style = stage_style
        self.clear_animations()

    def set_status(self, status: WorkStatus) -> None:
        self._status = status
        self.update()

    def set_currency_symbol(self, symbol: str) -> None:
        cleaned = (symbol or "¥").strip()
        self._currency_symbol = cleaned[0] if cleaned else "¥"
        self.update()

    def set_progress(self, progress: float) -> None:
        self._progress = max(0.0, min(1.0, float(progress)))
        self.update()

    def clear_animations(self) -> None:
        self._timer.stop()
        self._coins.clear()
        self._sparkles.clear()
        self._toasts.clear()
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._vel_x = 0.0
        self._vel_y = 0.0
        self._glow_alpha = 0.0
        self._paw_wave = 0.0
        self._mallet_anim = 0.0
        self._ripple = 0.0
        self.update()

    def _drop_target(self) -> tuple[float, float]:
        if self._style == "pet":
            return (self.CX, 57.0)
        if self._style == "cyber":
            return (68.0, 62.0)
        return (self.CX, 50.0)

    def _cap_particles(self) -> None:
        if len(self._coins) > 14:
            self._coins = self._coins[-14:]
        if len(self._sparkles) > 28:
            self._sparkles = self._sparkles[-28:]
        if len(self._toasts) > 5:
            self._toasts = self._toasts[-5:]

    def trigger_tick(self, toast_text: str = "", count: int = 1, milestone: bool = False) -> None:
        """Trigger a refresh-tick animation tailored to the active stage style."""
        if self._style == "muyu":
            # Solo wooden fish knocks directly every 1s — zero falling coins
            self._strike_wooden_fish(toast_text=toast_text)
            self._ensure_timer_running()
            return

        tx, ty = self._drop_target()
        total = max(1, min(4, count))

        if self._style == "cyber":
            last = self._cyber_points[-1]
            nxt = min(0.92, max(0.18, last + random.uniform(-0.015, 0.055)))
            if nxt >= 0.90:
                self._cyber_points = [max(0.12, p * 0.72) for p in self._cyber_points[1:]] + [0.68]
            else:
                self._cyber_points = self._cyber_points[1:] + [nxt]

        for idx in range(total):
            if self._style == "cyber":
                sx = 14.0 + random.uniform(-4.0, 8.0)
                sy = 46.0 + random.uniform(-8.0, 8.0)
            else:
                jitter = random.uniform(-7.0, 7.0) if total > 1 else random.uniform(-4.0, 4.0)
                sx = tx + jitter
                sy = 5.0

            self._coins.append(
                _FallingCoin(
                    start_x=sx,
                    start_y=sy,
                    target_x=tx,
                    target_y=ty,
                    radius=6.2 if self._style != "cyber" else 4.2,
                    spin_phase=random.uniform(0.0, math.pi),
                    spin_speed=random.uniform(2.3, 3.2) * math.pi,
                    delay=idx * 0.08,
                    duration=0.32,
                    toast_text=toast_text if idx == 0 else "",
                )
            )
        self._cap_particles()
        self._ensure_timer_running()

    def _strike_wooden_fish(self, toast_text: str = "") -> None:
        self._mallet_anim = 1.0
        self._ripple = 1.0
        self._glow_alpha = 0.85
        self._vel_x = min(4.2, self._vel_x + 2.5)
        self._vel_y = max(-4.2, self._vel_y - 3.0)

        for idx in range(4):
            angle = -math.pi * (0.20 + 0.60 * (idx / 3.0)) + random.uniform(-0.1, 0.1)
            speed = random.uniform(20.0, 38.0)
            self._sparkles.append(
                _Sparkle(
                    x=40.0 + random.uniform(-6.0, 6.0),
                    y=36.0,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    size=random.uniform(3.2, 4.6),
                    color="#FDE047",
                    duration=0.40,
                    kind="star",
                )
            )
        if toast_text:
            self._toasts.append(
                _FloatingToast(
                    text=toast_text,
                    x=40.0,
                    y=20.0,
                    color="#FDE68A",
                    duration=0.76,
                    font_px=11,
                )
            )
        self._cap_particles()

    def trigger_poke(self) -> str:
        """Interactive click feedback; returns 'muyu' or 'coin' for optional sound."""
        if self._style == "muyu":
            quip = _ZEN_QUIPS[self._quip_index % len(_ZEN_QUIPS)]
            self._quip_index += 1
            self._strike_wooden_fish(toast_text=quip)
            self._ensure_timer_running()
            return "muyu"

        if self._style == "pet":
            self._paw_wave = 1.0
            self._sparkles.append(
                _Sparkle(
                    x=self.CX + 14.0,
                    y=26.0,
                    vx=8.0,
                    vy=-26.0,
                    size=5.8,
                    color="#FB7185",
                    duration=0.72,
                    kind="heart",
                )
            )
        elif self._style == "cyber":
            self._cyber_points = self._cyber_points[1:] + [min(0.94, self._cyber_points[-1] + 0.12)]

        self._vel_x += 3.1
        self._vel_y -= 3.5
        self._glow_alpha = max(self._glow_alpha, 0.85)
        self.trigger_tick(toast_text="", count=3, milestone=False)
        return "coin"

    def set_preview_snapshot(self, toast_text: str = "+¥0.03") -> None:
        """Stage a crisp mid-action preview frame for static screenshots."""
        self._timer.stop()
        self._coins.clear()
        self._sparkles.clear()
        self._toasts.clear()
        tx, ty = self._drop_target()

        if self._style == "bag_playful":
            self._coins = [
                _FallingCoin(tx - 4.0, 5.0, tx, ty, 6.4, 0.4, 7.0, 0.0, elapsed=0.05, duration=0.32),
                _FallingCoin(tx + 2.0, 5.0, tx, ty, 6.4, 0.2, 7.0, 0.0, elapsed=0.25, duration=0.32, impacted=True),
            ]
            self._sparkles = [
                _Sparkle(tx - 15.0, 29.0, -18.0, -22.0, 4.4, "#FBBF24", elapsed=0.10),
                _Sparkle(tx + 16.0, 26.0, 18.0, -24.0, 4.8, "#FBBF24", elapsed=0.10),
                _Sparkle(tx - 6.0, 20.0, -8.0, -28.0, 3.6, "#FBBF24", elapsed=0.12),
            ]
            if toast_text:
                self._toasts = [_FloatingToast(toast_text, tx, 27.0, "#C2410C", elapsed=0.10)]
            self._scale_x, self._scale_y, self._glow_alpha = 1.09, 0.91, 0.65

        elif self._style == "pet":
            self._coins = [
                _FallingCoin(tx, 5.0, tx, ty, 6.0, 0.25, 7.0, 0.0, elapsed=0.21, duration=0.32),
            ]
            self._sparkles = [
                _Sparkle(tx + 18.0, 24.0, 8.0, -20.0, 5.4, "#FB7185", elapsed=0.16, duration=0.7, kind="heart"),
                _Sparkle(tx - 18.0, 30.0, -12.0, -18.0, 4.2, "#FBBF24", elapsed=0.12),
            ]
            if toast_text:
                self._toasts = [_FloatingToast(toast_text, tx, 12.0, "#D97706", elapsed=0.05)]
            self._paw_wave = 0.72
            self._scale_x, self._scale_y = 1.06, 0.94

        elif self._style == "cyber":
            self._coins = [
                _FallingCoin(24.0, 42.0, tx, ty, 4.2, 0.0, 7.0, 0.0, elapsed=0.17, duration=0.32),
            ]
            self._sparkles = [
                _Sparkle(tx - 8.0, ty - 12.0, -12.0, -16.0, 3.6, "#FF4D4F", elapsed=0.10, kind="dot"),
                _Sparkle(tx + 6.0, ty - 14.0, 10.0, -18.0, 3.6, "#FACC15", elapsed=0.10, kind="dot"),
            ]
            if toast_text:
                self._toasts = [_FloatingToast(toast_text, 44.0, 22.0, "#FCA5A5", elapsed=0.08)]
            self._glow_alpha = 0.65

        elif self._style == "muyu":
            self._sparkles = [
                _Sparkle(32.0, 32.0, -10.0, -18.0, 4.2, "#FDE047", elapsed=0.10),
                _Sparkle(48.0, 32.0, 10.0, -18.0, 4.2, "#FDE047", elapsed=0.10),
            ]
            self._toasts = [
                _FloatingToast(toast_text or "+¥0.03", 40.0, 20.0, "#FDE68A", elapsed=0.10)
            ]
            self._mallet_anim = 0.75
            self._ripple = 0.60
            self._glow_alpha = 0.75
            self._scale_x, self._scale_y = 1.06, 0.94

        self.update()

    def _ensure_timer_running(self) -> None:
        if not self._timer.isActive():
            self._last_step_time = time.monotonic()
            self._timer.start()

    def _on_frame(self) -> None:
        now = time.monotonic()
        dt = min(0.05, max(0.001, now - self._last_step_time))
        self._last_step_time = now
        still_active = self.advance(dt)
        self.update()
        if not still_active:
            self._timer.stop()

    def advance(self, dt: float) -> bool:
        """Advance falling coins, sparkles, toasts, and spring physics by `dt` seconds."""
        next_coins: list[_FallingCoin] = []
        for coin in self._coins:
            if coin.delay > 0.0:
                coin.delay = max(0.0, coin.delay - dt)
                next_coins.append(coin)
                continue
            coin.elapsed += dt
            u = coin.elapsed / coin.duration
            if u >= 0.78 and not coin.impacted:
                coin.impacted = True
                self._on_coin_impact(coin.target_x, coin.target_y, coin.toast_text)
            if u < 1.0:
                next_coins.append(coin)
        self._coins = next_coins

        next_sparkles: list[_Sparkle] = []
        for sp in self._sparkles:
            sp.elapsed += dt
            if sp.elapsed < sp.duration:
                sp.x += sp.vx * dt
                sp.y += sp.vy * dt
                if sp.kind != "heart":
                    sp.vy += 65.0 * dt
                next_sparkles.append(sp)
        self._sparkles = next_sparkles

        next_toasts: list[_FloatingToast] = []
        for toast in self._toasts:
            toast.elapsed += dt
            if toast.elapsed < toast.duration:
                next_toasts.append(toast)
        self._toasts = next_toasts

        self._glow_alpha = max(0.0, self._glow_alpha - dt * 2.4)
        self._paw_wave = max(0.0, self._paw_wave - dt * 2.2)
        self._mallet_anim = max(0.0, self._mallet_anim - dt * 5.0)
        self._ripple = max(0.0, self._ripple - dt * 2.3)

        # Damped spring bounce
        stiffness = 210.0
        damping = 14.5
        acc_x = -stiffness * (self._scale_x - 1.0) - damping * self._vel_x
        acc_y = -stiffness * (self._scale_y - 1.0) - damping * self._vel_y
        self._vel_x += acc_x * dt
        self._vel_y += acc_y * dt
        self._scale_x = max(0.80, min(1.24, self._scale_x + self._vel_x * dt))
        self._scale_y = max(0.76, min(1.22, self._scale_y + self._vel_y * dt))

        spring_settled = (
            abs(self._scale_x - 1.0) < 0.0025
            and abs(self._scale_y - 1.0) < 0.0025
            and abs(self._vel_x) < 0.015
            and abs(self._vel_y) < 0.015
        )
        if spring_settled:
            self._scale_x = 1.0
            self._scale_y = 1.0
            self._vel_x = 0.0
            self._vel_y = 0.0

        return bool(
            self._coins
            or self._sparkles
            or self._toasts
            or self._glow_alpha > 0.01
            or self._paw_wave > 0.01
            or self._mallet_anim > 0.01
            or self._ripple > 0.01
            or not spring_settled
        )

    def _on_coin_impact(self, tx: float, ty: float, toast_text: str) -> None:
        self._vel_x = min(4.2, self._vel_x + 3.2)
        self._vel_y = max(-4.2, self._vel_y - 3.5)
        self._glow_alpha = 1.0

        if self._style == "pet":
            self._paw_wave = 1.0

        sp_kind = "dot" if self._style == "cyber" else "star"
        sp_color = "#FF4D4F" if self._style == "cyber" else "#FBBF24"
        toast_colors = {
            "bag_playful": "#C2410C",
            "pet": "#D97706",
            "cyber": "#FCA5A5",
            "muyu": "#FDE68A",
        }
        for idx in range(5):
            angle = -math.pi * (0.18 + 0.64 * (idx / 4.0)) + random.uniform(-0.12, 0.12)
            speed = random.uniform(24.0, 44.0)
            self._sparkles.append(
                _Sparkle(
                    x=tx + random.uniform(-5.0, 5.0),
                    y=ty - 10.0,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    size=random.uniform(3.0, 4.6),
                    color=sp_color,
                    duration=random.uniform(0.36, 0.48),
                    kind=sp_kind,
                )
            )

        if toast_text:
            toast_y = 16.0 if self._style == "pet" else max(20.0, ty - 16.0)
            self._toasts.append(
                _FloatingToast(
                    text=toast_text,
                    x=tx if self._style != "cyber" else 44.0,
                    y=toast_y,
                    color=toast_colors.get(self._style, "#C2410C"),
                )
            )
        self._cap_particles()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        if self._style == "bag_playful":
            self._paint_bag_stage(painter, _BAG_PALETTES["playful"])
        elif self._style == "pet":
            self._paint_pet_stage(painter)
        elif self._style == "cyber":
            self._paint_cyber_stage(painter)
        elif self._style == "muyu":
            self._paint_muyu_stage(painter)

        for sp in self._sparkles:
            self._paint_sparkle(painter, sp)
        for toast in self._toasts:
            self._paint_toast(painter, toast)

    # ------------------------------------------------------------------
    # Style 1: Playful Money Bag
    # ------------------------------------------------------------------
    def _paint_bag_stage(self, painter: QPainter, pal: _BagPalette) -> None:
        fullness = 0.94 + 0.11 * self._progress
        shadow_rx = 22.0 * fullness * self._scale_x
        shadow_rect = QRectF(self.CX - shadow_rx, self.BASE_Y - 3.5, shadow_rx * 2.0, 7.0)
        shadow_grad = QRadialGradient(shadow_rect.center(), shadow_rx)
        shadow_grad.setColorAt(0.0, QColor(0, 0, 0, pal.shadow_alpha))
        shadow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(shadow_grad)
        painter.drawEllipse(shadow_rect)

        if self._glow_alpha > 0.01:
            self._paint_glow(painter, QPointF(self.CX, 42.0), 28.0, pal.glow_color, 90)

        painter.save()
        painter.translate(self.CX, self.BASE_Y)
        painter.scale(fullness * self._scale_x, fullness * self._scale_y)
        self._paint_bag_back_mouth(painter, pal)
        painter.restore()

        for coin in self._coins:
            if coin.delay <= 0.0:
                self._paint_coin(painter, coin, pal.coin_light, pal.coin_mid, pal.coin_dark, pal.coin_rim)

        painter.save()
        painter.translate(self.CX, self.BASE_Y)
        painter.scale(fullness * self._scale_x, fullness * self._scale_y)
        self._paint_bag_front_body(painter, pal)
        painter.restore()

    def _paint_bag_back_mouth(self, painter: QPainter, pal: _BagPalette) -> None:
        back_ruffle = QPainterPath()
        back_ruffle.moveTo(-10.0, -32.0)
        back_ruffle.cubicTo(-13.0, -36.0, -15.0, -40.5, -11.5, -42.0)
        back_ruffle.cubicTo(-6.0, -40.5, -3.0, -43.0, 0.0, -42.5)
        back_ruffle.cubicTo(3.5, -43.0, 6.5, -40.5, 11.5, -42.0)
        back_ruffle.cubicTo(15.0, -40.5, 13.0, -36.0, 10.0, -32.0)
        back_ruffle.closeSubpath()

        ruffle_grad = QLinearGradient(0.0, -43.0, 0.0, -32.0)
        ruffle_grad.setColorAt(0.0, QColor(pal.bag_light))
        ruffle_grad.setColorAt(1.0, QColor(pal.bag_mid))
        painter.setBrush(ruffle_grad)
        painter.setPen(QPen(QColor(pal.bag_stroke), 1.1))
        painter.drawPath(back_ruffle)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(pal.mouth_cavity))
        painter.drawEllipse(QRectF(-9.5, -39.5, 19.0, 8.5))
        if self._progress >= 0.45:
            painter.setBrush(QColor(pal.coin_mid))
            painter.drawEllipse(QRectF(-5.5, -37.2, 11.0, 4.2))

    def _paint_bag_front_body(self, painter: QPainter, pal: _BagPalette) -> None:
        body = QPainterPath()
        body.moveTo(-9.5, -32.0)
        body.cubicTo(-22.0, -25.0, -26.5, -10.5, -21.0, -3.0)
        body.cubicTo(-16.0, 1.2, 16.0, 1.2, 21.0, -3.0)
        body.cubicTo(26.5, -10.5, 22.0, -25.0, 9.5, -32.0)
        body.cubicTo(4.0, -34.2, -4.0, -34.2, -9.5, -32.0)
        body.closeSubpath()

        body_grad = QRadialGradient(QPointF(-6.0, -20.0), 30.0)
        body_grad.setColorAt(0.0, QColor(pal.bag_light))
        body_grad.setColorAt(0.55, QColor(pal.bag_mid))
        body_grad.setColorAt(1.0, QColor(pal.bag_dark))
        painter.setBrush(body_grad)
        painter.setPen(QPen(QColor(pal.bag_stroke), 1.2))
        painter.drawPath(body)

        front_lip = QPainterPath()
        front_lip.moveTo(-10.2, -31.8)
        front_lip.cubicTo(-13.0, -34.5, -13.0, -37.2, -9.8, -37.8)
        front_lip.cubicTo(-5.0, -34.2, 5.0, -34.2, 9.8, -37.8)
        front_lip.cubicTo(13.0, -37.2, 13.0, -34.5, 10.2, -31.8)
        front_lip.closeSubpath()
        lip_grad = QLinearGradient(0.0, -38.0, 0.0, -31.5)
        lip_grad.setColorAt(0.0, QColor(pal.bag_light))
        lip_grad.setColorAt(1.0, QColor(pal.bag_mid))
        painter.setBrush(lip_grad)
        painter.setPen(QPen(QColor(pal.bag_stroke), 1.0))
        painter.drawPath(front_lip)

        painter.setPen(QPen(QColor(255, 255, 255, 78), 2.1, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        hl = QPainterPath()
        hl.moveTo(-15.5, -18.5)
        hl.cubicTo(-17.8, -13.0, -17.0, -8.0, -13.5, -5.0)
        painter.drawPath(hl)

        painter.setPen(QPen(QColor(pal.bag_stroke), 0.9, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(-4.5, -29.5), QPointF(-7.0, -24.0))
        painter.drawLine(QPointF(4.5, -29.5), QPointF(7.0, -24.0))

        painter.setPen(QPen(QColor(pal.ribbon_stroke), 0.9))
        painter.setBrush(QColor(pal.ribbon_fill))
        painter.drawRoundedRect(QRectF(-10.5, -33.2, 21.0, 3.2), 1.5, 1.5)

        left_loop = QPainterPath()
        left_loop.moveTo(0.0, -31.5)
        left_loop.cubicTo(-5.5, -35.0, -7.5, -29.0, 0.0, -31.0)
        right_loop = QPainterPath()
        right_loop.moveTo(0.0, -31.5)
        right_loop.cubicTo(5.5, -35.0, 7.5, -29.0, 0.0, -31.0)
        painter.drawPath(left_loop)
        painter.drawPath(right_loop)

        painter.setPen(QPen(QColor(pal.ribbon_fill), 1.8, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(-0.5, -30.8), QPointF(-4.0, -26.0))
        painter.drawLine(QPointF(0.5, -30.8), QPointF(3.8, -26.2))
        painter.setPen(QPen(QColor(pal.ribbon_stroke), 0.8))
        painter.setBrush(QColor(pal.ribbon_fill))
        painter.drawEllipse(QPointF(0.0, -31.4), 2.1, 2.1)

        painter.setFont(QFont("Microsoft YaHei UI", 12, QFont.Bold))
        painter.setPen(QColor(pal.emblem_color))
        painter.drawText(QRectF(-14.0, -23.5, 28.0, 19.0), Qt.AlignCenter, self._currency_symbol)

    # ------------------------------------------------------------------
    # Style 2: Lucky Cat Pet + Coin Pouch (Status Reactive)
    # ------------------------------------------------------------------
    def _paint_pet_stage(self, painter: QPainter) -> None:
        sg = QRadialGradient(QPointF(self.CX, self.BASE_Y - 1.5), 24.0)
        sg.setColorAt(0.0, QColor(120, 65, 20, 52))
        sg.setColorAt(1.0, QColor(120, 65, 20, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(sg)
        painter.drawEllipse(QRectF(self.CX - 23.0, self.BASE_Y - 4.0, 46.0, 7.0))

        if self._glow_alpha > 0.01:
            self._paint_glow(painter, QPointF(self.CX, 54.0), 28.0, "#F59E0B", 75)

        painter.save()
        painter.translate(self.CX, self.BASE_Y)
        painter.scale(self._scale_x, self._scale_y)

        for sign in (-1.0, 1.0):
            ear = QPainterPath()
            ear.moveTo(sign * 15.0, -34.0)
            ear.lineTo(sign * 18.0, -48.0)
            ear.lineTo(sign * 5.0, -40.0)
            ear.closeSubpath()
            painter.setBrush(QColor("#FFFDF9"))
            painter.setPen(QPen(QColor("#B48358"), 1.1))
            painter.drawPath(ear)

            inner_ear = QPainterPath()
            inner_ear.moveTo(sign * 14.0, -36.0)
            inner_ear.lineTo(sign * 16.0, -44.0)
            inner_ear.lineTo(sign * 7.5, -39.0)
            inner_ear.closeSubpath()
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#FDA4AF"))
            painter.drawPath(inner_ear)

        body = QPainterPath()
        body.moveTo(-13.0, -24.0)
        body.cubicTo(-20.0, -14.0, -21.0, -2.0, -13.0, 0.0)
        body.lineTo(13.0, 0.0)
        body.cubicTo(21.0, -2.0, 20.0, -14.0, 13.0, -24.0)
        body.closeSubpath()
        body_grad = QLinearGradient(0.0, -25.0, 0.0, 0.0)
        body_grad.setColorAt(0.0, QColor("#FFFFFF"))
        body_grad.setColorAt(1.0, QColor("#FDEBD0"))
        painter.setBrush(body_grad)
        painter.setPen(QPen(QColor("#B48358"), 1.1))
        painter.drawPath(body)

        wave_deg = -18.0 * math.sin(self._paw_wave * math.pi)
        painter.save()
        painter.translate(-15.0, -17.0)
        painter.rotate(wave_deg)
        painter.setBrush(QColor("#FFFFFF"))
        painter.setPen(QPen(QColor("#B48358"), 1.1))
        painter.drawRoundedRect(QRectF(-5.5, -14.0, 9.0, 15.0), 4.5, 4.5)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#FDA4AF"))
        painter.drawEllipse(QPointF(-1.0, -10.5), 2.2, 1.8)
        painter.restore()

        head_rect = QRectF(-17.0, -43.0, 34.0, 24.0)
        head_grad = QLinearGradient(0.0, -43.0, 0.0, -19.0)
        head_grad.setColorAt(0.0, QColor("#FFFFFF"))
        head_grad.setColorAt(1.0, QColor("#FFF5E8"))
        painter.setBrush(head_grad)
        painter.setPen(QPen(QColor("#B48358"), 1.1))
        painter.drawEllipse(head_rect)

        painter.setPen(QPen(QColor("#991B1B"), 0.8))
        painter.setBrush(QColor("#EF4444"))
        painter.drawRoundedRect(QRectF(-12.5, -22.0, 25.0, 3.6), 1.8, 1.8)
        painter.setPen(QPen(QColor("#B45309"), 0.8))
        painter.setBrush(QColor("#FBBF24"))
        painter.drawEllipse(QPointF(0.0, -18.5), 3.0, 3.0)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(251, 113, 133, 110))
        painter.drawEllipse(QPointF(-10.5, -27.5), 3.0, 1.8)
        painter.drawEllipse(QPointF(10.5, -27.5), 3.0, 1.8)

        if self._status == WorkStatus.LUNCH:
            painter.setPen(QPen(QColor("#4A3728"), 1.5, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(-10.5, -33.5, 6.0, 4.0), 180 * 16, 180 * 16)
            painter.drawArc(QRectF(4.5, -33.5, 6.0, 4.0), 180 * 16, 180 * 16)
            painter.setFont(QFont("Cascadia Mono", 7, QFont.Bold))
            painter.setPen(QColor("#9A7B5C"))
            painter.drawText(QPointF(16.0, -40.0), "zZ")
        elif self._status == WorkStatus.AFTER_WORK:
            painter.setPen(QPen(QColor("#4A3728"), 1.6, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(-10.5, -33.0, 6.0, 5.0), 0, 180 * 16)
            painter.drawArc(QRectF(4.5, -33.0, 6.0, 5.0), 0, 180 * 16)
        elif self._status == WorkStatus.REST_DAY:
            painter.setPen(QPen(QColor("#1E293B"), 1.0))
            painter.setBrush(QColor("#1E293B"))
            painter.drawRoundedRect(QRectF(-12.0, -34.5, 10.0, 5.5), 1.5, 1.5)
            painter.drawRoundedRect(QRectF(2.0, -34.5, 10.0, 5.5), 1.5, 1.5)
            painter.drawLine(QPointF(-2.0, -32.2), QPointF(2.0, -32.2))
        else:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#3E2723"))
            painter.drawEllipse(QPointF(-7.5, -31.5), 2.3, 2.6)
            painter.drawEllipse(QPointF(7.5, -31.5), 2.3, 2.6)
            painter.setBrush(QColor("#FFFFFF"))
            painter.drawEllipse(QPointF(-8.2, -32.4), 0.9, 0.9)
            painter.drawEllipse(QPointF(6.8, -32.4), 0.9, 0.9)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#FB7185"))
        painter.drawEllipse(QPointF(0.0, -28.0), 1.5, 1.1)
        painter.setPen(QPen(QColor("#5D4037"), 1.1, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(QRectF(-3.5, -27.5, 3.5, 2.8), 180 * 16, 180 * 16)
        painter.drawArc(QRectF(0.0, -27.5, 3.5, 2.8), 180 * 16, 180 * 16)

        pouch = QRectF(-9.5, -14.5, 19.0, 14.5)
        pg = QLinearGradient(pouch.topLeft(), pouch.bottomRight())
        pg.setColorAt(0.0, QColor("#FDE68A"))
        pg.setColorAt(1.0, QColor("#D97706"))
        painter.setBrush(pg)
        painter.setPen(QPen(QColor("#92400E"), 1.0))
        painter.drawRoundedRect(pouch, 6.0, 6.0)
        painter.setFont(QFont("Microsoft YaHei UI", 8, QFont.Bold))
        painter.setPen(QColor("#78350F"))
        painter.drawText(pouch, Qt.AlignCenter, self._currency_symbol)

        painter.restore()

        for coin in self._coins:
            if coin.delay <= 0.0:
                self._paint_coin(painter, coin, "#FEF08A", "#F59E0B", "#B45309", "#D97706")

    # ------------------------------------------------------------------
    # Style 3: Red A-Share Stock Market Terminal (红盘行情)
    # ------------------------------------------------------------------
    def _paint_cyber_stage(self, painter: QPainter) -> None:
        panel = QRectF(4.0, 10.0, 76.0, 68.0)
        painter.setBrush(QColor(26, 11, 14, 190))
        painter.setPen(QPen(QColor(239, 68, 68, 85), 1.0))
        painter.drawRoundedRect(panel, 7.0, 7.0)

        # Subtle terminal grid
        painter.setPen(QPen(QColor(255, 255, 255, 16), 0.8))
        for y in (26.0, 44.0, 62.0):
            painter.drawLine(QPointF(panel.left() + 4, y), QPointF(panel.right() - 4, y))
        for x in (22.0, 42.0, 62.0):
            painter.drawLine(QPointF(x, panel.top() + 4), QPointF(x, panel.bottom() - 4))

        pts: list[QPointF] = []
        x0, x1 = panel.left() + 7.0, panel.right() - 15.0
        y_bot, y_top = panel.bottom() - 9.0, panel.top() + 10.0
        n = len(self._cyber_points)
        for idx, val in enumerate(self._cyber_points):
            px = x0 + (x1 - x0) * (idx / max(1, n - 1))
            py = y_bot - (y_bot - y_top) * val
            pts.append(QPointF(px, py))

        if len(pts) >= 2:
            area = QPainterPath()
            area.moveTo(pts[0].x(), y_bot)
            for p in pts:
                area.lineTo(p)
            area.lineTo(pts[-1].x(), y_bot)
            area.closeSubpath()

            area_grad = QLinearGradient(0.0, y_top, 0.0, y_bot)
            area_grad.setColorAt(0.0, QColor(239, 68, 68, 92))
            area_grad.setColorAt(1.0, QColor(239, 68, 68, 4))
            painter.setPen(Qt.NoPen)
            painter.fillPath(area, area_grad)

            # A-share style: red bullish candlesticks, rare green pullback tick
            for idx in range(1, len(pts) - 1, 2):
                p = pts[idx]
                bull = self._cyber_points[idx] >= self._cyber_points[idx - 1]
                c = QColor("#FF4D4F" if bull else "#22C55E")
                painter.setPen(QPen(c, 1.0))
                painter.drawLine(QPointF(p.x(), p.y() - 3.5), QPointF(p.x(), p.y() + 3.5))
                painter.setBrush(c)
                painter.drawRect(QRectF(p.x() - 1.5, p.y() - 1.8, 3.0, 3.6))

            line_path = QPainterPath()
            line_path.moveTo(pts[0])
            for p in pts[1:]:
                line_path.lineTo(p)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor("#FF4D4F"), 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPath(line_path)

            tip = pts[-1]
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 77, 79, 105))
            painter.drawEllipse(tip, 4.8, 4.8)
            painter.setBrush(QColor("#FECACA"))
            painter.drawEllipse(tip, 2.2, 2.2)

        # Red-trimmed hex vault at bottom-right
        vx, vy = 68.0, 62.0
        if self._glow_alpha > 0.01:
            self._paint_glow(painter, QPointF(vx, vy), 16.0, "#FF4D4F", 95)
        hex_path = QPainterPath()
        for k in range(6):
            ang = math.radians(k * 60.0 - 30.0)
            pt = QPointF(vx + math.cos(ang) * 8.5 * self._scale_x, vy + math.sin(ang) * 8.5 * self._scale_y)
            if k == 0:
                hex_path.moveTo(pt)
            else:
                hex_path.lineTo(pt)
        hex_path.closeSubpath()
        painter.setBrush(QColor("#1F0D11"))
        painter.setPen(QPen(QColor("#FF4D4F"), 1.3))
        painter.drawPath(hex_path)
        painter.setFont(QFont("Cascadia Mono", 8, QFont.Bold))
        painter.setPen(QColor("#FDE047"))
        painter.drawText(QRectF(vx - 7.0, vy - 7.0, 14.0, 14.0), Qt.AlignCenter, self._currency_symbol)

        for coin in self._coins:
            if coin.delay <= 0.0:
                u = max(0.0, min(1.0, coin.elapsed / coin.duration))
                px = coin.start_x + (coin.target_x - coin.start_x) * u
                py = coin.start_y + (coin.target_y - coin.start_y) * (u * u) - 10.0 * math.sin(u * math.pi)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(250, 204, 21, int(255 * (1.0 - max(0.0, u - 0.8) * 4.0))))
                painter.drawEllipse(QPointF(px, py), 3.2, 3.2)

    # ------------------------------------------------------------------
    # Style 4: Solo Electronic Wooden Fish (电子木鱼，敲正上方，频率可调)
    # ------------------------------------------------------------------
    def _paint_muyu_stage(self, painter: QPainter) -> None:
        fx, fy = 40.0, 75.0

        # Crimson-gold cushion shadow & pad beneath the wooden fish
        sg = QRadialGradient(QPointF(fx, fy + 1.0), 28.0)
        sg.setColorAt(0.0, QColor(30, 5, 5, 110))
        sg.setColorAt(1.0, QColor(30, 5, 5, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(sg)
        painter.drawEllipse(QRectF(fx - 28.0, fy - 2.0, 56.0, 7.0))

        cushion_rect = QRectF(fx - 26.0, fy - 7.5, 52.0, 9.0)
        cg = QLinearGradient(cushion_rect.topLeft(), cushion_rect.bottomLeft())
        cg.setColorAt(0.0, QColor("#DC2626"))
        cg.setColorAt(1.0, QColor("#7F1D1D"))
        painter.setBrush(cg)
        painter.setPen(QPen(QColor("#F59E0B"), 1.1))
        painter.drawRoundedRect(cushion_rect, 4.5, 4.5)

        if self._glow_alpha > 0.01:
            self._paint_glow(painter, QPointF(fx, fy - 24.0), 30.0, "#FDE047", 85)

        # Golden sound ripple expanding on each knock
        if self._ripple > 0.01:
            rr = 20.0 + (1.0 - self._ripple) * 18.0
            rc = QColor("#FDE047")
            rc.setAlpha(int(190 * self._ripple))
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(rc, 1.5))
            painter.drawEllipse(QPointF(fx, fy - 24.0), rr, rr * 0.70)

        # Sculpted wooden fish anchored on cushion
        painter.save()
        painter.translate(fx, fy - 4.0)
        painter.scale(self._scale_x, self._scale_y)

        fish_rect = QRectF(-23.0, -32.0, 46.0, 32.0)
        fg = QRadialGradient(QPointF(-7.0, -22.0), 32.0)
        fg.setColorAt(0.0, QColor("#F59E0B"))
        fg.setColorAt(0.45, QColor("#B45309"))
        fg.setColorAt(1.0, QColor("#5C1D0C"))
        painter.setBrush(fg)
        painter.setPen(QPen(QColor("#FBBF24"), 1.3))
        painter.drawEllipse(fish_rect)

        # Glossy top highlight crescent
        painter.setPen(QPen(QColor(254, 243, 199, 110), 2.2, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        hl = QPainterPath()
        hl.moveTo(-14.5, -22.5)
        hl.cubicTo(-8.0, -28.5, 3.0, -29.0, 10.0, -25.5)
        painter.drawPath(hl)

        # Carved wooden-fish acoustic slit & circular mouth hole
        painter.setPen(QPen(QColor("#2A0C04"), 2.8, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(-19.0, -14.0), QPointF(4.0, -14.0))
        painter.setBrush(QColor("#2A0C04"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(5.5, -14.0), 3.6, 3.6)

        # Subtle gold decorative swirl near tail
        painter.setPen(QPen(QColor("#FDE68A"), 1.0, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        painter.drawArc(QRectF(10.0, -20.0, 8.0, 10.0), -60 * 16, 150 * 16)
        painter.restore()

        # Wooden mallet poised above and striking dead-center on the top crown (x=40.0)
        painter.save()
        painter.translate(76.0, 36.0)
        if self._mallet_anim <= 0.0:
            swing = 28.0
        else:
            u = 1.0 - self._mallet_anim
            if u < 0.25:
                swing = 28.0 * (1.0 - (u / 0.25) ** 2)
            else:
                r = (u - 0.25) / 0.75
                swing = 28.0 * (1.0 - (1.0 - r) ** 2)
        painter.rotate(swing)
        painter.setPen(QPen(QColor("#FDE68A"), 2.6, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(QPointF(0.0, 0.0), QPointF(-33.5, 0.0))
        painter.setBrush(QColor("#F59E0B"))
        painter.setPen(QPen(QColor("#78350F"), 1.0))
        painter.drawEllipse(QPointF(-36.0, 0.0), 4.8, 4.8)
        painter.restore()

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------
    def _paint_glow(
        self, painter: QPainter, center: QPointF, radius: float, color_hex: str, max_alpha: int
    ) -> None:
        grad = QRadialGradient(center, radius)
        inner = QColor(color_hex)
        inner.setAlpha(int(max_alpha * self._glow_alpha))
        outer = QColor(color_hex)
        outer.setAlpha(0)
        grad.setColorAt(0.0, inner)
        grad.setColorAt(1.0, outer)
        painter.setPen(Qt.NoPen)
        painter.setBrush(grad)
        painter.drawEllipse(center, radius, radius)

    def _paint_coin(
        self,
        painter: QPainter,
        coin: _FallingCoin,
        c_light: str,
        c_mid: str,
        c_dark: str,
        c_rim: str,
    ) -> None:
        u = max(0.0, min(1.0, coin.elapsed / coin.duration))
        x = coin.target_x + (coin.start_x - coin.target_x) * ((1.0 - u) ** 1.5)
        y = coin.start_y + (coin.target_y - coin.start_y) * (u * u)

        alpha = 1.0 if u <= 0.82 else max(0.0, 1.0 - (u - 0.82) / 0.18)
        spin = abs(math.cos(coin.spin_phase + coin.elapsed * coin.spin_speed))
        rx = max(1.6, coin.radius * spin)
        ry = coin.radius

        painter.save()
        painter.setOpacity(alpha)
        if rx < ry * 0.72:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(c_dark))
            painter.drawEllipse(QRectF(x - rx + 1.3, y - ry, rx * 2.0, ry * 2.0))

        rect = QRectF(x - rx, y - ry, rx * 2.0, ry * 2.0)
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, QColor(c_light))
        grad.setColorAt(0.55, QColor(c_mid))
        grad.setColorAt(1.0, QColor(c_dark))
        painter.setBrush(grad)
        painter.setPen(QPen(QColor(c_rim), 1.0))
        painter.drawEllipse(rect)

        if rx >= 3.2:
            inner = rect.adjusted(rx * 0.28, ry * 0.24, -rx * 0.28, -ry * 0.24)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor(c_light), 0.85))
            painter.drawEllipse(inner)
        painter.restore()

    def _paint_sparkle(self, painter: QPainter, sp: _Sparkle) -> None:
        u = max(0.0, min(1.0, sp.elapsed / sp.duration))
        alpha = max(0.0, 1.0 - u * u)
        r = sp.size * (1.0 - 0.3 * u)

        painter.save()
        painter.setOpacity(alpha)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(sp.color))

        if sp.kind == "dot":
            painter.drawEllipse(QPointF(sp.x, sp.y), r * 0.65, r * 0.65)
        elif sp.kind == "heart":
            heart = QPainterPath()
            s = r * 0.9
            heart.moveTo(sp.x, sp.y + s * 0.65)
            heart.cubicTo(sp.x - s * 1.4, sp.y - s * 0.1, sp.x - s * 0.6, sp.y - s * 1.0, sp.x, sp.y - s * 0.35)
            heart.cubicTo(sp.x + s * 0.6, sp.y - s * 1.0, sp.x + s * 1.4, sp.y - s * 0.1, sp.x, sp.y + s * 0.65)
            painter.drawPath(heart)
        else:
            path = QPainterPath()
            path.moveTo(sp.x, sp.y - r)
            path.quadTo(sp.x, sp.y, sp.x + r, sp.y)
            path.quadTo(sp.x, sp.y, sp.x, sp.y + r)
            path.quadTo(sp.x, sp.y, sp.x - r, sp.y)
            path.quadTo(sp.x, sp.y, sp.x, sp.y - r)
            painter.drawPath(path)

        painter.restore()

    def _paint_toast(self, painter: QPainter, toast: _FloatingToast) -> None:
        u = max(0.0, min(1.0, toast.elapsed / toast.duration))
        alpha = int(245 * (1.0 - u * u))
        y = toast.y - u * 16.0
        color = QColor(toast.color)
        color.setAlpha(max(0, min(255, alpha)))

        painter.save()
        painter.setPen(color)
        font = QFont("Cascadia Mono", toast.font_px, QFont.Bold)
        font.setPixelSize(toast.font_px)
        painter.setFont(font)
        rect = QRectF(toast.x - 42.0, y - 10.0, 84.0, 20.0)
        painter.drawText(rect, Qt.AlignCenter, toast.text)
        painter.restore()
