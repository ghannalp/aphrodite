import random
import re
from pathlib import Path

import pytest

from aphrodite import states
from aphrodite.brain import Brain
from aphrodite.needs import Needs, tick
from aphrodite.sprites import load_library

CALM = {"sleep", "sleep_curl", "sleep_side", "loaf", "sit"}
SLEEPERS = set(states.SLEEP_STATES)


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
        d = act.duration_s if act.duration_s is not None else durations.get(act.anim, 3.0)
        log.append((now, d, act))
        st = states.ANIM_STATES[act.anim][1]
        brain.needs = tick(brain.needs, d, st)
        now += d
    return log


def _placeholder_names() -> set[str]:
    import json
    from conftest import ASSETS
    return set(json.loads((ASSETS / "manifest.json").read_text())["animations"])


def make(seed=1, full=False, **kw):
    """full=False: yalnızca yer tutucu kütüphanedeki adlar; full=True: v2'deki tüm adlar (eksik ad yok)."""
    return Brain(random.Random(seed), Needs(), bounds=(110, 1800),
                 available=None if full else _placeholder_names(), **kw)


@pytest.mark.parametrize("full", [False, True])
def test_brain_never_jumps_without_transition(durations, full):
    dur, _ = durations
    log = simulate(make(2, full=full), dur, hours=40)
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


@pytest.mark.parametrize("full", [False, True])
def test_wake_chain_order(durations, full):
    dur, _ = durations
    names = [a.anim for _, _, a in simulate(make(4, full=full), dur, hours=30)]
    in_sleep = lambda n: states.ANIM_STATES[n][0] in SLEEPERS and states.ANIM_STATES[n][1] in SLEEPERS
    chains = 0
    for i, n in enumerate(names[:-1]):
        if in_sleep(n) and not in_sleep(names[i + 1]):
            assert states.ANIM_STATES[n][1] == "sleep", "uyanma her zaman `sleep` pozundan başlar"
            nxt = names[i + 1 : i + 6]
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
    for full in (False, True):
        total, periods = 0.0, []
        for _, d, a in simulate(make(7, full=full), dur, hours=40):
            if states.ANIM_STATES[a.anim][0] in SLEEPERS and states.ANIM_STATES[a.anim][1] in SLEEPERS:
                total += d
            elif total:
                periods.append(total)
                total = 0.0
        assert len(periods) >= 10
        # her uyku dönemi (pozlar ve geçişleri dahil) 4–20 dk; parçalara bölünse de uyanma araya girmez
        assert all(240 <= p <= 1200 + 120 for p in periods), (min(periods), max(periods))


@pytest.mark.parametrize("full", [False, True])
def test_calm_time_budget(durations, full):
    dur, _ = durations
    total = calm = walking = 0.0
    for _, d, act in simulate(make(8, full=full), dur, hours=8):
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


def test_watch_is_rare():
    for st, micros in states.MICRO.items():
        total = sum(w for _, w in micros)
        for n, w in micros:
            if n.endswith("_watch"):
                assert w / total <= 0.10, (st, n)
    # simülasyonda da seyrek
    dur = {}
    names = [a.anim for _, _, a in simulate(make(12, full=True), dur, hours=40)]
    watch = sum(n.endswith("_watch") for n in names)
    micro = sum(n in {m for ms in states.MICRO.values() for m, _ in ms} for n in names)
    assert 0 < watch / micro <= 0.10


def test_sleep_position_changes_stay_asleep():
    b = make(13, full=True)
    names, t = [], 0.0
    b.next_action(0.0)
    b.set_manual_sleep(True)
    while t < 3600 * 3:
        a = b.next_action(t)
        names.append(a.anim)
        t += a.duration_s if a.duration_s is not None else 4.0
        if a.anim == "sleep_to_loaf":
            break
    assert any(n in ("sleep_to_curl", "sleep_to_side") for n in names[:-1])
    assert all(n != "sleep_to_loaf" for n in names[:-1]), "poz değişimi uyanmayı tetiklememeli"
    # uyku süresince hep uyku pozlarında
    for n in names[names.index("loaf_to_sleep") + 1 : -1]:
        assert states.ANIM_STATES[n][0] in SLEEPERS


def test_missing_anims_are_never_used():
    only = _placeholder_names()
    names = {a.anim for _, _, a in simulate(make(14), {}, hours=30)}
    assert names <= only


def test_pose_change_needs_all_anims(durations):
    avail = _placeholder_names() | {"sleep_curl"}   # geçiş animasyonları yok: poz değişimi olmamalı
    b = Brain(random.Random(3), Needs(), bounds=(110, 1800), available=avail)
    names = {a.anim for _, _, a in simulate(b, {}, hours=30)}
    assert "sleep_curl" not in names and names <= avail
