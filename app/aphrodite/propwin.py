"""Kap pencereleri: her kap için iki küçük, tıklama geçiren pencere (arka katman kedinin altında, ön katman üstünde).

Dizilim: kap arka → kedi → kap ön. Pencereler odak almaz, tıklama almaz (giriş bölgesi boş).
"""
from __future__ import annotations

from PySide6.QtCore import QObject, QRect, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QRegion, QTransform
from PySide6.QtWidgets import QWidget

from .props import KINDS, LITTER_NAME, PROP_NAME, Bowls, Litter, Prop, litter_info, load_prop, refill_names
from .sprites import mask_from_frame
from .winflags import count, make_sticky, no_focus_attrs, overlay_flags, skip_raise, x_raise
from .xshape import set_input_region

BAR_W, BAR_H, BAR_GAP = 20, 3, 5   # seviye çubuğu: içi 20×3 px, 1 px koyu çerçeve, kabın üstünde


DRAG_PX = 4   # bu kadar kıpırdamadan sürükleme sayılmaz (kısa tık)


class _Layer(QWidget):
    entered = Signal()
    left = Signal()
    drag_began = Signal()
    dragged = Signal(int)    # basıldığı yerden bu yana yatay kayma (ekran px)
    drag_ended = Signal()

    def __init__(self, hover: bool = False) -> None:
        super().__init__(None, overlay_flags(not hover))
        self.hover, self.region = hover, QRegion()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        if no_focus_attrs():
            self.setAttribute(Qt.WA_X11DoNotAcceptFocus)
        self.setFocusPolicy(Qt.NoFocus)
        self._img = None
        self._press_x: int | None = None
        self._dragging = False

    def mousePressEvent(self, e) -> None:
        if self.hover and e.button() == Qt.LeftButton:
            self._press_x, self._dragging = int(e.globalPosition().x()), False

    def mouseMoveEvent(self, e) -> None:
        if self._press_x is None:
            return
        dx = int(e.globalPosition().x()) - self._press_x
        if not self._dragging and abs(dx) >= DRAG_PX:
            self._dragging = True
            self.drag_began.emit()
        if self._dragging:
            self.dragged.emit(dx)

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.LeftButton and self._press_x is not None:
            was, self._press_x, self._dragging = self._dragging, None, False
            if was:
                self.drag_ended.emit()

    def set_image(self, img) -> None:
        self._img = img
        self.update()

    def showEvent(self, e) -> None:
        super().showEvent(e)
        make_sticky(int(self.winId()))
        self.apply_input()

    def raise_(self) -> None:
        count("prop.raise")
        if not skip_raise():
            super().raise_()
            x_raise(int(self.winId()))

    def apply_input(self) -> None:
        """Ön katman ve çubuk hiç girdi almaz; arka katman (hover=True) yalnız kabın opak pikselleri üstünde fare girişi alır."""
        count("prop.input_region")
        set_input_region(int(self.winId()), self.region if self.hover else QRegion())

    def set_region(self, region: QRegion) -> None:
        if region != self.region:
            self.region = region
            if self.isVisible():
                self.apply_input()

    def enterEvent(self, e) -> None:
        super().enterEvent(e)
        self.entered.emit()

    def leaveEvent(self, e) -> None:
        super().leaveEvent(e)
        self.left.emit()

    def paintEvent(self, _e) -> None:
        if self._img is not None:
            p = QPainter(self)
            p.setCompositionMode(QPainter.CompositionMode_Source)
            p.drawImage(0, 0, self._img)


class _Bar(QWidget):
    """Kabın üstünde küçük piksel seviye çubuğu (girdi almaz)."""

    def raise_(self) -> None:
        count("bar.raise")
        if not skip_raise():
            super().raise_()
            x_raise(int(self.winId()))

    def __init__(self) -> None:
        super().__init__(None, overlay_flags(True))
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        if no_focus_attrs():
            self.setAttribute(Qt.WA_X11DoNotAcceptFocus)
        self.level, self.color = 0.0, QColor(235, 150, 120)
        self.resize(BAR_W + 2, BAR_H + 2)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        make_sticky(int(self.winId()))
        set_input_region(int(self.winId()), QRegion())

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(0, 0, BAR_W + 2, BAR_H + 2, QColor(32, 24, 40))
        p.fillRect(1, 1, BAR_W, BAR_H, QColor(84, 74, 96))
        n = round(BAR_W * self.level)
        if n:
            p.fillRect(1, 1, n, BAR_H, self.color)


def bar_color(prop) -> QColor:
    """Palet rengi: kabın tam durumunun arka karesinde en sık geçen opak piksel."""
    st = prop.states.get("full") if prop else None
    if not st or not st["back"].frames:
        return QColor(235, 150, 120)
    img = st["back"].frames[0]
    counts: dict[int, int] = {}
    for y in range(img.height()):
        for x in range(img.width()):
            px = img.pixel(x, y)
            if (px >> 24) == 255:
                counts[px] = counts.get(px, 0) + 1
    if not counts:
        return QColor(235, 150, 120)
    return QColor.fromRgb(max(counts, key=counts.get))


