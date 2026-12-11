from PySide6.QtGui import QColor, QImage

from aphrodite.brain import Action
from aphrodite.cat import Cat
from aphrodite.sprites import Animation, Frame
from aphrodite.window import CatWindow
from aphrodite.world import World


def _img():
    img = QImage(112, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    for x in range(30, 80):
        for y in range(60, 109):
            img.setPixelColor(x, y, QColor(9, 9, 9, 255))
    return img


class Pol:
    def next_action(self, _n):
        return Action("sit_idle", 5.0)


def make():
    lib = {"sit_idle": Animation("sit_idle", "side", True, [Frame(_img(), 100, 56, 108, 0)])}
    world = World(1080, 52, 1920)
    w = CatWindow()
    return Cat(lib, world, w, Pol(), 900), w, world


def test_window_is_tight_around_opaque_pixels_and_ground_stays():
    cat, w, world = make()
    cat.start()
    assert (w.width(), w.height()) == (50, 49)
    # zemin noktası x=900 → karenin sol kenarı 844; kutu x=30'dan başlar
    assert w.x() == 900 - 56 + 30
    # kutunun alt kenarı (satır 108) zeminin son satırı (1079) ile aynı
    assert w.y() + w.height() - 1 == 1079
    cat.stop()


def test_drag_keeps_x_in_bounds_and_follows_cursor_up():
    cat, w, world = make()
    cat.start()
    cat.begin_drag(900, 1040)
    cat.drag_to(99999, 500)
    assert world.left + 56 <= cat.x <= world.right - 56
    assert cat.lift > 0
    cat.drag_to(-500, 1040)
    assert cat.x == world.left + 56
    cat.stop()


def test_drop_falls_to_floor_and_keeps_x():
    cat, w, world = make()
    cat.start()
    cat.begin_drag(900, 1040)
    cat.drag_to(700, 600)
    x = cat.x
    landed = []
    cat.on_landed = lambda: landed.append(1)
    cat.end_drag()
    for _ in range(5):
        cat.step_lift(0.05)
    assert cat.lift > 0 or landed
    for _ in range(5):
        cat.step_lift(0.05)
    assert cat.lift == 0 and landed == [1]
    assert cat.x == x
    cat._render()
    assert w.y() + w.height() - 1 == 1079
    cat.stop()


def test_landing_callback_sees_final_window_position():
    """Bırakınca iniş geri çağrısı zeminde render edilmiş pencereyi görmeli (eski kare konumunu değil)."""
    cat, w, world = make()
    cat.start()
    ground_y = w.y()
    cat.begin_drag(900, 1040)
    cat.drag_to(900, 100)
    assert w.y() < ground_y
    seen = []
    cat.on_landed = lambda: seen.append(w.y())
    cat.end_drag()
    for _ in range(40):
        cat.step_lift(0.05)
    assert seen == [ground_y]
    cat.stop()
