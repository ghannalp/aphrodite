from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from aphrodite.sprites import Frame
from aphrodite.window import CatWindow


def _frame(ax=56, ay=108):
    img = QImage(112, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    img.setPixelColor(56, 100, QColor(1, 2, 3, 255))
    return Frame(img, 80, ax, ay, 0)


def test_show_frame_x_puts_ground_point_on_anchor():
    w = CatWindow()
    w.show_frame(_frame(), x=500, floor_y=1080)
    assert (w.x(), w.y()) == (500 - 56, 1080 - 112)
    assert (w.width(), w.height()) == (112, 112)


def test_show_frame_never_goes_below_screen_bottom():
    w = CatWindow()
    w.show_frame(_frame(ay=108), x=500, floor_y=1080)
    assert w.y() == 1080 - 112          # taşmak yerine ekran altında durur
    w.show_frame(_frame(ay=111), x=500, floor_y=1080)
    assert w.y() == 1080 - 1 - 111      # ay=111: ayak tam zemine oturur
    w.show_frame(_frame(ay=60), x=500, floor_y=1080)
    assert w.y() == 1080 - 112


def test_window_has_no_focus_flags():
    from PySide6.QtCore import Qt
    w = CatWindow()
    assert w.windowFlags() & Qt.WindowDoesNotAcceptFocus
    assert w.windowFlags() & Qt.WindowStaysOnTopHint
    assert w.focusPolicy() == Qt.NoFocus
