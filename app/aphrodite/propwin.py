"""Kap pencereleri: her kap için iki küçük, tıklama geçiren pencere (arka katman kedinin altında, ön katman üstünde).

Dizilim: kap arka → kedi → kap ön. Pencereler odak almaz, tıklama almaz (giriş bölgesi boş).
"""
from __future__ import annotations

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPainter, QRegion
from PySide6.QtWidgets import QWidget

from .props import KINDS, PROP_NAME, Bowls, Prop, load_prop
from .xshape import set_input_region


class _Layer(QWidget):
    def __init__(self) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
                         | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_X11DoNotAcceptFocus)
        self.setFocusPolicy(Qt.NoFocus)
        self._img = None

    def set_image(self, img) -> None:
        self._img = img
        self.update()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        set_input_region(int(self.winId()), QRegion())   # hiç tıklama almaz

    def paintEvent(self, _e) -> None:
        if self._img is not None:
            p = QPainter(self)
            p.setCompositionMode(QPainter.CompositionMode_Source)
            p.drawImage(0, 0, self._img)


class BowlViews:
    """Mama ve su kabını ekranda gösterir. `refresh()` model değişince (doluluk/palet/konum) çağrılır."""

    def __init__(self, assets_dir, bowls: Bowls, floor_y: int) -> None:
        self.assets, self.bowls, self.floor_y = assets_dir, bowls, floor_y
        self.props: dict[str, Prop | None] = {}
        self.back = {k: _Layer() for k in KINDS}
        self.front = {k: _Layer() for k in KINDS}
        self._frame = 0
        self._loaded_palette: str | None = None
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)   # yalnız çok kareli (su parıltısı) durumlarda çalışır
        self.visible = False

    def _load(self) -> None:
        if self._loaded_palette != self.bowls.palette:
            self._loaded_palette = self.bowls.palette
            self.props = {k: load_prop(self.assets, PROP_NAME[k], self.bowls.palette) for k in KINDS}
    
    def show(self) -> None:
        """Arka katmanlar önce gösterilir; kedi penceresi bundan sonra `raise_()` ile üste alınır, ön katmanlar en son."""
        self.visible = True
        self.refresh()
        for k in KINDS:
            if self.props.get(k):
                self.back[k].show()

    def show_front(self) -> None:
        for k in KINDS:
            if self.props.get(k):
                self.front[k].show()

    def hide(self) -> None:
        self.visible = False
        for d in (self.back, self.front):
            for w in d.values():
                w.hide()
        self._timer.stop()

    def refresh(self) -> None:
        self._load()
        multi = False
        for k in KINDS:
            prop = self.props.get(k)
            st = prop.states.get(self.bowls.state(k)) if prop else None
            if not st:
                continue
            x, y = self.bowls.bowl_x(k) - prop.ax, self.floor_y - 1 - prop.ay
            for side, win in (("back", self.back[k]), ("front", self.front[k])):
                frames = st[side].frames
                multi = multi or len(frames) > 1
                win.setGeometry(x, y, prop.fw, prop.fh)
                win.set_image(frames[self._frame % len(frames)] if frames else None)
        if multi and self.visible:
            if not self._timer.isActive():
                self._timer.start(700)
        else:
            self._timer.stop()

    def _tick(self) -> None:
        self._frame += 1
        self.refresh()
