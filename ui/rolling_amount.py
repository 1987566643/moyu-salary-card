"""Odometer-style smooth rolling numeric display widget."""

from __future__ import annotations

from dataclasses import dataclass
import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import QWidget


@dataclass
class _CharSlot:
    old_ch: str
    new_ch: str
    active: bool
    elapsed: float = 0.0
    duration: float = 0.22


class RollingAmountWidget(QWidget):
    """Displays formatted salary digits with smooth upward odometer rolling on change."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setFixedHeight(52)

        self._text: str = "0.00"
        self._color: QColor = QColor("#F5F6FA")
        self._max_width: int = 180
        self._pixel_font: bool = False
        self._rolling_enabled: bool = True
        self._roll_duration: float = 0.22
        self._font_px: int = 36

        self._slots: list[_CharSlot] = []
        self._last_step_time: float = time.monotonic()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame)

        self._recompute_font_size()

    @property
    def text(self) -> str:
        return self._text

    @property
    def is_animating(self) -> bool:
        return self._timer.isActive()

    def set_style(self, color_hex: str, max_width: int, pixel_font: bool = False) -> None:
        self._color = QColor(color_hex)
        self._max_width = max(80, max_width)
        self._pixel_font = pixel_font
        self._recompute_font_size()
        self.update()

    def set_rolling_enabled(self, enabled: bool) -> None:
        self._rolling_enabled = bool(enabled)
        if not self._rolling_enabled:
            self.snap()

    def set_roll_duration(self, seconds: float) -> None:
        self._roll_duration = max(0.06, min(0.22, float(seconds)))

    def snap(self) -> None:
        """Immediately finish any active digit roll."""
        self._timer.stop()
        self._slots = []
        self.update()

    def set_text(self, new_text: str, animate: bool = True) -> None:
        if new_text == self._text and not self._slots:
            return

        old_text = self._text
        self._text = new_text
        self._recompute_font_size()

        if (
            not animate
            or not self._rolling_enabled
            or not old_text
            or len(old_text) != len(new_text)
        ):
            self.snap()
            return

        slots: list[_CharSlot] = []
        has_change = False
        for idx, (o_ch, n_ch) in enumerate(zip(old_text, new_text)):
            changed = o_ch != n_ch
            if changed:
                has_change = True
            # Slight subtle stagger across changing digits for extra mechanical feel
            slots.append(
                _CharSlot(
                    old_ch=o_ch,
                    new_ch=n_ch,
                    active=changed,
                    elapsed=-0.012 * max(0, len(new_text) - 1 - idx) if changed else 0.0,
                    duration=self._roll_duration,
                )
            )

        if not has_change:
            self.snap()
            return

        self._slots = slots
        if not self._timer.isActive():
            self._last_step_time = time.monotonic()
            self._timer.start()
        self.update()

    def _build_font(self, px: int) -> QFont:
        family = "Consolas" if self._pixel_font else "Cascadia Mono"
        font = QFont(family)
        font.setStyleHint(QFont.Monospace)
        font.setWeight(QFont.Bold)
        font.setPixelSize(px)
        return font

    def _recompute_font_size(self) -> None:
        px = 36
        while px > 18:
            fm = QFontMetrics(self._build_font(px))
            if fm.horizontalAdvance(self._text) <= self._max_width:
                break
            px -= 2
        self._font_px = px

    def _on_frame(self) -> None:
        now = time.monotonic()
        dt = min(0.05, max(0.001, now - self._last_step_time))
        self._last_step_time = now
        still_active = self.advance(dt)
        self.update()
        if not still_active:
            self._timer.stop()
            self._slots = []

    def advance(self, dt: float) -> bool:
        """Advance active digit roll slots by `dt` seconds."""
        if not self._slots:
            return False

        any_active = False
        for slot in self._slots:
            if not slot.active:
                continue
            slot.elapsed += dt
            if slot.elapsed >= slot.duration:
                slot.elapsed = slot.duration
                slot.active = False
            else:
                any_active = True
        return any_active

    def paintEvent(self, event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.TextAntialiasing, not self._pixel_font)
        font = self._build_font(self._font_px)
        painter.setFont(font)
        fm = QFontMetrics(font)

        h = float(self.height())
        painter.setClipRect(self.rect())

        if not self._slots or len(self._slots) != len(self._text):
            painter.setPen(self._color)
            painter.drawText(QRectF(0.0, 0.0, float(self.width()), h), Qt.AlignLeft | Qt.AlignVCenter, self._text)
            return

        x = 0.0
        travel = min(h * 0.72, float(self._font_px) * 1.05)
        for slot in self._slots:
            ch_w = float(fm.horizontalAdvance(slot.new_ch))
            if not slot.active or slot.elapsed <= 0.0:
                ch = slot.old_ch if (slot.active and slot.elapsed <= 0.0) else slot.new_ch
                painter.setPen(self._color)
                painter.drawText(QRectF(x, 0.0, ch_w + 2.0, h), Qt.AlignLeft | Qt.AlignVCenter, ch)
            else:
                u = max(0.0, min(1.0, slot.elapsed / slot.duration))
                ease = 1.0 - (1.0 - u) ** 3

                old_color = QColor(self._color)
                old_color.setAlpha(int(255 * (1.0 - ease)))
                painter.setPen(old_color)
                painter.drawText(
                    QRectF(x, -ease * travel, ch_w + 2.0, h),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    slot.old_ch,
                )

                new_color = QColor(self._color)
                new_color.setAlpha(int(255 * min(1.0, ease * 1.15)))
                painter.setPen(new_color)
                painter.drawText(
                    QRectF(x, (1.0 - ease) * travel, ch_w + 2.0, h),
                    Qt.AlignLeft | Qt.AlignVCenter,
                    slot.new_ch,
                )

            x += ch_w
