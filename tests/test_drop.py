import random

from aphrodite.brain import RUN_STOP_PX, Brain
from aphrodite.needs import Needs
from aphrodite.props import Bowls
from aphrodite.sprites import load_library


def _b(state, **needs):
    lib = load_library("app/assets")
    b = Brain(random.Random(5), Needs(energy=0.8, **needs), bounds=(110, 1800), x=1100, state=state, available=set(lib))
    b.floor_y = 1000
    b.bowls = Bowls(x=1200, food=1.0, water=1.0)
    return b


def _until(b, name, limit=60, now=0.0):
    for _ in range(limit):
        a = b.next_action(now)
        if a.move_to_x is not None:
            b.x = a.move_to_x
        if a.anim == name:
            return a
    raise AssertionError(name)


def test_drop_during_eat_cancels_meal_and_walks_back():
    b = _b("stand", hunger=0.7)   # %80 altı: dolu kaba yürür (%80 üstü koşar, aşağıdaki test)
    _until(b, "eat")
    assert b._meal is not None
    b.on_grabbed()
    assert b._meal is None and not b._queue
    b.on_dropped(300)                                   # sol yarıya bırakıldı
    assert b.x == 300 and b.interrupt_pending
    walk = _until(b, "walk")
    assert walk.move_to_x > 300 and not walk.facing_left   # hâlâ aç: kaba doğru yürür (mama kabı sağda)
    _until(b, "eat")                                    # eski konuma sapmadan yeniden yemeye başlar
    assert abs(b.x - b.bowls.stand_spot("food")[0]) <= 3


def test_drop_during_walk_forgets_old_target():
    b = _b("sit", hunger=0.8)
    a = _until(b, "walk")
    old_target = a.move_to_x
    b.needs = Needs(energy=0.8, hunger=0.1, thirst=0.1)  # artık aç değil
    b.on_dropped(200)
    assert not b._queue
    for _ in range(30):
        a = b.next_action(0.0)
        assert a.move_to_x != old_target or abs(old_target - 200) < 1
        if a.move_to_x is not None:
            assert abs(a.move_to_x - 200) < 1700
            b.x = a.move_to_x


def test_drop_clears_queued_wall_scratch():
    b = _b("stand", claws=0.9)
    b.needs.hunger = 0.1
    b.next_action(0.0)                                    # tırnak planı kuyruğa girer
    assert b._queue or b.state == "walk"
    b.on_grabbed()
    b.on_dropped(400)
    names = []
    for _ in range(3):
        a = b.next_action(1.0)
        names.append((a.anim, a.move_to_x))
        if a.move_to_x is not None:
            b.x = a.move_to_x
    # eski zincirdeki mutlak x'lere değil, bırakılan konumdan yeni karara göre hareket
    assert b.x >= 110 and b.stats["hunts"] == 0


def test_drop_aborts_hunt_and_clamps_x():
    b = _b("stand")
    b.state = "crouch"
    b.on_dropped(99999)
    assert b.x == 1800 and b.state == "stand" and b._hunt is None


def test_cat_drag_overrides_action_and_lands(monkeypatch):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from aphrodite.cat import Cat
    from aphrodite.window import CatWindow
    from aphrodite.world import World
    app = QApplication.instance() or QApplication([])
    lib = load_library("app/assets")
    b = _b("stand", hunger=0.8)
    w = World(left=52, right=1900, floor_y=1000)
    cat = Cat(lib, w, CatWindow(), b, 1100)
    for _ in range(6):
        cat._begin(cat._next())
        if cat.action.anim == "eat":
            break
    cat.begin_drag(1100, 950)
    assert b._meal is None and cat.dragging
    cat.drag_to(300, 990)
    cat.end_drag()                                         # zemine bırakıldı (lift = 0): hemen iner
    assert b.x == cat.x == 303 and cat.action.anim == "scruff_land"   # ense tutma biter: scruff_land → stand_idle → beyin


