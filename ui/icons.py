"""Pure QPainter vector icons for tray, toolbar controls, and playful badge."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPen, QPixmap


def paint_golden_coin(painter: QPainter, rect: QRectF) -> None:
    """Paint a crisp stylized golden coin inside `rect`."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)

    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0.0, QColor("#FDE68A"))
    grad.setColorAt(0.55, QColor("#F59E0B"))
    grad.setColorAt(1.0, QColor("#D97706"))
    painter.setBrush(grad)
    painter.setPen(QPen(QColor("#B45309"), max(1.0, rect.width() * 0.06)))
    painter.drawEllipse(rect)

    inner = rect.adjusted(
        rect.width() * 0.18,
        rect.height() * 0.18,
        -rect.width() * 0.18,
        -rect.height() * 0.18,
    )
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QPen(QColor("#FEF3C7"), max(0.9, rect.width() * 0.05)))
    painter.drawEllipse(inner)

    cx = rect.center().x()
    cy = rect.center().y()
    w = rect.width()
    pen = QPen(QColor("#78350F"), max(1.1, w * 0.08), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)
    # Minimal ¥ glyph inside coin
    painter.drawLine(QPointF(cx - w * 0.14, cy - w * 0.17), QPointF(cx, cy - w * 0.02))
    painter.drawLine(QPointF(cx + w * 0.14, cy - w * 0.17), QPointF(cx, cy - w * 0.02))
    painter.drawLine(QPointF(cx, cy - w * 0.02), QPointF(cx, cy + w * 0.21))
    painter.drawLine(QPointF(cx - w * 0.14, cy + w * 0.04), QPointF(cx + w * 0.14, cy + w * 0.04))
    painter.drawLine(QPointF(cx - w * 0.12, cy + w * 0.13), QPointF(cx + w * 0.12, cy + w * 0.13))

    painter.restore()


def paint_app_badge(painter: QPainter, size: int) -> None:
    """Paint the rounded dark-and-gold coin app badge inside a `size x size` surface."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)

    margin = max(1.0, size * 0.047)
    bg_rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    bg_grad = QLinearGradient(bg_rect.topLeft(), bg_rect.bottomRight())
    bg_grad.setColorAt(0.0, QColor("#252A38"))
    bg_grad.setColorAt(1.0, QColor("#12151D"))
    painter.setBrush(bg_grad)
    painter.setPen(QPen(QColor("#E8C067"), max(1.0, size * 0.035)))
    painter.drawRoundedRect(bg_rect, size * 0.24, size * 0.24)

    coin_margin = size * 0.20
    paint_golden_coin(
        painter,
        QRectF(coin_margin, coin_margin, size - 2 * coin_margin, size - 2 * coin_margin),
    )
    painter.restore()


def create_tray_icon(size: int = 64) -> QIcon:
    """Create a rounded dark-and-gold badge icon for the tray and window."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    paint_app_badge(painter, size)
    painter.end()
    return QIcon(pixmap)


def create_tool_icon(name: str, color: QColor, size: int = 14) -> QIcon:
    """Create a crisp vector icon ('theme', 'pin', 'pin_filled', 'settings', 'hide')."""
    scale = 2
    px = size * scale
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    pen = QPen(color, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    painter.setPen(pen)

    if name == "theme":
        rect = QRectF(5, 5, px - 10, px - 10)
        painter.drawEllipse(rect)
        painter.setBrush(color)
        painter.setPen(Qt.NoPen)
        painter.drawPie(rect.adjusted(2, 2, -2, -2), 90 * 16, 180 * 16)
    elif name in ("pin", "pin_filled"):
        cx = px / 2
        if name == "pin_filled":
            painter.setBrush(color)
        painter.drawRoundedRect(QRectF(cx - 5, 5, 10, 8), 2, 2)
        painter.drawLine(QPointF(cx - 7, 15), QPointF(cx + 7, 15))
        painter.drawLine(QPointF(cx, 15), QPointF(cx, px - 4))
    elif name == "settings":
        cx = px / 2
        cy = px / 2
        r_outer = px * 0.34
        r_inner = px * 0.14
        import math

        for idx in range(8):
            angle = idx * (math.pi / 4.0)
            x1 = cx + math.cos(angle) * (r_outer - 2.0)
            y1 = cy + math.sin(angle) * (r_outer - 2.0)
            x2 = cx + math.cos(angle) * (r_outer + 2.5)
            y2 = cy + math.sin(angle) * (r_outer + 2.5)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), r_outer - 2.2, r_outer - 2.2)
        painter.drawEllipse(QPointF(cx, cy), r_inner, r_inner)
    elif name == "hide":
        painter.drawLine(QPointF(6, px / 2), QPointF(px - 6, px / 2))
        painter.drawLine(QPointF(px / 2 - 4, px / 2 + 5), QPointF(px / 2, px / 2 + 8))
        painter.drawLine(QPointF(px / 2 + 4, px / 2 + 5), QPointF(px / 2, px / 2 + 8))
    elif name == "close":
        m = 7.0
        painter.drawLine(QPointF(m, m), QPointF(px - m, px - m))
        painter.drawLine(QPointF(px - m, m), QPointF(m, px - m))

    painter.end()
    icon = QIcon()
    icon.addPixmap(pixmap)
    return icon
