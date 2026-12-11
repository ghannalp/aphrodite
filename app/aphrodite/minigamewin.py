"""Mini oyun penceresi: ekranı kaplayan karartma + ortada 3× büyütülmüş sahne (360×258).

Yalnız oyun açıkken var olur; zamanlayıcı 10 fps çalışır, kapanınca durur (boşta işlemci payı artmaz).
Esc, sahne dışına tıklama ya da × ile iptal: hiçbir şey değişmez.
"""
from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from .minigame import H, SCALE, W, Scene


class MiniGameWindow(QWidget):
    finished = Signal(object)    # Scene (completed / cancelled bayraklarıyla)

    def __init__(self, parts: dict, scene: Scene, screen_geo: QRect) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.parts, self.scene = parts, scene
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.ArrowCursor)
        self.setGeometry(screen_geo)
        self._origin = QPoint((screen_geo.width() - W * SCALE) // 2, (screen_geo.height() - H * SCALE) // 2)
        self._panel = QRect(self._origin, QSize(W * SCALE, H * SCALE))   # yalnız bu bölge yeniden çizilir (tam ekran değil)
        self._clock = QElapsedTimer()
        self._last = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._closed = False
        cb = parts["panel"].meta["close_box"]
        self._close_box = QRect(*cb)

    def start(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()
        self._clock.start()
        self._timer.start(100)    # 10 fps (sahnenin fps'i)

    # ---- döngü ----------------------------------------------------------
    def _tick(self) -> None:
        now = self._clock.elapsed()
        dt = min(0.25, (now - self._last) / 1000.0)
        self._last = now
        self.scene.tick(dt)
        self.update(self._panel)
        if self.scene.completed or self.scene.cancelled:
            self._finish()

    def _finish(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._timer.stop()
        self.hide()
        self.finished.emit(self.scene)

    # ---- fare / klavye ---------------------------------------------------
    def _native(self, pos) -> tuple[int, int]:
        p = pos.toPoint() if hasattr(pos, "toPoint") else pos
        return (p.x() - self._origin.x()) // SCALE, (p.y() - self._origin.y()) // SCALE

    def mousePressEvent(self, e) -> None:
        x, y = self._native(e.position())
        if not (0 <= x < W and 0 <= y < H) or self._close_box.contains(x, y):
            self.scene.cancel()
            self._finish()
            return
        self.scene.press(x, y)
        self.update(self._panel)

    def mouseMoveEvent(self, e) -> None:
        if e.buttons() & Qt.LeftButton:
            self.scene.move(*self._native(e.position()))
            self.update(self._panel)

    def mouseReleaseEvent(self, e) -> None:
        self.scene.release(*self._native(e.position()))
        self.update(self._panel)
        if self.scene.completed:
            self._finish()

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key_Escape:
            self.scene.cancel()
            self._finish()
        else:
            super().keyPressEvent(e)

    # ---- çizim -----------------------------------------------------------
    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 150))
        p.translate(self._origin)
        p.scale(SCALE, SCALE)             # yakın komşu: SmoothPixmapTransform kapalı
        for d in self.scene.draw_list(self._clock.elapsed() if self._clock.isValid() else 0):
            part = self.parts[d.part]
            frames = part.pal[d.pal] if d.pal else part.frames
            img = frames[d.frame]
            px, py = part.meta.get("pivot", [0, 0])
            if d.y1 is None:
                p.drawImage(d.x - px, d.y - py, img)
            else:                         # akış: ağızdan yüzeye dikey döşe
                tile = part.meta["tile_y"]
                if d.y1 <= d.y:
                    continue
                p.save()
                p.setClipRect(d.x - px, d.y, img.width(), d.y1 - d.y)
                y = d.y
                while y < d.y1:
                    p.drawImage(d.x - img.width() // 2, y, img)
                    y += tile
                p.restore()
        p.end()