class BowlViews:
    """Mama ve su kabını ekranda gösterir. `refresh()` model değişince (doluluk/palet/konum) çağrılır."""

    def __init__(self, assets_dir, bowls: Bowls, floor_y: int) -> None:
        self.assets, self.bowls, self.floor_y = assets_dir, bowls, floor_y
        self.props: dict[str, Prop | None] = {}
        self.back = {k: _Layer(hover=True) for k in KINDS}
        self.bars = {k: _Bar() for k in KINDS}
        self.active: str | None = None      # kedi şu an bu kapta yiyor/içiyor (o kabın seviye çubuğu gizlenir: yüzünü kapatmasın)
        self.hovered: set[str] = set()      # imleç bu kabın üstünde
        self.drag_hook = None               # (olay, tür, dx) -> None: "begin" | "move" | "end" (app bağlar)
        for k, w in self.back.items():
            w.entered.connect(lambda k=k: self._hover(k, True))
            w.left.connect(lambda k=k: self._hover(k, False))
            w.drag_began.connect(lambda k=k: self._drag("begin", k, 0))
            w.dragged.connect(lambda dx, k=k: self._drag("move", k, dx))
            w.drag_ended.connect(lambda k=k: self._drag("end", k, 0))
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

    def raise_front(self) -> None:
        """Kedi sandviçte (kapta yeme/içme duruşu): ön katman kedinin üstüne çıkar."""
        for k in KINDS:
            if self.front[k].isVisible():
                self.front[k].raise_()
        self._raise_bars()

    def raise_all(self) -> None:
        """Kedi kapların ARKASINDAN geçer: arka+ön katmanlar kedinin üstüne çıkar (arka önce, ön sonra)."""
        for layers in (self.back, self.front):
            for k in KINDS:
                if layers[k].isVisible():
                    layers[k].raise_()
        self._raise_bars()

    def _raise_bars(self) -> None:
        for b in self.bars.values():
            if b.isVisible():
                b.raise_()

    def set_active(self, kind: str | None) -> None:
        if kind != self.active:
            self.active = kind
            self._update_bars()

    def _drag(self, ev: str, kind: str, dx: int) -> None:
        if self.drag_hook:
            self.drag_hook(ev, kind, dx)

    def _hover(self, kind: str, on: bool) -> None:
        (self.hovered.add if on else self.hovered.discard)(kind)
        self._update_bars()

    def _update_bars(self) -> None:
        for k in KINDS:
            prop = self.props.get(k)
            bar = self.bars[k]
            show = self.visible and prop is not None and k != self.active and k in self.hovered
            if show:
                bar.level = self.bowls.level(k)
                bar.move(self.bowls.bowl_x(k) - (BAR_W + 2) // 2, self.floor_y - 1 - prop.ay - BAR_GAP - BAR_H - 2)
                bar.color = bar_color(prop)
                bar.update()
                if not bar.isVisible():
                    bar.show()
                bar.raise_()
            elif bar.isVisible():
                bar.hide()

    def hide(self) -> None:
        self.visible = False
        for b in self.bars.values():
            b.hide()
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
                if win.geometry() != QRect(x, y, prop.fw, prop.fh):
                    count("prop.setGeometry")
                    win.setGeometry(x, y, prop.fw, prop.fh)
                win.set_image(frames[self._frame % len(frames)] if frames else None)
            reg = QRegion()   # girdi: arka+ön karelerin opak pikselleri (kabın kendisi), pencere koordinatlarında
            for side in ("back", "front"):
                if st[side].frames:
                    reg = reg.united(mask_from_frame(st[side].frames[self._frame % len(st[side].frames)]))
            self.back[k].set_region(reg)
        self._update_bars()
        if multi and self.visible:
            if not self._timer.isActive():
                self._timer.start(700)
        else:
            self._timer.stop()

    def _tick(self) -> None:
        self._frame += 1
        self.refresh()


class LitterView:
    """Kum kabı: arka katman kedinin altında, ön katman üstünde (kapaklıda ön boş). `refresh()` model değişince çağrılır."""

    def __init__(self, assets_dir, litter: Litter, floor_y: int) -> None:
        self.assets, self.litter, self.floor_y = assets_dir, litter, floor_y
        self.info = litter_info(assets_dir)
        self.prop: Prop | None = None
        self._key: tuple | None = None
        self.back, self.front = _Layer(hover=True), _Layer()
        self.drag_hook = None
        self.back.drag_began.connect(lambda: self._drag("begin", 0))
        self.back.dragged.connect(lambda dx: self._drag("move", dx))
        self.back.drag_ended.connect(lambda: self._drag("end", 0))
        self._frame = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)
        self.visible = False

    def _drag(self, ev: str, dx: int) -> None:
        if self.drag_hook:
            self.drag_hook(ev, "litter", dx)

    def _load(self) -> None:
        key = (self.litter.type, self.litter.palette)
        if key != self._key:
            self._key = key
            name = LITTER_NAME.get(self.litter.type, "")
            self.prop = load_prop(self.assets, name, self.litter.palette, self.info["default_palette"]) if name else None

    def show(self) -> None:
        self.visible = True
        self.refresh()
        if self.prop:
            self.back.show()

    def show_front(self) -> None:
        if self.prop and self.visible:
            self.front.show()

    def raise_front(self) -> None:
        if self.front.isVisible():
            self.front.raise_()

    def raise_all(self) -> None:
        """Kedi kum kabının arkasından geçer: arka+ön katman kedinin üstünde."""
        for w in (self.back, self.front):
            if w.isVisible():
                w.raise_()

    def hide(self) -> None:
        self.visible = False
        self.back.hide()
        self.front.hide()
        self._timer.stop()

    def refresh(self) -> None:
        self._load()
        prop = self.prop
        st = prop.states.get(self.litter.state) if prop else None
        if not st:
            return
        flip = self.litter.flip and self.litter.type == "hooded"
        ax = prop.fw - 1 - prop.ax if flip else prop.ax   # ayna: ax sütunu sabit kalır
        x, y = self.litter.x - ax, self.floor_y - 1 - prop.ay
        multi = False
        reg = QRegion()   # girdi: kabın opak pikselleri (sürüklemek için)
        for side, win in (("back", self.back), ("front", self.front)):
            frames = st[side].frames
            multi = multi or len(frames) > 1
            img = frames[self._frame % len(frames)] if frames else None
            if img is not None and flip:
                img = img.transformed(QTransform().scale(-1, 1))
            if img is not None:
                reg = reg.united(mask_from_frame(img))
            if win.geometry() != QRect(x, y, prop.fw, prop.fh):
                count("prop.setGeometry")
                win.setGeometry(x, y, prop.fw, prop.fh)
            win.set_image(img)
        self.back.set_region(reg)
        if multi and self.visible:
            self._timer.start(max(40, st["back"].ms))
        else:
            self._timer.stop()
            self._frame = 0

    def _tick(self) -> None:
        self._frame += 1
        self.refresh()


