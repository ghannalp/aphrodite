import random

from aphrodite import states
from aphrodite.brain import Brain
from aphrodite.needs import Needs, tick
from aphrodite.props import Bowls, load_prop, palettes
from aphrodite.sprites import load_library

FLOOR = 1000


def test_bowl_levels_and_consume():
    b = Bowls(x=1000, food=1.0, water=0.0)
    assert b.state("food") == "full" and b.state("water") == "empty" and b.empty("water")
    used = b.consume("food", 1000)
    assert 0 < used < 1000 and b.empty("food")      # boşalınca durur, gerçek süreyi döner
    b.fill("food"); b.food = 0.4
    assert b.state("food") == "half"
    assert b.stand_spot("food") == (956, False)
    sx, left = b.stand_spot("water")
    assert left and b.bowl_x("water") == 1048 and sx == b.bowl_x("water") + 44


def test_bowls_roundtrip_and_palette_fallback():
    b = Bowls(x=900, food=0.3, water=0.8, palette="lila")
    r = Bowls.from_dict(b.to_dict(), 500, "mercan", {"lila", "mercan"})
    assert (r.x, r.food, r.water, r.palette) == (900, 0.3, 0.8, "lila")
    r = Bowls.from_dict({"palette": "yok", "x": "bozuk"}, 500, "mercan", {"mercan"})
    assert r.palette == "mercan" and r.x == 500


def test_props_load():
    pals, default = palettes("app/assets")
    assert len(pals) == 7 and default == "mercan"
    p = load_prop("app/assets", "prop_food_bowl", "lila")
    assert p and set(p.states) >= {"empty", "half", "full"} and (p.fw, p.fh) == (32, 16)


def _brain(seed, **needs):
    lib = load_library("app/assets")
    b = Brain(random.Random(seed), Needs(energy=0.8, **needs), bounds=(110, 1800), x=600, state="stand", available=set(lib))
    b.floor_y = FLOOR
    b.bowls = Bowls(x=1200, food=1.0, water=1.0)
    b.dwell_scale = 0.1
    return b, {n: a.duration_ms / 1000 for n, a in lib.items()}


def _run(b, dur, seconds=900):
    now, acts = 0.0, []
    while now < seconds:
        a = b.next_action(now)
        acts.append(a.anim)
        if a.move_to_x is not None:
            b.x = a.move_to_x
        d = a.duration_s if a.duration_s is not None else dur.get(a.anim, 3.0)
        dst = states.ANIM_STATES.get(a.anim, ("", b.state))[1]
        b.needs = tick(b.needs, d, dst)
        now += d
    return acts


def test_hungry_cat_walks_eats_and_gets_sated():
    b, dur = _brain(1, hunger=0.7)
    acts = _run(b, dur)
    assert "stand_to_eat" in acts and "eat" in acts and "eat_to_stand" in acts
    assert acts.index("stand_to_eat") < acts.index("eat") < acts.index("eat_to_stand")
    assert b.needs.hunger < 0.35 and b.bowls.food < 1.0 and b.stats["meals"] >= 1


def test_thirsty_cat_drinks_from_the_right_side_facing_left():
    b, dur = _brain(2, thirst=0.7)
    seen = []
    now = 0.0
    for _ in range(200):
        a = b.next_action(now)
        if a.anim == "stand_to_drink":
            seen.append((b.x, a.facing_left))
        if a.move_to_x is not None:
            b.x = a.move_to_x
        now += a.duration_s or dur.get(a.anim, 3.0)
        b.needs = tick(b.needs, a.duration_s or dur.get(a.anim, 3.0), states.ANIM_STATES.get(a.anim, ("", b.state))[1])
    assert seen and seen[0] == (b.bowls.stand_spot("water")[0], True)


def test_empty_bowl_waits_then_gives_up_and_refill_goes_at_once():
    b, dur = _brain(3, hunger=0.8)
    b.bowls.food = 0.0
    acts = _run(b, dur, 300)
    assert "sit_wait_bowl" in acts and "eat" not in acts
    assert b._giveup_until.get("food", 0) > 0 and b._meal is None
    b.bowls.food = 1.0
    b.on_refill("food")
    assert b.interrupt_pending and "food" not in b._giveup_until
    b._on_interrupt() if hasattr(b, "_on_interrupt") else None
    acts = _run(b, dur, 300)
    assert "eat" in acts


def test_bowls_off_without_props():
    b, dur = _brain(4, hunger=0.9)
    b.bowls = None
    assert "eat" not in _run(b, dur, 300)


def _session_seconds(kind, need0):
    from aphrodite.needs import level
    b = Brain(random.Random(1), Needs(hunger=need0, thirst=need0, energy=0.9), bounds=(110, 1800), x=900, state="stand")
    b.floor_y = FLOOR
    b.bowls = Bowls(x=1000, food=1.0, water=1.0)
    b.state = "eat" if kind == "food" else "drink"
    b._meal = {"kind": kind, "phase": "eat", "n": 0, "face_left": False, "x": 900}
    total = 0.0
    for _ in range(20):
        a = b._meal_step(0.0)
        if a is None or a.anim.endswith("_to_stand"):
            break
        total += a.duration_s
        b.needs = tick(b.needs, a.duration_s, "eat" if kind == "food" else "drink")
    return total


def test_meal_sessions_are_short_even_when_urgent():
    assert _session_seconds("food", 0.95) <= 10.0
    assert _session_seconds("water", 0.95) <= 8.0


def test_bar_color_and_hover_region():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from aphrodite.propwin import BowlViews, bar_color
    bw = Bowls(x=900, food=0.5, water=1.0)
    v = BowlViews("app/assets", bw, FLOOR)
    v.refresh()
    assert not v.back["food"].region.isEmpty()                  # hover yalnız kabın opak pikselleri
    assert v.back["food"].region.boundingRect().width() <= 32
    assert bar_color(v.props["food"]).alpha() == 255
    v.visible = True
    v._hover("food", True); v._hover("water", True)
    assert v.bars["food"].isVisible() and v.bars["water"].isVisible()
    v.set_active("food")                       # kedi yerken o kabın çubuğu gizlenir (imleç üstünde olsa bile)
    assert not v.bars["food"].isVisible() and v.bars["water"].isVisible()
    v.set_active(None)                         # kedi gidince geri gelir
    assert v.bars["food"].isVisible()
    v._hover("food", False); v._hover("water", False)
    assert not v.bars["food"].isVisible() and not v.bars["water"].isVisible()
    v.hide()
