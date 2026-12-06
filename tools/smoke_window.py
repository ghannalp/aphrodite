"""Pencere denemesi (Adım 0), 2. sürüm: kedi boyunda küçük pencere.

1. sürüm ekran boyunda bir pencereydi; kareye bir kez tıklanınca GNOME 42 (XWayland) farenin hâlâ o pencerenin
üstünde olduğunu sanıyor, kare dışındaki tıklamalar kayboluyordu (2026-12-07 teşhisi). Bu sürümde pencere
yalnızca 112x112; kedi hareket ettikçe pencere taşınır.

Ekranın alt ortasında bir kare açar. Kareyi sürükleyebilirsin. Kareye çift tıkla ya da 2 dk bekle: kapanır.
Çalıştır:  .venv/bin/python tools/smoke_window.py
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QRegion
from PySide6.QtWidgets import QApplication, QWidget

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from aphrodite.xshape import set_input_region  # noqa: E402

SIZE = 112


def log(msg: str) -> None:
    print(msg, flush=True)


class Smoke(QWidget):
    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_X11DoNotAcceptFocus)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedSize(SIZE, SIZE)
        screen = QGuiApplication.primaryScreen()
        g = screen.geometry()
        log(f"ekran={g.getRect()} kullanilabilir={screen.availableGeometry().getRect()} "
            f"platform={QGuiApplication.platformName()}")
        self.move(g.center().x() - SIZE // 2, g.bottom() + 1 - SIZE)
        # Kedi şekli yerine yuvarlak köşeli bir şekil: köşelerdeki boşluklar tıklamayı geçirmeli.
        path = QPainterPath()
        path.addRoundedRect(QRect(0, 0, SIZE, SIZE), 40, 40)
        self.shape = QRegion(path.toFillPolygon().toPolygon())
        self._drag: QPoint | None = None

    def showEvent(self, _e) -> None:
        self.setMask(self.shape)
        ok = set_input_region(int(self.winId()), self.shape)
        log(f"pencere={self.geometry().getRect()} tıklama şekli ayarlandı: {ok}")

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setClipRegion(self.shape)
        p.fillRect(self.rect(), QColor(235, 215, 185))
        p.setPen(QColor(60, 50, 60))
        p.drawText(self.rect(), Qt.AlignCenter, "Afrodit\n(deneme)")

    def mousePressEvent(self, e) -> None:
        pos = e.position().toPoint()
        log(f"tık konum={pos.x()},{pos.y()}")
        self._drag = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e) -> None:
        if self._drag is not None:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _e) -> None:
        self._drag = None
        log(f"bırakıldı, pencere={self.geometry().getRect()}")

    def mouseDoubleClickEvent(self, _e) -> None:
        QApplication.quit()

    def wheelEvent(self, _e) -> None:
        log("kaydırma (pencereye geldi)")

    def enterEvent(self, _e) -> None:
        log("fare girdi")

    def leaveEvent(self, _e) -> None:
        log("fare çıktı")


def main() -> int:
    app = QApplication(sys.argv)
    w = Smoke()
    w.show()
    QTimer.singleShot(120_000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
