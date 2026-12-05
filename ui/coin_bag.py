"""60fps QPainter vector animation of spinning gold coins dropping into a money bag."""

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


@dataclass
class _FallingCoin:
    start_x: float
    start_y: float
    target_y: float
    radius: float
    spin_phase: float
    spin_speed: float
    delay: float
    elapsed: float = 0.0
    duration: float = 0.36
    impacted: bool = False
    toast_text: str = ""


@dataclass
class _Sparkle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    elapsed: float = 0.0
    duration: float = 0.42


@dataclass
class _FloatingToast:
    text: str
    x: float
    y: float
    elapsed: float = 0.0
    duration: float = 0.72


@dataclass(frozen=True)
class _BagPalette:
    bag_light: str
    bag_mid: str
    bag_dark: str
    bag_stroke: str
    mouth_cavity: str
    ribbon_fill: str
    ribbon_stroke: str
    emblem_color: str
    coin_light: str
    coin_mid: str
    coin_dark: str
    coin_rim: str
    sparkle_color: str
    toast_color: str
    glow_color: str
    shadow_alpha: int


_BAG_PALETTES: dict[str, _BagPalette] = {
    "playful": _BagPalette(
        bag_light="#FFE7A3",
        bag_mid="#F6B94E",
        bag_dark="#D4841D",
        bag_stroke="#9C570A",
        mouth_cavity="#5C2D08",
        ribbon_fill="#EF4444",
        ribbon_stroke="#991B1B",
        emblem_color="#8C4805",
        coin_light="#FEF08A",
        coin_mid="#F59E0B",
        coin_dark="#B45309",
        coin_rim="#D97706",
        sparkle_color="#FBBF24",
        toast_color="#C2410C",
        glow_color="#F59E0B",
        shadow_alpha=52,
    ),
    "dark": _BagPalette(
        bag_light="#E2B96B",
        bag_mid="#B58336",
        bag_dark="#6E4A18",
        bag_stroke="#E8C067",
        mouth_cavity="#221508",
        ribbon_fill="#D97706",
        ribbon_stroke="#78350F",
        emblem_color="#FEF3C7",
        coin_light="#FEF3C7",
        coin_mid="#E8C067",
        coin_dark="#A16207",
        coin_rim="#B45309",
        sparkle_color="#FDE68A",
        toast_color="#E8C067",
        glow_color="#E8C067",
        shadow_alpha=85,
    ),
}


