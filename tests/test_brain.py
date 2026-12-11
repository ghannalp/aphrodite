import random
import re
from pathlib import Path

import pytest

from aphrodite import states
from aphrodite.brain import Brain
from aphrodite.needs import Needs, tick
from aphrodite.sprites import load_library

CALM = {"sleep", "sleep_curl", "sleep_side", "sleep_front", "loaf", "loaf_front", "sit", "sit_corner"}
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
        prev = brain.state
        act = brain.next_action(now)
        act.sd = states.transition_of(act.anim, prev)   # (başladığı, bittiği durum)
        d = act.duration_s if act.duration_s is not None else durations.get(act.anim, 3.0)
        log.append((now, d, act))
        brain.needs = tick(brain.needs, d, act.sd[1])
        now += d
    return log


V1_NAMES = {"walk", "turn", "stand_idle", "sit_idle", "loaf_idle", "sleep", "stand_blink", "sit_blink", "loaf_blink",
            "stand_to_sit", "sit_to_stand", "sit_to_loaf", "loaf_to_sit", "loaf_to_sleep", "sleep_to_loaf",
            "loaf_stretch", "sit_yawn", "stand_stretch", "sit_lick", "loaf_lick"}


def _placeholder_names() -> set[str]:
    """Sürüm 1 sözleşmesinin 20 adı (yer tutucu kütüphane): eksik adlarla çalışma sınaması için."""
    return set(V1_NAMES)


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
        src, dst = act.sd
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
    acts = [a for _, _, a in simulate(make(4, full=full), dur, hours=30)]
    names = [a.anim for a in acts]
    in_sleep = lambda a: a.sd[0] in SLEEPERS and a.sd[1] in SLEEPERS
    chains = 0
    for i, a in enumerate(acts[:-1]):
        if in_sleep(a) and not in_sleep(acts[i + 1]):
            # uyku pozundan loaf'a dönüş yolu, sonra sabit zincir
            back = [n for n in states.path(a.sd[1], "loaf") if n]
            nxt = names[i + 1 : i + 1 + len(back) + 4]
            assert nxt[: len(back)] == back and back[-1] in ("sleep_to_loaf", "front_to_loaf")
            rest = nxt[len(back):]
            assert rest[0] == "loaf_stretch"
            rest = rest[1:]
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
            if a.sd[0] in SLEEPERS and a.sd[1] in SLEEPERS:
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
        src, dst = act.sd
        total += d
        if src in CALM and dst in CALM:
            calm += d
        if src == "walk" or dst == "walk":
            walking += d
    # KARARLAR 2026-12-11: dinlenme (uyku, loaf, oturma, bakım, gerinme) ≈ %70; hareketli anlar geri kalan
    assert 0.62 <= calm / total <= 0.85, calm / total
    assert walking / total <= 0.25, walking / total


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


def test_sleep_position_changes_stay_asleep(monkeypatch):
    import aphrodite.brain as brain_mod
    monkeypatch.setattr(brain_mod, "FRONT_SLEEP_CHANCE", 0.0)   # yandan uyku (poz değişimi yandan pozlarda)
    b = make(13, full=True)
    names, sds, t = [], [], 0.0
    b.next_action(0.0)
    b.set_manual_sleep(True)
    while t < 3600 * 3:
        prev = b.state
        a = b.next_action(t)
        names.append(a.anim)
        sds.append(states.transition_of(a.anim, prev))
        t += a.duration_s if a.duration_s is not None else 4.0
        if a.anim == "sleep_to_loaf":
            break
    assert any(n in ("sleep_to_curl", "sleep_to_side") for n in names[:-1])
    assert all(n != "sleep_to_loaf" for n in names[:-1]), "poz değişimi uyanmayı tetiklememeli"
    # uyku süresince hep uyku pozlarında
    for sd in sds[names.index("loaf_to_sleep") + 1 : -1]:
        assert sd[0] in SLEEPERS


