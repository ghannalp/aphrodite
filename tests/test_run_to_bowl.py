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
    b = _plan("food", hunger=0.5)
    assert "run" not in _anims(b) and "walk" in _anims(b)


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
