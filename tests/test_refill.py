import time

from PySide6.QtWidgets import QApplication

from aphrodite.props import Bowls, Litter
from aphrodite.propwin import RefillViews

A = "app/assets"


def _wait(app, cond, s=4.0):
    end = time.time() + s
    while time.time() < end and not cond():
        app.processEvents()
        time.sleep(0.005)


def test_refill_fills_at_fill_at_frame_then_hides():
    app = QApplication.instance() or QApplication([])
    b, L, got = Bowls(x=900, food=0.0, water=0.0), Litter(x=500, state="used"), []
    r = RefillViews(A, b, L, 1000, got.append)
    r.play("food")
    assert r.busy("food") and got == []                    # fill_at (10) henüz gelmedi
    _wait(app, lambda: got)
    assert got == ["food"] and r.busy("food")             # dolum anı animasyon bitmeden
    _wait(app, lambda: not r.busy("food"))
    assert not r.busy("food") and not r.win["food"].isVisible()
    r.play("food"); r.play("food")                        # sürerken ikinci istek yok sayılır
    assert r.busy("food")
    r.hide()
    assert got.count("food") >= 1


def test_hooded_box_and_missing_art_clean_instantly():
    QApplication.instance() or QApplication([])
    got = []
    r = RefillViews(A, Bowls(x=900), Litter(x=500, type="hooded", state="used"), 1000, got.append)
    r.play("litter")
    assert got == ["litter"] and not r.busy("litter")      # kapaklıda animasyon yok
    r.enabled = False
    r.play("water")
    assert got == ["litter", "water"]
