"""Generate a multi-resolution Windows .ico file directly from the vector badge painter."""

from __future__ import annotations

from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter

from ui.icons import paint_app_badge

DEFAULT_SIZES: tuple[int, ...] = (16, 24, 32, 48, 64, 128, 256)


def _render_png_frame(size: int) -> bytes:
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    paint_app_badge(painter, size)
    painter.end()

    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    image.save(buf, "PNG")
    buf.close()
    return bytes(buf.data())


def build_ico_bytes(sizes: tuple[int, ...] = DEFAULT_SIZES) -> bytes:
    """Build a multi-size PNG-encoded Windows ICO payload in memory."""
    if QGuiApplication.instance() is None:
        QGuiApplication([])

    frames = [(s, _render_png_frame(s)) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)

    directory = bytearray()
    payload = bytearray()
    for size, png_data in frames:
        dim = 0 if size >= 256 else size
        directory.extend(
            struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png_data), offset)
        )
        payload.extend(png_data)
        offset += len(png_data)

    return header + bytes(directory) + bytes(payload)


def generate_icon(output_path: Path | None = None) -> Path:
    """Write the generated .ico file to `output_path` (defaults to assets/app.ico)."""
    target = output_path or (ROOT / "assets" / "app.ico")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(build_ico_bytes())
    return target


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    written = generate_icon(out)
    print(f"Generated icon: {written}")
