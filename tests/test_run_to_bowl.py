import pytest

from aphrodite import states
from aphrodite.brain import RUN_STOP_PX, Brain
from tests.test_bowls import _brain, FLOOR  # noqa: F401


def _plan(kind, hunger=0.1, thirst=0.1, x=300, bowl_x=1200, sleeping=False, state="stand", seed=3):
    b, _ = _brain(seed, hunger=hunger, thirst=thirst)
    b.bowls.x = bowl_x
    b.x = x
    b.state = "sleep" if sleeping else state
    if sleeping:
        b.needs.energy = 0.3
    b._queue.clear()
    b.bowls.fill(kind)
    b.on_refill(kind)
    assert b._plan_meal(kind, 0.0)
    return b


def _anims(b):
    return [a.anim for a in b._queue]


def test_red_refill_runs():
    for kind, kw in (("food", dict(hunger=0.95)), ("water", dict(thirst=0.95))):
        b = _plan(kind, **kw)
        an = _anims(b)
        assert "walk_to_run" in an and "run" in an and "run_to_walk" in an, an


def test_not_red_walks():
    b, _ = _brain(3, hunger=0.3)
    b.bowls.x, b.x = 1200, 300
    b.bowls.fill("food")
    b.on_refill("food")          # %40 altı: koşmaz (zaten mamaya gitmez)
    assert not b._rush


def test_red_other_need_does_not_run():
    b = _plan("food", hunger=0.2, thirst=0.95)
    assert "run" not in _anims(b)


def test_short_distance_walks():
    b = _plan("food", hunger=0.95, x=1000)
    assert "run" not in _anims(b)


def test_already_at_bowl_no_run():
    b, _ = _brain(3, hunger=0.95)
    sx, _l = b.bowls.stand_spot("food")
    b.x = sx
    b.bowls.fill("food")
    b._plan_meal("food", 0.0)
    assert "run" not in _anims(b) and "walk" not in _anims(b)


@pytest.mark.parametrize("x0", [300, 1790])
def test_stops_at_bowl_without_overshoot(x0):
    b = _plan("food", hunger=0.95, x=x0, bowl_x=1000 if x0 > 1000 else 1200)
    sx, _l = b.bowls.stand_spot("food")
    run = next(a for a in b._queue if a.anim == "run")
    d = 1 if sx > x0 else -1
    assert run.move_to_x == int(sx - d * RUN_STOP_PX)
    assert (run.move_to_x - x0) * d > 0 and (sx - run.move_to_x) * d > 0   # kabın önünde biter


def test_asleep_wakes_first_then_runs():
    b, _ = _brain(3, hunger=0.95)
    b.bowls.food = 1.0
    b.state = "sleep"
    b.x = 300
    b.on_refill("food")
    assert b.interrupt_pending
    acts, now = [], 0.0
    for _ in range(40):
        a = b.next_action(now)
        now += a.duration_s or 3.0
        acts.append(a.anim)
        if a.move_to_x is not None:
            b.x = a.move_to_x
        if "eat" in acts:
            break
    assert "run" in acts and acts.index("run") > 0
    assert acts.index("run") < acts.index("eat")
    assert acts[0] != "run"


def test_alert_only_when_red():
    b, _ = _brain(3, hunger=0.95, thirst=0.2)
    got = []
    b.on_alert = lambda: got.append(1)
    b.on_refill("food"); b.on_refill("water")
    assert got == [1]


def test_empty_bowl_walks_even_when_red():
    b, _ = _brain(3, hunger=0.95)
    b.bowls.food = 0.0
    b.x = 300
    b._plan_meal("food", 0.0)
    assert "run" not in _anims(b)



def test_refill_at_40_percent_runs_even_below_meal_threshold():
    """Kullanıcı kararı: açlık %40'ı geçtiyse boş kabı doldurunca koşarak gelir (normalde %60'tan önce mamaya gitmez)."""
    b = _plan("food", hunger=0.45)
    assert "run" in _anims(b)
    assert not b._rush   # koşu bir kez: bir sonraki normal öğün yürüyerek


def test_refill_below_40_percent_does_not_rush():
    b, _ = _brain(3, hunger=0.3)
    b.bowls.fill("food")
    b.on_refill("food")
    assert not b._meal_wanted("food")


def _full_bowl_plan(hunger):
    b, _ = _brain(3, hunger=hunger)
    b.bowls.x, b.x = 1200, 300
    b.bowls.fill("food")
    assert b._plan_meal("food", 0.0)
    return _anims(b)


def test_full_bowl_walks_below_80():
    an = _full_bowl_plan(0.7)
    assert "run" not in an and "walk" in an


def test_full_bowl_runs_at_80():
    assert "run" in _full_bowl_plan(0.85)


def test_refill_while_walking_to_empty_bowl_switches_to_run():
    """Gerçek deneme: aç kedi boş kaba bekleme için yürürken mama dolduruldu → yürümeye devam ediyordu."""
    b, _ = _brain(3, hunger=0.65)
    b.bowls.x, b.x = 1200, 300
    b.bowls.food = 0.0
    assert b._plan_meal("food", 0.0)
    assert b._meal["phase"] == "wait" and "walk" in _anims(b) and "run" not in _anims(b)
    walk = next(a for a in b._queue if a.anim == "walk")
    b._queue = b._queue[b._queue.index(walk) + 1:]   # yürüyüşün ortası: kalan zincir kuyrukta
    b.bowls.fill("food")
    b.on_refill("food")
    assert b.interrupt_pending
    b.x = 500
    seen = []
    for _ in range(12):
        a = b.next_action(0.0)
        seen.append(a.anim)
        if a.move_to_x is not None:
            b.x = a.move_to_x
    assert "run" in seen, seen


def test_refill_food_while_walking_to_water_switches_to_food_run():
    """Gerçek demo: susuzluk de yüksekti, kedi suya yürürken mama dolduruldu → suya yürümeye devam ediyordu."""
    b, _ = _brain(3, hunger=0.65, thirst=0.7)
    b.bowls.x, b.x = 1200, 300
    b.bowls.food = 0.0
    assert b._plan_meal("water", 0.0)
    b.bowls.fill("food")
    b.on_refill("food")
    assert b.interrupt_pending
    a = b.next_action(0.0)
    seen = [a.anim]
    for _ in range(8):
        seen.append(b.next_action(0.0).anim)
    assert "run" in seen and b._meal["kind"] == "food", seen
