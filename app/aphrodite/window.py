"""Kedi boyunda (kare boyunda) şeffaf pencere. Tıklama alanı yalnızca kedinin şekli."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QPainter, QRegion
from PySide6.QtWidgets import QWidget

from .sprites import Frame, frame_bbox, mask_from_frame
from .winflags import ab, count, make_sticky, no_focus_attrs, overlay_flags, skip_raise, x_raise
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
        super().__init__(None, overlay_flags())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        if no_focus_attrs():
            self.setAttribute(Qt.WA_X11DoNotAcceptFocus)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMinimumSize(1, 1)
        self.resize(size, size)
        self._size = size
        self._bbox = QRect(0, 0, size, size)
        self._region = QRegion()
        self._bbox_cache: dict[int, tuple[QRect, QRegion]] = {}
        self._applied_size = None
        self._last_keys = (0, 0)
        self._balloon: tuple | None = None   # (görüntü, çizim konumu, bölge, bölge konumu) — pencere koordinatında
        self._cat_off = QPoint(0, 0)
        self._cat_origin = QPoint(0, 0)
        self._win_origin = QPoint(0, 0)
        self._click_through = False
        self._frame: Frame | None = None
        self._press_global: QPoint | None = None
        self._dragging = False

    # --- çizim ---
    def show_frame(self, frame: Frame, x: int, floor_y: int, balloon: tuple[Frame, int, int] | None = None) -> None:
        """Pencereyi karenin opak piksellerinin sınır kutusuna kadar daraltır ve zemin noktası (x, floor_y-1) olacak
        şekilde yerleştirir (tek `setGeometry`). Sola bakış için çağıran taraf aynalanmış animasyonu verir.

        Sıkı pencere: GNOME/XWayland, bir kez tıklanan pencerenin dikdörtgeni içinde input şeklini görmezden
        gelebiliyor (2026-12-07 denemesi); pencere kediden büyük olmazsa kaybedilecek tıklama alanı kalmaz.

        `balloon = (kare, sol, üst)`: balon (ekran koordinatında kırpılmış görüntünün sol-üstü). Pencere balonu da
        kapsar; görünüm şekli kedi ∪ balon, tıklama şekli yalnızca kedi (balon tıklamayı geçirir).
        """
        if "freeze" in ab() and self._frame is not None:
            return   # teşhis: pencere ilk karede donar
        self._frame = frame
        key = frame.image.cacheKey()
        bbox, region = self._shape(key, frame.image)
        # GNOME pencereyi ekranın altından taşırmaz; kutunun alt kenarı zeminin altına inmesin
        oy = min(floor_y - 1 - frame.ay, floor_y - (frame.oy + bbox.y() + bbox.height()))
        cat_rect = QRect(x - frame.ax + frame.ox + bbox.x(), oy + frame.oy + bbox.y(), bbox.width(), bbox.height())
        self._bbox, self._region = bbox, region
        self._cat_origin = cat_rect.topLeft() - bbox.topLeft()   # kedi görüntüsünün sol-üstü (ekran)
        rect, bkey = cat_rect, 0
        self._balloon = None
        if balloon is not None:
            bf, bx, by = balloon
            bb, br = self._shape(bf.image.cacheKey(), bf.image)
            brect = QRect(bx + bb.x(), by + bb.y(), bb.width(), bb.height())
            rect = cat_rect.united(brect)
            bkey = hash((bf.image.cacheKey(), brect.x() - cat_rect.x(), brect.y() - cat_rect.y()))
            self._balloon = (bf.image, QPoint(bx, by) - rect.topLeft(), br, brect.topLeft() - rect.topLeft())
        self._win_origin = rect.topLeft()
        self._cat_off = cat_rect.topLeft() - rect.topLeft()
        if rect != self.geometry():
            count("cat.setGeometry")
            self.setGeometry(rect)
        self._apply_mask(key, bkey)
        self.update()

    def _shape(self, key: int, img) -> tuple[QRect, QRegion]:
        """Görüntünün opak sınır kutusu ve (kutuya göre kaydırılmış) bölgesi; önbellekli."""
        cached = self._bbox_cache.get(key)
        if cached is None:
            region = mask_from_frame(img)
            bbox = region.boundingRect()
            if bbox.isEmpty():
                bbox = QRect(0, 0, 1, 1)
            cached = (bbox, region.translated(-bbox.topLeft()) if not region.isEmpty() else region)
            if len(self._bbox_cache) > 512:
                self._bbox_cache.clear()
            self._bbox_cache[key] = cached
        return cached

    def _apply_mask(self, key: int, bkey: int = 0, force: bool = False) -> None:
        sig = (key, bkey, self.width(), self.height(), self._click_through)
        if sig == self._applied_size and not force:
            return
        self._applied_size = sig
        count("cat.mask+input")
        self._last_keys = (key, bkey)
        if self.isVisible():
            cat_region = self._region.translated(self._cat_off)
            shape = cat_region
            if self._balloon is not None:
                shape = cat_region.united(self._balloon[2].translated(self._balloon[3]))
            self.setMask(shape)
            set_input_region(int(self.winId()), QRegion() if self._click_through else cat_region, force)

    def raise_(self) -> None:
        count("cat.raise")
        if not skip_raise():
            super().raise_()
            x_raise(int(self.winId()))

    def set_click_through(self, on: bool) -> None:
        """Açıkken pencere hiç tıklama/fare odağı almaz (görünüm aynı kalır)."""
        if on != self._click_through:
            self._click_through = on
            if self._frame is not None:
                self._apply_mask(*self._last_keys)

    def reapply_input_region(self) -> None:
        if self._frame is not None:
            self._apply_mask(*self._last_keys, force=True)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        make_sticky(int(self.winId()))
        if self._frame is not None:
            self._apply_mask(*self._last_keys, force=True)

    def paintEvent(self, _e) -> None:
        if self._frame is None:
            return
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode_Source)
        o = self._cat_origin - self._win_origin
        p.drawImage(o.x(), o.y(), self._frame.image)
        if self._balloon is not None:
            p.drawImage(self._balloon[1], self._balloon[0])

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
