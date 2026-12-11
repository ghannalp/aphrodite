from PySide6.QtGui import QColor, QImage

from aphrodite.animator import Animator
from aphrodite.sprites import Animation, Frame


def _anim(loop: bool, dxs=(2, 3, 4), ms=100) -> Animation:
    frames = []
    for i, dx in enumerate(dxs):
        img = QImage(4, 4, QImage.Format_ARGB32)
        img.fill(QColor(i, 0, 0, 255))
        frames.append(Frame(img, ms, 1, 3, dx))
    return Animation("t", "side", loop, frames)


def test_animator_loops_and_reports_change():
    a = Animator()
    a.play(_anim(True))
    assert a.current_frame.image.pixelColor(0, 0).red() == 0
    assert a.tick(50) is False
    assert a.tick(50) is True       # 100 ms doldu: kare 1
    assert a.current_frame.image.pixelColor(0, 0).red() == 1
    assert a.tick(200) is True      # kare 2'yi geçip başa sardı
    assert a.current_frame.image.pixelColor(0, 0).red() == 0
    assert a.tick(10) is False


def test_animator_one_shot_calls_on_done_once():
    calls = []
    a = Animator()
    a.play(_anim(False), on_done=lambda: calls.append(1))
    a.tick(100)
    a.tick(100)
    assert calls == []
    a.tick(100)
    assert calls == [1]
    assert a.current_frame.image.pixelColor(0, 0).red() == 2  # son karede kalır
    a.tick(1000)
    a.tick(1000)
    assert calls == [1]


def test_animator_on_done_may_start_next_animation():
    a = Animator()
    seen = []

    def again():
        seen.append("done")
        a.play(_anim(True, dxs=(9,)))

    a.play(_anim(False, dxs=(1,)), on_done=again)
    assert a.tick(100) is True
    assert seen == ["done"]
    assert a.current_frame.dx == 9


def test_animator_consumed_dx_sums_passed_frames():
    a = Animator()
    a.play(_anim(True))
    a.tick(50)
    assert a.consumed_dx() == 0
    a.tick(50)                      # kare 0 geçti
    assert a.consumed_dx() == 2
    a.tick(250)                     # kare 1 (3) ve kare 2 (4) geçti, kare 0 başladı
    assert a.consumed_dx() == 7
    a.tick(10)
    assert a.consumed_dx() == 0


def test_animator_ms_to_next_frame():
    a = Animator()
    a.play(_anim(True))
    assert a.ms_to_next() == 100
    a.tick(30)
    assert a.ms_to_next() == 70


def test_smooth_dx_sums_to_frame_dx_and_flows_each_tick():
    from aphrodite.sprites import Animation, Frame
    from aphrodite.animator import Animator
    import PySide6.QtGui as g
    img = g.QImage(2, 2, g.QImage.Format_ARGB32)
    a = Animator()
    a.play(Animation("w", "side", True, [Frame(img, 80, 0, 0, 4), Frame(img, 80, 0, 0, 4)]))
    total, ticks = 0.0, []
    for _ in range(20):
        a.tick(16)
        ticks.append(a.smooth_dx())
        total += a.smooth_dx()
    assert all(t > 0 for t in ticks)                 # her tick'te akar, sıçramaz
    assert abs(total - 4 * 320 / 80) < 1e-6          # 320 ms = 4 kare × 4 px
    assert a.moving
