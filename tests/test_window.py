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
    # tek opak piksel (56,100): pencere 1x1, o pikselde
    assert (w.width(), w.height()) == (1, 1)
    assert (w.x(), w.y()) == (500 - 56 + 56, 1080 - 1 - 108 + 100)


def test_show_frame_never_goes_below_screen_bottom():
    w = CatWindow()
    w.show_frame(_frame(ay=60), x=500, floor_y=1080)   # zemin noktası kutunun üstünde: kutu ekranda kalır
    assert w.y() + w.height() <= 1080
    w.show_frame(_frame(ay=111), x=500, floor_y=1080)
    assert w.y() + w.height() <= 1080


def test_window_has_no_focus_flags():
    from PySide6.QtCore import Qt
    w = CatWindow()
    assert w.windowFlags() & Qt.WindowDoesNotAcceptFocus
    assert w.windowFlags() & Qt.WindowStaysOnTopHint
    assert w.focusPolicy() == Qt.NoFocus


def test_cropped_frame_gives_same_geometry_as_full_frame():
    from aphrodite.sprites import _cropped, mirrored, Animation
    full = _frame()
    w1, w2 = CatWindow(), CatWindow()
    cr = _cropped(full.image, 80, 56, 108, 0)
    assert cr.image.width() < 112
    w1.show_frame(full, x=500, floor_y=1080)
    w2.show_frame(cr, x=500, floor_y=1080)
    assert w1.geometry() == w2.geometry()
    m_full = mirrored(Animation("a", "side", True, [full])).frames[0]
    m_crop = mirrored(Animation("a", "side", True, [cr])).frames[0]
    w1.show_frame(m_full, x=500, floor_y=1080)
    w2.show_frame(m_crop, x=500, floor_y=1080)
    assert w1.geometry() == w2.geometry()


def test_click_through_flag_toggles_without_error():
    w = CatWindow()
    w.show_frame(_frame(), x=500, floor_y=1080)
    w.set_click_through(True)
    assert w._click_through is True
    w.show_frame(_frame(), x=510, floor_y=1080)
    w.set_click_through(False)
    assert w._click_through is False


def test_default_flags_unchanged_and_ab_switches(monkeypatch):
    """Çalışma alanı kaydırma sorunu için A/B anahtarları (APHRODITE_AB): varsayılan bayraklar eskisiyle aynı."""
    from PySide6.QtCore import Qt
    from aphrodite.winflags import overlay_flags
    monkeypatch.delenv("APHRODITE_AB", raising=False)
    base = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
    assert overlay_flags() == base
    assert overlay_flags(True) == base | Qt.WindowTransparentForInput
    monkeypatch.setenv("APHRODITE_AB", "nostay,notool,nofocus")
    assert overlay_flags() == Qt.FramelessWindowHint


def test_set_input_region_skips_identical_shape(monkeypatch, qapp):
    from PySide6.QtGui import QRegion
    from PySide6.QtCore import QRect
    from aphrodite import xshape
    calls = []

    class Ext:
        def XShapeCombineRectangles(self, *a): calls.append(a)

    class X11:
        def XFlush(self, d): pass

    monkeypatch.setattr(xshape, "_open", lambda: ((X11(), Ext()), 1))
    monkeypatch.setattr(xshape.QGuiApplication, "platformName", staticmethod(lambda: "xcb"))
    xshape._last.clear()
    r = QRegion(QRect(0, 0, 10, 10))
    assert xshape.set_input_region(77, r) and len(calls) == 1
    assert xshape.set_input_region(77, QRegion(QRect(0, 0, 10, 10))) and len(calls) == 1   # aynı: atlanır
    xshape.set_input_region(77, QRegion(QRect(0, 0, 12, 10))) ; assert len(calls) == 2     # değişti
    xshape.set_input_region(77, QRegion(QRect(0, 0, 12, 10)), force=True); assert len(calls) == 3