def test_drag_scruff_overrides_any_state_when_present():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from aphrodite.cat import Cat
    from aphrodite.window import CatWindow
    from aphrodite.world import World
    QApplication.instance() or QApplication([])
    lib = load_library("app/assets")
    lib["drag_scruff"] = lib["sit_idle"]                  # nape/lean'siz basit hâl de çalışır
    b = _b("stand", hunger=0.8)
    cat = Cat(lib, World(left=52, right=1900, floor_y=1000), CatWindow(), b, 1100)
    for _ in range(6):
        cat._begin(cat._next())
        if cat.action.anim == "eat":
            break
    assert cat.animator.animation is not lib["sit_idle"]
    cat.begin_drag(1100, 950)
    assert cat.animator.animation is lib["sit_idle"]


def _scruff_cat(facing_left=False):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from aphrodite.cat import Cat
    from aphrodite.window import CatWindow
    from aphrodite.world import World
    QApplication.instance() or QApplication([])
    lib = load_library("app/assets")
    b = _b("stand", hunger=0.2)
    b.facing_left = facing_left
    cat = Cat(lib, World(left=52, right=1900, floor_y=1000), CatWindow(), b, 1100)
    cat.facing_left = facing_left
    return cat, b


def test_scruff_nape_anchor_and_mirror():
    cat, _ = _scruff_cat()
    cat.begin_drag(1100, 800)
    f = cat.animator.animation.frames[0]
    assert cat.animator.animation.nape == (45, 21)
    assert cat.x == 1100 + 3                                     # ense (45) zemin noktasının (48) 3 px solunda → x = imleç + 3
    assert 999 - round(cat.lift) - (f.ay - 21) == 800            # imleç zemin noktasının 88 px üstünde
    cat2, _ = _scruff_cat(facing_left=True)
    cat2.begin_drag(1100, 800)
    assert cat2.x == 1100 - 3                                    # aynalı: ense 3 px sağda


def test_scruff_lean_follows_drag_speed_and_mirrors():
    cat, _ = _scruff_cat()
    cat.begin_drag(1100, 800)
    anim = cat.animator.animation
    order = anim.lean["order"]
    assert cat.animator.block == order.index(0)
    cat.drag_pose(600.0)                                         # bakış yönüne hızlı sürükleme: düzey +2
    assert cat.animator.block == order.index(2)
    cat.drag_pose(-600.0)
    assert cat.animator.block == order.index(-2)
    cat.drag_pose(0.0)
    assert cat.animator.block == order.index(0)
    i0 = cat.animator._i
    cat.drag_pose(230.0)                                         # kare i mod loop korunur
    assert cat.animator._i % 12 == i0 % 12
    cat3, _ = _scruff_cat(facing_left=True)
    cat3.begin_drag(1100, 800)
    cat3.drag_pose(-600.0)                                       # sola bakıp sola sürükleme = ileri yön: +2
    assert cat3.animator.block == order.index(2)


def test_scruff_land_then_stand_idle_then_brain_fresh():
    cat, b = _scruff_cat()
    b.state = "sit"
    cat.begin_drag(1100, 800)
    cat.drag_to(700, 800)
    cat.end_drag()
    for _ in range(80):
        cat.step_lift(0.05)
    assert cat.lift == 0 and cat.action.anim == "scruff_land" and b.state == "stand" and b.x == cat.x
    cat._begin(cat._next())
    assert cat.action.anim == "stand_idle"
    cat.begin_drag(700, 990)                                     # yeniden tutulursa bekleyen zincir iptal
    assert cat._pending == []


def test_drop_during_eat_very_hungry_runs_back():
    b = _b("stand", hunger=0.9)
    _until(b, "eat")
    b.on_grabbed()
    b.on_dropped(300)
    run = _until(b, "run")
    # koşu, run_to_walk'un kat ettiği yol kadar önce biter (testte geçiş kareleri x'i taşımaz)
    assert run.move_to_x == b.bowls.stand_spot("food")[0] - RUN_STOP_PX
    _until(b, "eat")
