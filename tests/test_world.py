from aphrodite.world import World


def test_clamp_x_after_screen_shrinks():
    w = World(floor_y=1080, left=70, right=1280)
    assert w.clamp_x(1900, 112) == 1168
    assert w.clamp_x(-50, 112) == 70
    assert w.clamp_x(500, 112) == 500


def test_clamp_anchor_keeps_whole_frame_inside():
    w = World(floor_y=1080, left=70, right=1280)
    assert w.clamp_anchor(5000, 112) == 1280 - 56
    assert w.clamp_anchor(0, 112) == 70 + 56


def test_from_screen_uses_available_left_and_geometry_bottom(qapp):
    from PySide6.QtGui import QGuiApplication
    screen = QGuiApplication.primaryScreen()
    w = World.from_screen(screen)
    assert w.left == screen.availableGeometry().left()
    assert w.floor_y == screen.geometry().bottom() + 1
    assert w.right == screen.geometry().right() + 1
