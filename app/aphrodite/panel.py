"""Durum paneli: ihtiyaç çubukları, anlık etkinlik, günün avları, birlikte geçen gün, ruh hâline göre küçük yüz.
Yalnızca açıkken saniyede bir güncellenir (kapalıyken zamanlayıcı durur: boşta işlemci payı artmaz)."""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QCursor, QGuiApplication, QImage, QPainter, QPen
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .flags import FlagButton
from .i18n import get_lang, tr
from .panelthemes import DEFAULT_THEME, VIEWS, build_data

from .needs import Needs
from .winflags import make_sticky, overlay_flags
from .states import ANIM_STATES

ACTIVITY_KEYS = ("walk", "stand", "sit", "loaf", "sit_corner", "loaf_front", "kneading", "run", "eat", "drink", "sleep", "sleep_curl",
                 "sleep_front", "stalk", "crouch", "pounce", "pounced", "hunt", "pet", "litter", "litter_up", "litter_hood")
SPECIAL_KEYS = ("sit_wait_bowl", "wall_scratch", "walk_to_run")


def activity_text(anim: str, state: str) -> str:
    if anim in SPECIAL_KEYS:
        return tr("act.sp." + anim)
    return tr("act." + state) if state in ACTIVITY_KEYS else tr("act.relaxing")


def mood_band(n: Needs) -> str:
    """Yüz seçimi: acil bir ihtiyaç ya da düşük keyif → "dull"; keyifliyse "happy"; arası "calm"."""
    if max(n.hunger, n.thirst) >= 0.85 or n.mood < 0.35:
        return "dull"
    return "happy" if n.mood >= 0.6 and max(n.hunger, n.thirst) < 0.6 else "calm"


FACE_ANIM = {"happy": "front_slow_blink", "calm": "loaf_front", "dull": "sleep_front"}


def face_image(library, band: str, scale: int = 2) -> QImage | None:
    """Mevcut önden karelerden yüzün kırpığı (karenin görünen kutusunun üst ~%58'i), yakın komşu büyütme."""
    anim = library.get(FACE_ANIM[band]) or library.get("loaf_front")
    if not anim or not anim.frames:
        return None
    f = anim.frames[0]
    img = f.image
    h = max(8, int(img.height() * 0.58))
    return img.copy(0, 0, img.width(), h).scaled(img.width() * scale, h * scale, Qt.IgnoreAspectRatio, Qt.FastTransformation)


log = logging.getLogger(__name__)


def edge_heuristic_enabled() -> bool:
    """Donma sezgisi yalnızca xcb/XWayland yolunda (orada Leave düğme basılı değilken hiç gelmiyor)."""
    return QGuiApplication.platformName() == "xcb"

DEBUG_PANEL = os.environ.get("APHRODITE_DEBUG_PANEL") == "1"   # kapalı varsayılan; açıkken her poll/olay bir satır yazar


def _debug_path() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "aphrodite" / "panel-debug.log"


def dbg(kind: str, **kw) -> None:
    """Hata ayıklama günlüğü (yalnızca APHRODITE_DEBUG_PANEL=1)."""
    if not DEBUG_PANEL:
        return
    try:
        path = _debug_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{time.monotonic():.3f} {kind} " + " ".join(f"{k}={v}" for k, v in kw.items()) + "\n")
    except OSError:
        pass

TAB_W, TAB_H = 6, 56
TAB_COLORS = {"retro": "#9be8ff", "diary": "#b9a67f", "card": "#a493d1"}   # sekme panelin tarzına uyar
HIDE_DELAY_MS = 150
FROZEN_S = 0.8     # imleç bu kadar kıpırdamazsa (XWayland dışında donmuş olabilir) panel kapanır
EDGE_BAND = 40      # XWayland: imleç panelden çıkınca konum kenara yakın bir noktada donar (Leave gelmez)
EDGE_FREEZE_S = 0.4
HIDE_MARGIN = 12   # imleç panelin bu kadar dışına taşabilir