class CoinBagWidget(QWidget):
    """Animated vector money bag that catches dropping gold coins with spring bounce."""

    WIDGET_W = 78
    WIDGET_H = 84
    BAG_CX = 39.0
    BAG_BASE_Y = 78.0
    MOUTH_Y = 44.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(self.WIDGET_W, self.WIDGET_H)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self._palette: _BagPalette = _BAG_PALETTES["dark"]
        self._currency_symbol: str = "¥"
        self._progress: float = 0.0

        self._coins: list[_FallingCoin] = []
        self._sparkles: list[_Sparkle] = []
        self._toasts: list[_FloatingToast] = []

        # Damped spring state for bag squash & stretch
        self._scale_x: float = 1.0
        self._scale_y: float = 1.0
        self._vel_x: float = 0.0
        self._vel_y: float = 0.0
        self._glow_alpha: float = 0.0

        self._last_step_time: float = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame)

    @property
    def is_animating(self) -> bool:
        return self._timer.isActive()

    def set_style(self, theme_key: str) -> None:
        self._palette = _BAG_PALETTES.get(theme_key, _BAG_PALETTES["dark"])
        self.update()

    def set_currency_symbol(self, symbol: str) -> None:
        cleaned = (symbol or "¥").strip()
        self._currency_symbol = cleaned[0] if cleaned else "¥"
        self.update()

    def set_progress(self, progress: float) -> None:
        self._progress = max(0.0, min(1.0, float(progress)))
        self.update()

    def clear_animations(self) -> None:
        """Stop animation timer and reset particles and spring state."""
        self._timer.stop()
        self._coins.clear()
        self._sparkles.clear()
        self._toasts.clear()
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._vel_x = 0.0
        self._vel_y = 0.0
        self._glow_alpha = 0.0
        self.update()

    def trigger_coin_drop(self, toast_text: str = "", count: int = 1) -> None:
        """Spawn `count` gold coins dropping into the bag."""
        total = max(1, min(6, count))
        for idx in range(total):
            jitter = random.uniform(-9.0, 9.0) if idx > 0 or total > 1 else random.uniform(-4.5, 4.5)
            self._coins.append(
                _FallingCoin(
                    start_x=self.BAG_CX + jitter,
                    start_y=5.0,
                    target_y=self.MOUTH_Y + 7.0,
                    radius=6.6,
                    spin_phase=random.uniform(0.0, math.pi),
                    spin_speed=random.uniform(2.3, 3.2) * math.pi,
                    delay=idx * 0.085,
                    duration=0.35,
                    toast_text=toast_text if idx == 0 else "",
                )
            )
        self._ensure_timer_running()

    def trigger_poke_burst(self) -> None:
        """Squish the bag playfully and shower 3 celebratory coins."""
        self._vel_x += 3.2
        self._vel_y -= 3.6
        self._glow_alpha = max(self._glow_alpha, 0.8)
        self.trigger_coin_drop(toast_text="", count=3)

    def set_preview_snapshot(self, toast_text: str = "+¥0.03") -> None:
        """Set a deterministic mid-drop visual frame for screenshots."""
        self._timer.stop()
        self._coins = [
            _FallingCoin(
                start_x=self.BAG_CX - 3.5,
                start_y=5.0,
                target_y=self.MOUTH_Y + 7.0,
                radius=6.8,
                spin_phase=0.35,
                spin_speed=2.4 * math.pi,
                delay=0.0,
                elapsed=0.11,
                duration=0.35,
                impacted=False,
                toast_text="",
            ),
            _FallingCoin(
                start_x=self.BAG_CX + 2.0,
                start_y=5.0,
                target_y=self.MOUTH_Y + 7.0,
                radius=6.8,
                spin_phase=0.2,
                spin_speed=2.2 * math.pi,
                delay=0.0,
                elapsed=0.275,
                duration=0.35,
                impacted=True,
                toast_text="",
            ),
        ]
        self._sparkles = [
            _Sparkle(x=self.BAG_CX - 15.0, y=28.0, vx=-18.0, vy=-22.0, size=4.6, elapsed=0.12),
            _Sparkle(x=self.BAG_CX + 16.0, y=25.0, vx=20.0, vy=-26.0, size=5.0, elapsed=0.10),
            _Sparkle(x=self.BAG_CX - 7.0, y=19.0, vx=-8.0, vy=-30.0, size=3.8, elapsed=0.15),
            _Sparkle(x=self.BAG_CX + 9.0, y=33.0, vx=14.0, vy=-16.0, size=3.4, elapsed=0.14),
        ]
        self._toasts = [
            _FloatingToast(text=toast_text, x=self.BAG_CX, y=24.0, elapsed=0.18)
        ] if toast_text else []
        self._scale_x = 1.09
        self._scale_y = 0.91
        self._vel_x = 0.0
        self._vel_y = 0.0
        self._glow_alpha = 0.68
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
        """Advance coins, sparkles, toasts, and spring bounce by `dt` seconds."""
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
                self._on_coin_impact(coin.toast_text)
            if u < 1.0:
                next_coins.append(coin)
        self._coins = next_coins

        next_sparkles: list[_Sparkle] = []
        for sp in self._sparkles:
            sp.elapsed += dt
            if sp.elapsed < sp.duration:
                sp.x += sp.vx * dt
                sp.y += sp.vy * dt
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

        # Damped spring for bottom-anchored squash & stretch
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
            or not spring_settled
        )

    def _on_coin_impact(self, toast_text: str) -> None:
        self._vel_x = min(4.4, self._vel_x + 3.6)
        self._vel_y = max(-4.4, self._vel_y - 3.9)
        self._glow_alpha = 1.0

        for idx in range(5):
            angle = -math.pi * (0.18 + 0.64 * (idx / 4.0)) + random.uniform(-0.12, 0.12)
            speed = random.uniform(28.0, 50.0)
            self._sparkles.append(
                _Sparkle(
                    x=self.BAG_CX + random.uniform(-5.0, 5.0),
                    y=self.MOUTH_Y - 5.0,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    size=random.uniform(3.2, 5.0),
                    duration=random.uniform(0.36, 0.48),
                )
            )

        if toast_text:
            self._toasts.append(
                _FloatingToast(
                    text=toast_text,
                    x=self.BAG_CX,
                    y=self.MOUTH_Y - 12.0,
                )
            )

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        pal = self._palette
        fullness = 0.94 + 0.11 * self._progress

        # 1. Soft contact shadow beneath bag base
        shadow_rx = 22.0 * fullness * self._scale_x
        shadow_rect = QRectF(self.BAG_CX - shadow_rx, self.BAG_BASE_Y - 3.5, shadow_rx * 2.0, 7.0)
        shadow_grad = QRadialGradient(shadow_rect.center(), shadow_rx)
        shadow_grad.setColorAt(0.0, QColor(0, 0, 0, pal.shadow_alpha))
        shadow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(shadow_grad)
        painter.drawEllipse(shadow_rect)

        # 2. Warm impact glow halo behind neck
        if self._glow_alpha > 0.01:
            glow_center = QPointF(self.BAG_CX, self.MOUTH_Y - 2.0)
            glow_r = 28.0
            glow_grad = QRadialGradient(glow_center, glow_r)
            c_inner = QColor(pal.glow_color)
            c_inner.setAlpha(int(90 * self._glow_alpha))
            c_outer = QColor(pal.glow_color)
            c_outer.setAlpha(0)
            glow_grad.setColorAt(0.0, c_inner)
            glow_grad.setColorAt(1.0, c_outer)
            painter.setBrush(glow_grad)
            painter.drawEllipse(glow_center, glow_r, glow_r)

        # 3. Back collar & dark mouth cavity (scaled from bottom anchor)
        painter.save()
        painter.translate(self.BAG_CX, self.BAG_BASE_Y)
        painter.scale(fullness * self._scale_x, fullness * self._scale_y)
        self._paint_bag_back_mouth(painter, pal)
        painter.restore()

        # 4. Falling spinning 3D coins (rendered BETWEEN back cavity and front lip!)
        for coin in self._coins:
            if coin.delay <= 0.0:
                self._paint_falling_coin(painter, coin, pal)

        # 5. Bag front belly, overlapping front collar lip, bow & emblem
        painter.save()
        painter.translate(self.BAG_CX, self.BAG_BASE_Y)
        painter.scale(fullness * self._scale_x, fullness * self._scale_y)
        self._paint_bag_front_body(painter, pal)
        painter.restore()

        # 6. Impact golden sparkles & rising "+¥0.03" micro-toast
        for sp in self._sparkles:
            self._paint_sparkle(painter, sp, pal)
        for toast in self._toasts:
            self._paint_toast(painter, toast, pal)

    def _paint_bag_back_mouth(self, painter: QPainter, pal: _BagPalette) -> None:
        # Back pleated ruffle rising above neck (y = -32..-42)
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

        # Dark mouth cavity inside ruffle
        cavity = QRectF(-9.5, -39.5, 19.0, 8.5)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(pal.mouth_cavity))
        painter.drawEllipse(cavity)

        # Subtle stacked gold glint peeking inside once bag starts filling
        if self._progress >= 0.45:
            glint = QRectF(-5.5, -37.2, 11.0, 4.2)
            painter.setBrush(QColor(pal.coin_mid))
            painter.drawEllipse(glint)

    def _paint_bag_front_body(self, painter: QPainter, pal: _BagPalette) -> None:
        # Main plump pouch silhouette anchored at y = 0
        body = QPainterPath()
        body.moveTo(-9.5, -32.0)
        body.cubicTo(-22.0, -25.0, -26.5, -10.5, -21.0, -3.0)
        body.cubicTo(-16.0, 1.2, 16.0, 1.2, 21.0, -3.0)
        body.cubicTo(26.5, -10.5, 22.0, -25.0, 9.5, -32.0)
        # Front collar lip swooping slightly down across neck so falling coin tucks behind it
        body.cubicTo(4.0, -34.2, -4.0, -34.2, -9.5, -32.0)
        body.closeSubpath()

        body_grad = QRadialGradient(QPointF(-6.0, -20.0), 30.0)
        body_grad.setColorAt(0.0, QColor(pal.bag_light))
        body_grad.setColorAt(0.55, QColor(pal.bag_mid))
        body_grad.setColorAt(1.0, QColor(pal.bag_dark))
        painter.setBrush(body_grad)
        painter.setPen(QPen(QColor(pal.bag_stroke), 1.2))
        painter.drawPath(body)

        # Front pleated lip rising slightly on the left/right edges of neck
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

        # Soft highlight crescent on upper-left belly
        hl_pen = QPen(QColor(255, 255, 255, 78), 2.1, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(hl_pen)
        painter.setBrush(Qt.NoBrush)
        hl_path = QPainterPath()
        hl_path.moveTo(-15.5, -18.5)
        hl_path.cubicTo(-17.8, -13.0, -17.0, -8.0, -13.5, -5.0)
        painter.drawPath(hl_path)

        # Subtle cloth fold creases radiating down from the cinched neck
        fold_pen = QPen(QColor(pal.bag_stroke), 0.9, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(fold_pen)
        painter.drawLine(QPointF(-4.5, -29.5), QPointF(-7.0, -24.0))
        painter.drawLine(QPointF(4.5, -29.5), QPointF(7.0, -24.0))

        # Drawstring cord & bow around neck (y = -32)
        painter.setPen(QPen(QColor(pal.ribbon_stroke), 0.9))
        painter.setBrush(QColor(pal.ribbon_fill))
        painter.drawRoundedRect(QRectF(-10.5, -33.2, 21.0, 3.2), 1.5, 1.5)

        # Bow loops + ribbon tails
        left_loop = QPainterPath()
        left_loop.moveTo(0.0, -31.5)
        left_loop.cubicTo(-5.5, -35.0, -7.5, -29.0, 0.0, -31.0)
        right_loop = QPainterPath()
        right_loop.moveTo(0.0, -31.5)
        right_loop.cubicTo(5.5, -35.0, 7.5, -29.0, 0.0, -31.0)
        painter.drawPath(left_loop)
        painter.drawPath(right_loop)

        tail_pen = QPen(QColor(pal.ribbon_fill), 1.8, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(tail_pen)
        painter.drawLine(QPointF(-0.5, -30.8), QPointF(-4.0, -26.0))
        painter.drawLine(QPointF(0.5, -30.8), QPointF(3.8, -26.2))
        painter.setPen(QPen(QColor(pal.ribbon_stroke), 0.8))
        painter.setBrush(QColor(pal.ribbon_fill))
        painter.drawEllipse(QPointF(0.0, -31.4), 2.1, 2.1)

        # Currency emblem stamped on pouch belly
        emblem_font = QFont("Microsoft YaHei UI", 12, QFont.Bold)
        painter.setFont(emblem_font)
        painter.setPen(QColor(pal.emblem_color))
        painter.drawText(QRectF(-14.0, -23.5, 28.0, 19.0), Qt.AlignCenter, self._currency_symbol)

    def _paint_falling_coin(
        self, painter: QPainter, coin: _FallingCoin, pal: _BagPalette
    ) -> None:
        u = max(0.0, min(1.0, coin.elapsed / coin.duration))
        x = self.BAG_CX + (coin.start_x - self.BAG_CX) * ((1.0 - u) ** 1.5)
        y = coin.start_y + (coin.target_y - coin.start_y) * (u * u)

        # Fade out smoothly only in the last 18% after passing inside the bag lip
        alpha = 1.0
        if u > 0.82:
            alpha = max(0.0, 1.0 - (u - 0.82) / 0.18)

        spin = abs(math.cos(coin.spin_phase + coin.elapsed * coin.spin_speed))
        rx = max(1.6, coin.radius * spin)
        ry = coin.radius

        painter.save()
        painter.setOpacity(alpha)

        # Metallic edge thickness when spinning edge-on
        if rx < ry * 0.72:
            edge_rect = QRectF(x - rx + 1.4, y - ry, rx * 2.0, ry * 2.0)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(pal.coin_dark))
            painter.drawEllipse(edge_rect)

        coin_rect = QRectF(x - rx, y - ry, rx * 2.0, ry * 2.0)
        grad = QLinearGradient(coin_rect.topLeft(), coin_rect.bottomRight())
        grad.setColorAt(0.0, QColor(pal.coin_light))
        grad.setColorAt(0.55, QColor(pal.coin_mid))
        grad.setColorAt(1.0, QColor(pal.coin_dark))
        painter.setBrush(grad)
        painter.setPen(QPen(QColor(pal.coin_rim), 1.0))
        painter.drawEllipse(coin_rect)

        if rx >= 3.2:
            inner = coin_rect.adjusted(rx * 0.28, ry * 0.24, -rx * 0.28, -ry * 0.24)
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor(pal.coin_light), 0.9))
            painter.drawEllipse(inner)

        painter.restore()

    def _paint_sparkle(self, painter: QPainter, sp: _Sparkle, pal: _BagPalette) -> None:
        u = max(0.0, min(1.0, sp.elapsed / sp.duration))
        alpha = max(0.0, 1.0 - u * u)
        r = sp.size * (1.0 - 0.35 * u)

        path = QPainterPath()
        path.moveTo(sp.x, sp.y - r)
        path.quadTo(sp.x, sp.y, sp.x + r, sp.y)
        path.quadTo(sp.x, sp.y, sp.x, sp.y + r)
        path.quadTo(sp.x, sp.y, sp.x - r, sp.y)
        path.quadTo(sp.x, sp.y, sp.x, sp.y - r)

        painter.save()
        painter.setOpacity(alpha)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(pal.sparkle_color))
        painter.drawPath(path)
        painter.restore()

    def _paint_toast(
        self, painter: QPainter, toast: _FloatingToast, pal: _BagPalette
    ) -> None:
        u = max(0.0, min(1.0, toast.elapsed / toast.duration))
        alpha = int(245 * (1.0 - u * u))
        y = toast.y - u * 18.0
        color = QColor(pal.toast_color)
        color.setAlpha(max(0, min(255, alpha)))

        painter.save()
        painter.setPen(color)
        painter.setFont(QFont("Cascadia Mono", 9, QFont.Bold))
        rect = QRectF(toast.x - 36.0, y - 9.0, 72.0, 18.0)
        painter.drawText(rect, Qt.AlignCenter, toast.text)
        painter.restore()