class RefillViews:
    """Hızlı dolum: kabın üstünde torba/sürahi animasyonu (en üstte). `fill_at` karesinde `on_fill(tür)` çağrılır.
    Çizim yoksa / kapaklı kum kabı / pencereler gizliyse dolum hemen yapılır."""

    def __init__(self, assets_dir, bowls: Bowls, litter: Litter, floor_y: int, on_fill) -> None:
        self.bowls, self.litter, self.floor_y, self.on_fill = bowls, litter, floor_y, on_fill
        self.props: dict[str, Prop | None] = {k: load_prop(assets_dir, n, None) for k, n in refill_names(assets_dir).items()}
        self.win = {k: _Layer() for k in self.props}
        self.idx: dict[str, int] = {}
        self.timer: dict[str, QTimer] = {}
        for k in self.props:
            t = self.timer[k] = QTimer()
            t.setSingleShot(True)
            t.timeout.connect(lambda k=k: self._step(k))
        self.enabled = True

    def busy(self, kind: str) -> bool:
        return kind in self.idx

    def _target_x(self, kind: str) -> int:
        return self.litter.x if kind == "litter" else self.bowls.bowl_x(kind)

    def play(self, kind: str) -> None:
        prop = self.props.get(kind)
        if self.busy(kind):
            return
        if prop is None or not self.enabled or (kind == "litter" and self.litter.type == "hooded"):
            self.on_fill(kind)
            return
        self.idx[kind] = 0
        self._step(kind, first=True)

    def _step(self, kind: str, first: bool = False) -> None:
        prop = self.props[kind]
        frames = prop.states["play"]["front"].frames
        i = self.idx.get(kind, 0) if first else self.idx[kind] + 1
        if i >= len(frames):
            self.win[kind].hide()
            self.idx.pop(kind, None)
            return
        self.idx[kind] = i
        w = self.win[kind]
        w.setGeometry(self._target_x(kind) - prop.ax, self.floor_y - 1 - prop.ay, prop.fw, prop.fh)
        w.set_image(frames[i])
        if not w.isVisible():
            w.show()
        w.raise_()
        if i == prop.fill_at:
            self.on_fill(kind)
        self.timer[kind].start(prop.states["play"]["front"].ms)

    def hide(self) -> None:
        for k, w in self.win.items():
            w.hide()
            if k in self.timer:
                self.timer[k].stop()
            if k in self.idx:      # yarıda kalan dolum yine de tamamlanır
                prop = self.props[k]
                if self.idx[k] < (prop.fill_at or 0):
                    self.on_fill(k)
                self.idx.pop(k)