def test_subgraph_of_available_names_is_connected():
    """Yalnızca mevcut adlarla kurulan alt graf: döngüsü olan her durum diğerlerinden geçişlerle erişilebilir."""
    avail = _placeholder_names()
    nodes = [s for s in states.STATES if states.IDLE_ANIM[s] in avail]
    edges = {s: [d for d, n in states.GRAPH[s].items() if d in nodes and (not n or n in avail or n == "stand_to_walk")] for s in nodes}
    for a in nodes:
        seen, todo = {a}, [a]
        while todo:
            for d in edges[todo.pop()]:
                if d not in seen:
                    seen.add(d)
                    todo.append(d)
        assert seen == set(nodes), (a, set(nodes) - seen)


def test_missing_anims_are_never_used():
    only = _placeholder_names()
    names = {a.anim for _, _, a in simulate(make(14), {}, hours=30)}
    assert names <= only


def test_pose_change_needs_all_anims(durations):
    avail = _placeholder_names() | {"sleep_curl"}   # geçiş animasyonları yok: poz değişimi olmamalı
    b = Brain(random.Random(3), Needs(), bounds=(110, 1800), available=avail)
    names = {a.anim for _, _, a in simulate(b, {}, hours=30)}
    assert "sleep_curl" not in names and names <= avail


def test_facing_random_for_idle_states(durations):
    """Oturma/yatma yönü, ondan önceki yürüyüşün yönüyle bağlı değil: yaklaşık yarısında ters yöne döner."""
    dur, _ = durations
    acts = [a for _, _, a in simulate(make(15, full=True), dur, hours=200)]
    last_walk, same, diff = None, 0, 0
    lefts = []
    for a in acts:
        if a.anim == "walk":
            last_walk = a.facing_left
        elif a.anim == "stand_to_sit" and last_walk is not None:
            same += a.facing_left == last_walk
            diff += a.facing_left != last_walk
            lefts.append(a.facing_left)
            last_walk = None
    assert same + diff >= 30
    assert 0.25 < diff / (same + diff) < 0.75
    assert 0.25 < sum(lefts) / len(lefts) < 0.75


def test_corner_only_at_edges(durations):
    dur, _ = durations
    b = make(16, full=True)
    lo, hi = b.bounds
    log = simulate(b, dur, hours=200)
    x = None
    seen = 0
    for _, _, a in log:
        if a.anim == "walk":
            x = a.move_to_x
        if a.anim == "sit_to_corner":
            seen += 1
            assert x is not None and (x - lo <= 4 or hi - x <= 4), x
            # sırt kenara: sol kenarda sağa, sağ kenarda sola bakar
            assert a.facing_left == (hi - x <= 4)
    assert seen >= 3


def test_front_views_reachable_and_wake_from_sleep_front(durations):
    dur, _ = durations
    names = [a.anim for _, _, a in simulate(make(17, full=True), dur, hours=100)]
    for n in ("loaf_to_front", "knead", "front_to_sleep_front", "sleep_front_to_front", "sit_to_corner"):
        assert n in names, n


def _demo_brain(seed=1, **kw):
    from aphrodite.needs import Needs
    b = Brain(random.Random(seed), Needs(energy=0.8, claws=0.0), state="loaf", **kw)
    b.dwell_scale = 0.1
    return b


def test_leaves_loaf_within_demo_actions():
    """Demo hatası: loaf'ta ~20 eylem boyunca takılıyordu. Kısa bekleme ile birkaç eylemde başka duruma geçmeli."""
    for seed in range(20):
        b = _demo_brain(seed)
        now, left = 0.0, False
        for _ in range(60):
            a = b.next_action(now)
            now += a.duration_s if a.duration_s is not None else 4.0
            if b.state != "loaf":
                left = True
                break
        assert left, seed


def test_claws_urgent_triggers_wall_scratch_and_resets():
    from aphrodite.needs import Needs
    b = Brain(random.Random(3), Needs(energy=0.9, claws=0.7), state="stand")
    now, seen = 0.0, False
    for _ in range(40):
        a = b.next_action(now)
        now += a.duration_s if a.duration_s is not None else 3.0
        if a.anim == "wall_scratch":
            seen = True
            break
    assert seen and b.needs.claws == 0.0
