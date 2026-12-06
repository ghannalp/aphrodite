"""Pencere denemesi (Adım 0).

Ekran boyunda şeffaf, çerçevesiz, her zaman üstte, görev çubuğunda görünmeyen bir pencere açar.
Ekranın alt kenarında 112x112'lik bir kare çizer; yalnızca kare tıklanabilir, geri kalan her yer
tıklamayı alttaki pencerelere geçirir. Kareyi sürükleyerek taşıyabilirsin.
Kareye çift tıkla ya da 60 sn bekle: pencere kapanır.

Çalıştır:  QT_QPA_PLATFORM=xcb .venv/bin/python tools/smoke_window.py
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QRegion
from PySide6.QtWidgets import QApplication, QWidget

SIZE = 112


class Smoke(QWidget):
    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        screen = QGuiApplication.primaryScreen()
        self.setGeometry(screen.geometry())
        avail = screen.availableGeometry()
        print(f"ekran={screen.geometry().getRect()} kullanilabilir={avail.getRect()} "
              f"platform={QGuiApplication.platformName()}", flush=True)
        self.box = QRect(screen.geometry().width() // 2, screen.geometry().height() - SIZE, SIZE, SIZE)
        self._drag: QPoint | None = None
        self._update_mask()

    def _update_mask(self) -> None:
        self.setMask(QRegion(self.box))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.fillRect(self.box, QColor(235, 215, 185))
        p.setPen(QColor(60, 50, 60))
        p.drawRect(self.box.adjusted(0, 0, -1, -1))
        p.drawText(self.box, Qt.AlignCenter, "Afrodit\n(deneme)")

    def mousePressEvent(self, e) -> None:
        print("tık", flush=True)
        self._drag = e.position().toPoint() - self.box.topLeft()

    def mouseMoveEvent(self, e) -> None:
        if self._drag is not None:
            old = QRect(self.box)
            self.box.moveTopLeft(e.position().toPoint() - self._drag)
            self._update_mask()
            self.update(old.united(self.box))

    def mouseReleaseEvent(self, _e) -> None:
        self._drag = None

    def mouseDoubleClickEvent(self, _e) -> None:
        QApplication.quit()


def main() -> int:
    app = QApplication(sys.argv)
    w = Smoke()
    w.show()
    QTimer.singleShot(60_000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