class _Tab(QWidget):
    """Minimal kipte ekranın sağ kenarında duran küçük şerit; imleç değince panel açılır. Odak almaz."""
    entered = Signal()

    def __init__(self) -> None:
        super().__init__(None, overlay_flags(tool=True))
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.color = QColor(TAB_COLORS[DEFAULT_THEME])
        self.setFixedSize(TAB_W, TAB_H)

    def enterEvent(self, e) -> None:
        self.entered.emit()
        super().enterEvent(e)

    def showEvent(self, e) -> None:
        super().showEvent(e)
        make_sticky(int(self.winId()))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(self.color)
        p.drawRoundedRect(QRectF(0, 0, self.width() + 4, self.height()), 3, 3)   # sağ köşeler ekran kenarına gömülü


class StatusPanel(QWidget):
    feed_requested = Signal(str)     # "food" | "water"
    litter_requested = Signal()
    language_requested = Signal(str)   # bayrak tıklandı ("en" | "tr")
    moved = Signal()                 # kullanıcı paneli sürükleyip bıraktı (konum kaydedilsin)
    minimal_changed = Signal(bool)   # panelin kendi düğmesi kipi değiştirdi (tepsi onay kutusu + kayıt güncellensin)

    def __init__(self, brain, journal, library, theme: str = DEFAULT_THEME) -> None:
        super().__init__(None, overlay_flags(tool=True) & ~Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.brain, self.journal, self.library = brain, journal, library
        self.saved_pos: tuple[int, int] | None = None   # kullanıcının bıraktığı konum (None = varsayılan sağ alt)
        self._drag: QPoint | None = None
        self.minimal = False
        self._tab = _Tab()
        self._tab.entered.connect(self.open_panel)
        self._hide_timer = QTimer(self)
        self._hide_timer.setInterval(100)
        self._hide_timer.timeout.connect(self._poll)
        self._outside_since: float | None = None
        self._seen_inside, self._opened_at = False, 0.0
        self._leave_since: float | None = None
        self._still_since, self._last_cursor = 0.0, None
        self._filtered = None
        self._left = False    # Leave geldi ve ondan sonra Enter/imleç içeri gelmedi: panelin içinde donmuş konum açık tutmaz
        self._hover = False   # pencere Enter/Leave olayları: imleç panelin üstünde mi (QCursor.pos'tan bağımsız, güvenilir)
        self._last_anim = ""
        self._band = ""
        self._face: QPixmap | None = None
        self.view = None
        self.theme = ""
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self._lay = lay
        self.btn_food, self.btn_water, self.btn_litter = QPushButton(), QPushButton(), QPushButton()
        self._row = QHBoxLayout()
        self._row.setContentsMargins(14, 4, 14, 14)
        for b in (self.btn_food, self.btn_water, self.btn_litter):
            self._row.addWidget(b)
        self.btn_food.clicked.connect(lambda: self.feed_requested.emit("food"))
        self.btn_water.clicked.connect(lambda: self.feed_requested.emit("water"))
        self.btn_litter.clicked.connect(lambda: self.litter_requested.emit())
        lay.addLayout(self._row)
        self.btn_tuck = QPushButton("-")   # yalnız açılmış (kenardan kayan) panelde: hemen şeride geri yasla
        self.btn_tuck.clicked.connect(self.tuck)
        self.btn_min, self.btn_close = QPushButton("-"), QPushButton("x")   # başlık sağ üst: küçült/geri getir, kapat
        self.btn_min.clicked.connect(self._on_min_clicked)
        self.btn_close.clicked.connect(self.close_panel)
        for b in (self.btn_tuck, self.btn_min, self.btn_close):
            b.setFixedSize(18, 15)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
        self.flag_btns = {c: FlagButton(c, self) for c in ("tr", "en")}   # başlık sağ üst, küçült düğmesinin solu
        for c, fb in self.flag_btns.items():
            fb.clicked.connect(self.language_requested)
        self.setFixedWidth(300)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update_view)
        self.set_theme(theme)

    def set_theme(self, name: str) -> None:
        name = name if name in VIEWS else DEFAULT_THEME
        if name == self.theme:
            return
        if self.view is not None:
            self._lay.removeWidget(self.view)
            self.view.hide()
            self.view.setParent(None)
            self.view.deleteLater()
        self.theme = name
        self._tab.color = QColor(TAB_COLORS.get(name, TAB_COLORS[DEFAULT_THEME]))
        self._tab.update()
        self.view = VIEWS[name]()
        self._lay.insertWidget(0, self.view)
        for b in (self.btn_food, self.btn_water, self.btn_litter):
            b.setStyleSheet(self.view.btn_css)
        for b in (self.btn_tuck, self.btn_min, self.btn_close):
            b.setStyleSheet(self.view.btn_css + "QPushButton{padding:0px;font-size:10px}")
            b.setParent(self)
            b.raise_()
            b.show()
        self._layout_header()
        self.retranslate()
        self._lay.activate()
        self.adjustSize()
        self.update()
        if self.isVisible():
            self.view.show()
            self.update_view()

    def _layout_header(self) -> None:
        """Başlık sağ üst: [bayraklar] [-]? [küçült/geri getir] [x]. `-` (btn_tuck) yalnız minimal kipte."""
        self.btn_close.move(300 - 18, 4)
        self.btn_min.move(300 - 40, 4)
        self.btn_tuck.move(300 - 62, 4)
        self.btn_tuck.setVisible(self.minimal)
        right = 300 - (62 if self.minimal else 40) - 6
        for i, c in enumerate(("tr", "en")):
            fb = self.flag_btns[c]
            fb.setParent(self)
            fb.move(right - 2 * 23 + i * 23, 5)
            fb.raise_()
            fb.show()
        for b in (self.btn_tuck, self.btn_min, self.btn_close):
            b.setParent(self)
            b.raise_()
        self.btn_tuck.setVisible(self.minimal)

    def tuck(self) -> None:
        """Açılmış paneli hemen kenar şeridine geri yasla (kip açık kalır)."""
        if self.minimal:
            dbg("tuck")
            self.hide()

    def retranslate(self) -> None:
        """Dil değişince tüm sabit metinler ve araç ipuçları yeniden yazılır; veri çizimi update_view ile tazelenir."""
        self.btn_food.setText(tr("btn.food"))
        self.btn_water.setText(tr("btn.water"))
        self.btn_litter.setText(tr("btn.litter"))
        for c, fb in self.flag_btns.items():
            fb.set_active(c == get_lang())
            fb.setToolTip(tr("tip.lang." + c))
        self._set_min_texts()
        if self.view is not None and self.isVisible():
            self.update_view()
        self.update()

    def _set_min_texts(self) -> None:
        self.btn_min.setText("[]" if self.minimal else "-")
        self.btn_min.setToolTip(tr("tip.restore") if self.minimal else tr("tip.minimize"))
        self.btn_close.setToolTip(tr("tip.close"))
        self.btn_tuck.setToolTip(tr("tip.tuck"))

    # ---- konum / sürükleme ----
    @staticmethod
    def _screen():
        return QGuiApplication.primaryScreen().availableGeometry()

    def _clamp(self, x: int, y: int) -> tuple[int, int]:
        g = self._screen()
        return (min(max(x, g.left()), g.right() - self.width() + 1), min(max(y, g.top()), g.bottom() - self.height() + 1))

    def target_pos(self) -> tuple[int, int]:
        """Panelin açılacağı yer: kayıtlı konum (ekrana sığdırılmış) ya da varsayılan (sağ alt)."""
        g = self._screen()
        if self.saved_pos is None:
            return self._clamp(g.right() - self.width() - 24, g.bottom() - self.height() - 140)
        return self._clamp(*self.saved_pos)

    def show_panel(self) -> None:
        self.adjustSize()
        x, y = self.target_pos()
        if self.minimal:
            x = self._screen().right() - self.width() + 1   # kenara yapışık; yalnız dikey konum serbest
        self.move(x, y)
        self.show()
        if self.minimal:
            self._outside_since, self._seen_inside, self._opened_at = None, False, time.monotonic()
            self._leave_since, self._last_cursor, self._still_since = None, None, self._opened_at
            self._hover, self._left = False, False
            self._hide_timer.start()

    # ---- minimal kip: sağ kenarda şerit, imleçle açılır ----
    def _on_min_clicked(self) -> None:
        """Başlıktaki küçült düğmesi: tam panel → kenar şeridi; şeritten açılmış panelde "geri getir" (şerit kalkar)."""
        self.set_minimal(not self.minimal)
        self.minimal_changed.emit(self.minimal)

    def close_panel(self) -> None:
        """Kapat: panel de şerit de yok (kip kapanır). Tepsi tıklaması yeniden tam paneli açar."""
        was = self.minimal
        self.set_minimal(False)
        self.hide()
        if was:
            self.minimal_changed.emit(False)

    def set_minimal(self, on: bool) -> None:
        self.minimal = on
        self._set_min_texts()
        self._layout_header()
        self.setAttribute(Qt.WA_ShowWithoutActivating, on)   # imleçle açılırken odak çalmaz
        self._hide_timer.stop()
        if on:
            self.hide()
            self._place_tab()
            self._tab.show()
        else:
            self._tab.hide()
            if self.isVisible():                       # şeritten açılmış panel geri getirildi: kayıtlı yerine dön
                self.move(*self.target_pos())

    def _place_tab(self) -> None:
        g = self._screen()
        y = self.target_pos()[1] + 16
        self._tab.move(g.right() - TAB_W + 1, min(max(y, g.top()), g.bottom() - TAB_H + 1))

    def open_panel(self) -> None:
        if not self.isVisible():
            self.show_panel()

    def _cursor_pos(self) -> QPoint:
        return QCursor.pos()

    def eventFilter(self, obj, e) -> bool:
        """Pencere (QWindow) düzeyinde Enter/Leave: XWayland, işaretçi yüzeyden çıkınca LeaveNotify gönderir; QWidget.leaveEvent'ten güvenilir.
        Yalnızca panelin kendi penceresi dinlenir: düğme/bayrak gibi çocuk widget'ların Leave'i buraya gelmez."""
        if self.minimal and obj is self._filtered:
            if e.type() == QEvent.Leave:
                self._hover, self._left = False, True
                self._leave_since = time.monotonic()
                dbg("window-leave", pos=self._cursor_pos().toTuple(), geo=self.frameGeometry().getRect())
            elif e.type() == QEvent.Enter:
                self._hover, self._left = True, False
                self._leave_since = None
                dbg("window-enter", pos=self._cursor_pos().toTuple(), geo=self.frameGeometry().getRect())
        return False

    def enterEvent(self, e) -> None:
        dbg("widget-enter", under=self.underMouse())
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:
        dbg("widget-leave", under=self.underMouse())
        super().leaveEvent(e)

    def _poll(self) -> None:
        """Minimal kipte panel açıkken 100 ms'de bir; üç yoldan biriyle kapatır (log hangisini söyler):
        "leave" = pencere Leave olayından ≥150 ms; "frozen" = QCursor.pos ≥0,8 sn değişmedi (imleç XWayland dışına çıkınca donar);
        "outside" = imleç panelin (+12 px) dışında ≥150 ms. Fare düğmesi basılı/sürükleme varken kapanmaz. Kapalıyken zamanlayıcı durur."""
        if not self.minimal or not self.isVisible():
            self._hide_timer.stop()
            return
        now = time.monotonic()
        pos = self._cursor_pos()
        prev_pos = self._last_cursor
        if pos != self._last_cursor:
            self._last_cursor, self._still_since = pos, now
        busy = self._drag is not None or QGuiApplication.mouseButtons() != Qt.NoButton
        inside = self.frameGeometry().adjusted(-HIDE_MARGIN, -HIDE_MARGIN, HIDE_MARGIN, HIDE_MARGIN).contains(pos)
        if inside:
            self._seen_inside = True
        grace = now - self._opened_at <= 3.0 and not self._seen_inside   # tepsiden açılınca imlece süre tanı
        strict = self.frameGeometry().contains(pos)
        if pos != prev_pos and strict:
            self._left = False                    # imleç panelin içinde hareket ediyor: Leave'den sonra geri girmiş sayılır
        if self._hover and not strict:
            # Enter bayrağı takılı kalmış (Leave hiç gelmedi) ama imleç panelin dışında: bayrağa güvenme.
            self._hover = False
            self._leave_since = self._leave_since or now
        # underMouse() KULLANILMAZ: XWayland'de takılı kalır. Açık tutan tek şey: Leave gelmedi VE (Enter bayrağı ya da imleç panelin içinde).
        keep = not self._left and (self._hover or strict)
        if DEBUG_PANEL:
            dbg("poll", pos=pos.toTuple(), geo=self.frameGeometry().getRect(), hover=self._hover, left=self._left,
                under=self.underMouse(), inside=inside, strict=strict, busy=busy, grace=grace, keep=keep,
                leave=self._leave_since, outside=self._outside_since, still=self._still_since)
        g = self.frameGeometry()
        edge_frozen = (strict and not self._left and edge_heuristic_enabled() and now - self._still_since >= EDGE_FREEZE_S
                       and (pos.x() - g.left() < EDGE_BAND or pos.y() - g.top() < EDGE_BAND or g.bottom() - pos.y() < EDGE_BAND))
        if keep and not (edge_frozen and not busy and not grace):
            self._outside_since = None
            if not strict:
                self._still_since = now
            return
        if busy or grace:
            self._outside_since = None
            self._still_since = now
            if busy:
                self._leave_since = None
            return
        if inside:
            self._outside_since = None
        elif self._outside_since is None:
            self._outside_since = now
        why = ""
        if edge_frozen:
            why = "edge-freeze"   # imleç panelin sol/üst/alt kenarında donmuş: Leave gelmedi ama işaretçi dışarı çıkmıştır
        elif self._leave_since is not None and now - self._leave_since >= HIDE_DELAY_MS / 1000:
            why = "leave"
        elif not self.frameGeometry().contains(pos) and now - self._still_since >= FROZEN_S:   # panelin üstünde duran imleç "donmuş" sayılmaz
            why = "frozen"
        elif self._outside_since is not None and now - self._outside_since >= HIDE_DELAY_MS / 1000:
            why = "outside"
        if why:
            log.info("panel: minimal kip, gizlendi (%s)", why)
            dbg("hide", why=why)
            self.hide()

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e) -> None:
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            p = e.globalPosition().toPoint() - self._drag
            x, y = self._clamp(p.x(), p.y())
            if self.minimal:
                x = self.x()                                # kenar boyunca yalnız dikey
            self.move(x, y)

    def mouseReleaseEvent(self, e) -> None:
        if self._drag is not None:
            self._drag = None
            self.saved_pos = (self.x(), self.y())
            if self.minimal:
                self._place_tab()
            self.moved.emit()

    def set_current_anim(self, anim: str) -> None:
        self._last_anim = anim

    def data(self):
        """Görünümün okuduğu veri (çizimden bağımsız)."""
        n = self.brain.needs
        st = self.brain.state
        anim = self._last_anim if ANIM_STATES.get(self._last_anim, ("", ""))[1] == st else ""   # eski eylem adı yeni durumu ezmesin
        band = mood_band(n)
        if band != self._band:
            self._band = band
            img = face_image(self.library, band)
            self._face = QPixmap.fromImage(img) if img is not None else None
        return build_data(n, activity_text(anim, st), band, self.journal, self._face)

    def update_view(self) -> None:
        self.view.set_data(self.data())

    def showEvent(self, e) -> None:
        wh = self.windowHandle()
        if wh is not None and wh is not self._filtered:
            wh.installEventFilter(self)
            self._filtered = wh
        self.update_view()
        self._timer.start(1000)
        super().showEvent(e)
        make_sticky(int(self.winId()))

    def hideEvent(self, e) -> None:
        self._timer.stop()
        self._hide_timer.stop()
        super().hideEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self.view.paint_bg(p, QRectF(0, 0, self.width(), self.height()))
