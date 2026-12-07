import random
import re
from pathlib import Path

import pytest

from aphrodite import states
from aphrodite.brain import Brain
from aphrodite.needs import Needs, tick
from aphrodite.sprites import load_library

CALM = {"sleep", "loaf", "sit"}


@pytest.fixture
def durations(assets_dir):
    lib = load_library(assets_dir)
    return {n: a.duration_ms / 1000 for n, a in lib.items()}, set(lib)


def simulate(brain: Brain, durations: dict[str, float], hours: float = 8.0, step_user=None):
    """Beyni sanal zamanda çalıştırır; (zaman, eylem) listesi döner."""
    now, end, log = 0.0, hours * 3600, []
    while now < end:
        if step_user:
            step_user(brain, now)
        act = brain.next_action(now)
        d = act.duration_s if act.duration_s is not None else durations[act.anim]
        log.append((now, d, act))
        st = states.ANIM_STATES[act.anim][1]
        brain.needs = tick(brain.needs, d, st)
        now += d
    return log


def make(seed=1, **kw):
    return Brain(random.Random(seed), Needs(), bounds=(110, 1800), **kw)


def test_brain_never_jumps_without_transition(durations):
    dur, _ = durations
    log = simulate(make(2), dur, hours=40)
    assert len(log) > 5000
    prev = None
    for _, _, act in log:
        src, dst = states.ANIM_STATES[act.anim]
        if prev is not None:
            assert src == prev or src in states.GRAPH[prev], f"{prev} → {src} ({act.anim}) ani atlama"
        prev = dst


def test_brain_never_idles_without_animation(durations):
    dur, names = durations
    for _, _, act in simulate(make(3), dur, hours=20):
        assert act.anim in names


def test_wake_chain_order(durations):
    dur, _ = durations
    names = [a.anim for _, _, a in simulate(make(4), dur, hours=30)]
    chains = 0
    for i, n in enumerate(names):
        if n == "sleep" and i + 1 < len(names):
            nxt = names[i + 1 : i + 7]
            assert nxt[:2] == ["sleep_to_loaf", "loaf_stretch"]
            rest = nxt[2:]
            if rest[0] == "loaf_lick":
                rest = rest[1:]
            assert rest[:2] == ["loaf_to_sit", "sit_yawn"]
            chains += 1
    assert chains >= 3


def test_user_idle_leads_to_sleep_within_two_actions(durations):
    dur, _ = durations
    b = make(5)
    b.next_action(0.0)
    b.user_idle(700.0)
    assert b.interrupt_pending
    need = len(states.path(b.state, "sleep"))
    seen = [b.next_action(1.0).anim for _ in range(need + 1)]
    assert seen[need - 1] == "loaf_to_sleep" if need else True
    assert seen[-1] == "sleep"
    assert b.state == "sleep"


def test_user_idle_sleep_continues_until_user_returns_then_wakes_slowly(durations):
    b = make(6)
    b.next_action(0.0)
    b.user_idle(700.0)
    t = 1.0
    for _ in range(10):  # kullanıcı hâlâ yok: uyku tekrar tekrar sürer, uyanma zinciri yok
        a = b.next_action(t)
        t += a.duration_s or 5
    assert b.state == "sleep"
    b.user_returned()
    assert b.interrupt_pending
    chain = [b.next_action(t).anim for _ in range(4)]
    assert chain[:2] == ["sleep_to_loaf", "loaf_stretch"]


def test_sleep_duration_in_range(durations):
    dur, _ = durations
    sleeps = [a.duration_s for _, _, a in simulate(make(7), dur, hours=40) if a.anim == "sleep"]
    assert len(sleeps) >= 10
    assert all(240 <= s <= 1200 for s in sleeps)


def test_calm_time_budget(durations):
    dur, _ = durations
    total = calm = walking = 0.0
    for _, d, act in simulate(make(8), dur, hours=8):
        src, dst = states.ANIM_STATES[act.anim]
        total += d
        if src in CALM and dst in CALM:
            calm += d
        if src == "walk" or dst == "walk":
            walking += d
    assert calm / total >= 0.85, calm / total
    assert walking / total <= 0.10, walking / total


def test_walk_target_stays_in_bounds(durations):
    dur, _ = durations
    for _, _, a in simulate(make(9), dur, hours=30):
        if a.move_to_x is not None:
            assert 110 <= a.move_to_x <= 1800


def test_walk_faces_its_direction_and_turn_precedes_flip(durations):
    dur, _ = durations
    b = make(10)
    x = b.x
    log = simulate(b, dur, hours=40)
    facing = False
    for _, _, a in log:
        assert a.facing_left == facing
        if a.anim == "turn":
            facing = not facing
        if a.anim == "walk":
            assert (a.move_to_x < x) == a.facing_left, "yürüyüş yönü bakılan yönle aynı olmalı"
            x = a.move_to_x
    assert any(a.anim == "turn" for _, _, a in log)


def test_no_network_imports():
    banned = re.compile(r"^\s*(import|from)\s+(socket|urllib|http|requests|ssl)\b", re.M)
    src = Path(__file__).resolve().parent.parent / "app" / "aphrodite"
    for f in src.glob("*.py"):
        assert not banned.search(f.read_text(encoding="utf-8")), f.name


def test_manual_sleep_and_wake():
    b = make(11)
    b.next_action(0.0)
    b.set_manual_sleep(True)
    seen = [b.next_action(1.0).anim for _ in range(4)]
    assert "sleep" in seen and b.state == "sleep"
    b.user_idle(0.0)               # sistem "boşta değil" demesi elle uykuyu bozmaz
    assert b._user_idle
    b.set_manual_sleep(False)
    assert b.interrupt_pending
    assert b.next_action(2.0).anim == "sleep_to_loaf"
