import random

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage

from aphrodite.balloons import BalloonDirector, BalloonPlayer, load_balloons
from aphrodite.needs import Needs
from aphrodite.sprites import Frame, _cropped
from aphrodite.window import CatWindow


class Clock:
    def __init__(self): self.t = 100.0
    def __call__(self): return self.t


def _player(assets_dir, clk):
    return BalloonPlayer(load_balloons(assets_dir), clock=clk)


def test_all_seven_balloons_load(assets_dir):
    b = load_balloons(assets_dir)
    assert set(b.defs) == {"angry", "heart", "drop", "food", "zzz", "exclaim", "question"}
    assert b.gap == 2 and "sit_idle" in b.head_top
    assert b.defs["zzz"].intro == [] and len(b.defs["zzz"].loop) == 4


def test_timeline_intro_loop_outro(assets_dir):
    clk = Clock()
    p = _player(assets_dir, clk)
    assert p.current() is None and p.ms_to_next() is None
    assert p.show("food", 3.0)
    d = p.set.defs["food"]
    assert p.current() is d.frames[0]                     # intro: küçük boş baloncuk
    clk.t += 0.1
    assert p.current() is d.frames[1]                     # loop başı
    clk.t += 0.45
    assert p.current() is d.frames[2]
    assert 10 <= p.ms_to_next() <= 450
    clk.t += 2.57                                         # elapsed 3.12: loop (0.09–3.09) bitti → outro
    assert p.current() is d.frames[0]
    clk.t += 0.2
    assert p.current() is None and p.kind is None         # bitti, kendiliğinden kalktı


def test_zzz_has_no_intro_outro(assets_dir):
    clk = Clock()
    p = _player(assets_dir, clk)
    p.show("zzz", 1.0)
    assert p.current() is p.set.defs["zzz"].frames[0]
    clk.t += 1.01
    assert p.current() is None


def test_head_point_mirrors_dx_only_for_side_view(assets_dir):
    p = _player(assets_dir, Clock())
    assert p.head_point("sit_idle", False) == (15, -67 - 2)
    assert p.head_point("sit_idle", True) == (-15, -69)
    assert p.head_point("loaf_front", True, "front") == (6, -45)
    assert p.head_point("bilinmeyen_anim", False) == (6, -45)   # son nokta


def test_director_global_gap_and_kind_cooldown(assets_dir):
    clk = Clock()
    p = _player(assets_dir, clk)
    d = BalloonDirector(p, random.Random(1), clock=clk)
    assert d.trigger("food")
    clk.t += 10
    assert not d.trigger("drop")              # genel bekleme (90 sn)
    assert d.trigger("angry", user=True)      # kullanıcı olayı kısa beklemeyle
    clk.t += 100
    assert not d.trigger("food")              # tür bekleme süresi (900 sn)
    clk.t += 900
    assert d.trigger("food")


def test_director_events_from_stats_and_needs(assets_dir):
    clk = Clock()
    p = _player(assets_dir, clk)
    d = BalloonDirector(p, random.Random(0), clock=clk)
    stats = {"hunts": 0, "caught": 0, "missed": 0}
    d.on_action("stand_idle", Needs(), stats)
    assert p.kind is None
    d.on_action("stalk", Needs(), stats)
    assert p.kind == "exclaim"
    clk.t += 200
    p.clear()
    d.on_action("sit_idle", Needs(), {"hunts": 1, "caught": 0, "missed": 1})
    assert p.kind == "question"
    clk.t += 200
    p.clear()
    d.on_action("sit_idle", Needs(), {"hunts": 2, "caught": 1, "missed": 1})
    assert p.kind == "heart"


def test_director_hungry_and_sleep(assets_dir):
    clk = Clock()
    p = _player(assets_dir, clk)
    shown = set()
    for seed in range(40):
        clk.t += 2000
        p.clear()
        d = BalloonDirector(p, random.Random(seed), clock=clk)
        d.on_action("sit_idle", Needs(hunger=0.8), {})
        shown.add(p.kind)
        p.clear()
        d.on_action("sleep", Needs(), {})
        shown.add(p.kind)
    assert {"food", "zzz"} <= shown
    d.on_action("eat", Needs(hunger=0.9), {})     # yerken "aç" balonu çıkmaz
    clk.t += 2000
    p.clear()
    d.on_action("eat", Needs(hunger=0.9), {})
    assert p.kind is None


def test_window_grows_for_balloon_and_input_stays_cat_only(qapp):
    img = QImage(112, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    for x in range(50, 60):
        for y in range(90, 100):
            img.setPixelColor(x, y, QColor(1, 2, 3, 255))
    cat = Frame(img, 80, 56, 108, 0)
    bimg = QImage(21, 20, QImage.Format_ARGB32)
    bimg.fill(QColor(0, 0, 0, 0))
    for x in range(21):
        for y in range(18):
            bimg.setPixelColor(x, y, QColor(255, 255, 255, 255))
    bal = _cropped(bimg, 90, 4, 18, 0)
    w = CatWindow()
    w.show_frame(cat, 500, 1080)
    plain = w.geometry()
    # çapa kafanın 20 px üstünde, kediden 6 px sağda
    ax, ay = 500 + 6, 1080 - 1 - 108 + 90 - 20
    w.show_frame(cat, 500, 1080, (bal, ax - bal.ax, ay - bal.ay))
    g = w.geometry()
    assert g.contains(plain) and g.height() > plain.height() and g.width() > plain.width()
    assert g.bottom() == plain.bottom()
    w.show_frame(cat, 500, 1080)                 # balon kalkınca eski sıkı kutuya döner
    assert w.geometry() == plain
