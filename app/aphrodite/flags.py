"""Dil bayrakları: 16×11 piksel, kodla çizilir (net, en yakın komşu). `flag_image(kod)`; `FlagButton` panel başlığındaki düğme."""
from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPolygonF
from PySide6.QtWidgets import QWidget

W, H = 16, 11
_RED, _WHITE, _BLUE, _UKRED = QColor(0xE3, 0x0A, 0x17), QColor(255, 255, 255), QColor(0x1F, 0x3A, 0x8A), QColor(0xD0, 0x1F, 0x2E)


def _turkey() -> QImage:
    img = QImage(W, H, QImage.Format_ARGB32)
    img.fill(_RED)
    cx, cy = 5.0, 5.0
    for y in range(H):
        for x in range(W):
            px, py = x + 0.5, y + 0.5
            outer = (px - cx) ** 2 + (py - cy) ** 2 <= 3.6 ** 2
            inner = (px - (cx + 1.5)) ** 2 + (py - cy) ** 2 <= 2.9 ** 2
            if outer and not inner:
                img.setPixelColor(x, y, _WHITE)
    for x, y in ((10, 4), (9, 5), (10, 5), (11, 5), (10, 6), (9, 4), (11, 4), (9, 6), (11, 6)):
        img.setPixelColor(x, y, _WHITE)
    for x, y in ((9, 4), (11, 4), (9, 6), (11, 6)):   # köşeleri sil: artı biçimi, yıldız gibi okunur
        img.setPixelColor(x, y, _RED)
    img.setPixelColor(10, 3, _WHITE)
    img.setPixelColor(8, 5, _WHITE)
    img.setPixelColor(12, 5, _WHITE)
    img.setPixelColor(9, 7, _WHITE)
    img.setPixelColor(11, 7, _WHITE)
    return img


def _uk() -> QImage:
    img = QImage(W, H, QImage.Format_ARGB32)
    img.fill(_BLUE)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, False)
    for col, wd in ((_WHITE, 2.4), (_UKRED, 1.0)):
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        for a, b in (((0, 0), (W, H)), ((W, 0), (0, H))):
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = (dx * dx + dy * dy) ** 0.5
            nx, ny = -dy / n * wd / 2, dx / n * wd / 2
            p.drawPolygon(QPolygonF([QPointF(a[0] + nx, a[1] + ny), QPointF(b[0] + nx, b[1] + ny),
                                     QPointF(b[0] - nx, b[1] - ny), QPointF(a[0] - nx, a[1] - ny)]))
    p.end()
    for x in range(W):
        for y in range(H):
            if 6 <= x <= 9 or 4 <= y <= 6:
                img.setPixelColor(x, y, _WHITE)
            if 7 <= x <= 8 or y == 5:
                img.setPixelColor(x, y, _UKRED)
    return img


def flag_image(code: str) -> QImage:
    return _turkey() if code == "tr" else _uk()


class FlagButton(QWidget):
    """Tıklanınca `clicked(kod)`; etkin dil 1 px çerçeveli ve parlak, öteki soluk."""
    clicked = Signal(str)

    def __init__(self, code: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.code, self.active = code, False
        self._img = flag_image(code)
        self.setFixedSize(W + 4, H + 4)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)

    def set_active(self, on: bool) -> None:
        self.active = on
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setOpacity(1.0 if self.active else 0.4)
        p.drawImage(2, 2, self._img)
        if self.active:
            p.setPen(QColor(255, 255, 255, 230))
            p.drawRect(0, 0, self.width() - 1, self.height() - 1)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit(self.code)
