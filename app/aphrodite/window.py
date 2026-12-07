"""Kedi boyunda (kare boyunda) şeffaf pencere. Tıklama alanı yalnızca kedinin şekli."""
from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QPainter, QRegion
from PySide6.QtWidgets import QWidget

from .sprites import Frame, mask_from_frame
from .xshape import set_input_region

_DRAG_THRESHOLD = 4  # piksel: bundan az oynarsa tıklama sayılır


class CatWindow(QWidget):
    clicked = Signal()
    drag_started = Signal()
    dragged = Signal(QPoint)   # fare imlecinin ekran konumu
    dropped = Signal(QPoint)
    entered = Signal()
    left = Signal()

    def __init__(self, size: int = 112) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_X11DoNotAcceptFocus)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedSize(size, size)
        self._frame: Frame | None = None
        self._mask_cache: dict[int, QRegion] = {}
        self._applied_key: int | None = None
        self._press_global: QPoint | None = None
        self._dragging = False

    # --- çizim ---
    def show_frame(self, frame: Frame, x: int, floor_y: int) -> None:
        """Pencereyi, karenin zemin noktası (x, floor_y-1) olacak şekilde taşır ve kareyi çizer.

        Sola bakış için çağıran taraf aynalanmış animasyonu verir (ax zaten aynalanmıştır).
        """
        self._frame = frame
        # GNOME pencereyi ekranın altından taşırmaz (2026-12-07 ölçümü: 112 px pencere en çok y=968'e konur).
        # Zemin noktası karenin altından yukarıdaysa (ay < 111) taşacak payı kesip pencereyi sınırda tutarız;
        # böylece GNOME ile kavga olmaz, kedi o kadar yukarıda durur. Tam oturması için karede ay = 111 olmalı.
        self.move(x - frame.ax, min(floor_y - 1 - frame.ay, floor_y - self.height()))
        self._apply_mask(frame)
        self.update()

    def _apply_mask(self, frame: Frame) -> None:
        key = frame.image.cacheKey()
        if key == self._applied_key:
            return
        region = self._mask_cache.get(key)
        if region is None:
            region = mask_from_frame(frame.image)
            if len(self._mask_cache) > 512:
                self._mask_cache.clear()
            self._mask_cache[key] = region
        self._applied_key = key
        if self.isVisible():
            self.setMask(region)
            set_input_region(int(self.winId()), region)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        if self._frame is not None:
            self._applied_key = None
            self._apply_mask(self._frame)

    def paintEvent(self, _e) -> None:
        if self._frame is None:
            return
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.drawImage(0, 0, self._frame.image)

    # --- fare ---
    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._press_global = e.globalPosition().toPoint()
            self._dragging = False

    def mouseMoveEvent(self, e) -> None:
        if self._press_global is None:
            return
        g = e.globalPosition().toPoint()
        if not self._dragging and (g - self._press_global).manhattanLength() >= _DRAG_THRESHOLD:
            self._dragging = True
            self.drag_started.emit()
        if self._dragging:
            self.dragged.emit(g)

    def mouseReleaseEvent(self, e) -> None:
        if self._press_global is None:
            return
        g = e.globalPosition().toPoint()
        was_drag = self._dragging
        self._press_global, self._dragging = None, False
        if was_drag:
            self.dropped.emit(g)
        else:
            self.clicked.emit()

    def enterEvent(self, e) -> None:
        super().enterEvent(e)
        self.entered.emit()

    def leaveEvent(self, e) -> None:
        super().leaveEvent(e)
        self.left.emit()
