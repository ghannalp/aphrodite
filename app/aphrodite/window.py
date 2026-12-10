"""Kedi boyunda (kare boyunda) şeffaf pencere. Tıklama alanı yalnızca kedinin şekli."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QPainter, QRegion
from PySide6.QtWidgets import QWidget

from .sprites import Frame, frame_bbox, mask_from_frame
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
        self.setMinimumSize(1, 1)
        self.resize(size, size)
        self._size = size
        self._bbox = QRect(0, 0, size, size)
        self._region = QRegion()
        self._bbox_cache: dict[int, tuple[QRect, QRegion]] = {}
        self._applied_size = None
        self._click_through = False
        self._frame: Frame | None = None
        self._press_global: QPoint | None = None
        self._dragging = False

    # --- çizim ---
    def show_frame(self, frame: Frame, x: int, floor_y: int) -> None:
        """Pencereyi karenin opak piksellerinin sınır kutusuna kadar daraltır ve zemin noktası (x, floor_y-1) olacak
        şekilde yerleştirir (tek `setGeometry`). Sola bakış için çağıran taraf aynalanmış animasyonu verir.

        Sıkı pencere: GNOME/XWayland, bir kez tıklanan pencerenin dikdörtgeni içinde input şeklini görmezden
        gelebiliyor (2026-12-07 denemesi); pencere kediden büyük olmazsa kaybedilecek tıklama alanı kalmaz.
        """
        self._frame = frame
        key = frame.image.cacheKey()
        cached = self._bbox_cache.get(key)
        if cached is None:
            region = mask_from_frame(frame.image)
            bbox = region.boundingRect()
            if bbox.isEmpty():
                bbox = QRect(0, 0, 1, 1)
            cached = (bbox, region.translated(-bbox.topLeft()) if not region.isEmpty() else region)
            if len(self._bbox_cache) > 512:
                self._bbox_cache.clear()
            self._bbox_cache[key] = cached
        bbox, region = cached
        self._bbox, self._region = bbox, region
        # GNOME pencereyi ekranın altından taşırmaz; kutunun alt kenarı zeminin altına inmesin
        oy = min(floor_y - 1 - frame.ay, floor_y - (frame.oy + bbox.y() + bbox.height()))
        self.setGeometry(x - frame.ax + frame.ox + bbox.x(), oy + frame.oy + bbox.y(), bbox.width(), bbox.height())
        self._apply_mask(key)
        self.update()

    def _apply_mask(self, key: int, force: bool = False) -> None:
        sig = (key, self.width(), self.height(), self._click_through)
        if sig == self._applied_size and not force:
            return
        self._applied_size = sig
        if self.isVisible():
            self.setMask(self._region)
            set_input_region(int(self.winId()), QRegion() if self._click_through else self._region)

    def set_click_through(self, on: bool) -> None:
        """Açıkken pencere hiç tıklama/fare odağı almaz (görünüm aynı kalır)."""
        if on != self._click_through:
            self._click_through = on
            if self._frame is not None:
                self._apply_mask(self._frame.image.cacheKey())

    def reapply_input_region(self) -> None:
        if self._frame is not None:
            self._apply_mask(self._frame.image.cacheKey(), force=True)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        if self._frame is not None:
            self._apply_mask(self._frame.image.cacheKey(), force=True)

    def paintEvent(self, _e) -> None:
        if self._frame is None:
            return
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.drawImage(-self._bbox.x(), -self._bbox.y(), self._frame.image)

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
        self.reapply_input_region()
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
