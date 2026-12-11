import random

import pytest

from aphrodite import states
from aphrodite.brain import Brain
from aphrodite.hunt import (CursorTracker, GIVEUP_PX, NEAR_PX, POUNCE_REACH, REARM_PX, is_caught, track_index,
                            track_step)
from aphrodite.needs import Needs, tick
from aphrodite.sprites import load_library

FLOOR = 1000


# --- imleç izleyici ---
def test_tracker_needs_still_time_and_arming():
    t = CursorTracker()
    t.update(0.0, (500, 900))
    t.update(3.0, (500, 900))
    assert not t.triggered(3.0, 400, FLOOR)            # silahlı değil: hiç oynamadı (eski/değişmez veri)
    t.update(4.0, (500 + REARM_PX + 5, 900))           # oynadı: silahlandı
    assert t.armed and not t.triggered(4.0, 400, FLOOR)  # ama henüz 2 sn durmadı
    t.update(5.9, (545, 900))
    assert not t.triggered(5.9, 400, FLOOR)
    t.update(6.1, (546, 900))                          # 4 px içinde: hareketsiz sayılır
    assert t.triggered(6.1, 400, FLOOR)
    t.consume()
    assert not t.triggered(6.1, 400, FLOOR)            # av bitti: imleç yeniden oynamadan yeni av yok
    t.update(7.0, (900, 900))
    t.update(10.0, (900, 900))
    assert t.armed and t.triggered(10.0, 800, FLOOR)


def test_tracker_distance_limit():
    t = CursorTracker()
    t.update(0.0, (0, 0))
    t.update(1.0, (1000, FLOOR - 45))
    t.update(4.0, (1000, FLOOR - 45))
    assert t.triggered(4.0, 1000 - NEAR_PX + 5, FLOOR)
    assert not t.triggered(4.0, 1000 - NEAR_PX - 20, FLOOR)


def test_is_caught_geometry():
    cx = 500
    assert is_caught((cx + 45, FLOOR - 20), cx, FLOOR, facing_left=False)
    assert not is_caught((cx + 5, FLOOR - 20), cx, FLOOR, False)       # pati ucunun arkasında
    assert not is_caught((cx + 120, FLOOR - 20), cx, FLOOR, False)     # yetişmez
    assert not is_caught((cx + 45, FLOOR - 300), cx, FLOOR, False)     # çok yüksekte
    assert is_caught((cx - 45, FLOOR - 20), cx, FLOOR, facing_left=True)
    assert not is_caught(None, cx, FLOOR, False)


# --- kafa takibi çizelgesi ---
def test_track_index_and_steps():
    kw = dict(levels=5, step=7, back=5)
    assert track_index(500, FLOOR, (900, FLOOR - 35), False, **kw) == 0       # önde, aynı yükseklik
    assert track_index(500, FLOOR, (900, FLOOR - 35), True, **kw) == 5        # sola bakıyor, imleç arkada
    assert track_index(500, FLOOR, (520, 0), False, **kw) == 4                # tam üstünde: en üst basamak
    assert track_index(500, FLOOR, None, False, **kw) == 0
    assert track_step(0, 3, 5) == 1 and track_step(3, 3, 5) == 3 and track_step(4, 2, 5) == 3
    # taraf değişimi: önce yüksekliği 0'a indir, sonra 0 ↔ 5
    i, seen = 3, [3]
    while i != 7:
        i = track_step(i, 7, 5)
        seen.append(i)
    assert seen == [3, 2, 1, 0, 5, 6, 7]


# --- beyin ---
def _brain(seed, energy=0.8, state="sit", full=True, x=800):
    b = Brain(random.Random(seed), Needs(energy=energy), bounds=(110, 1800), x=x, state=state,
              available=None if full else {"walk", "turn", "stand_idle", "sit_idle"})
    b.floor_y = FLOOR
    return b


def _point_at(b, pos, t0=0.0):
    b.on_cursor(t0, (10, 10))
    b.on_cursor(t0 + 1, pos)
    b.on_cursor(t0 + 3.5, pos)


def _run_actions(b, now=10.0, limit=40):
    out = []
    for _ in range(limit):
        a = b.next_action(now)
        out.append(a)
        if a.anim in ("pounce_caught", "pounce_missed"):
            break
    return out


def test_hunt_triggers_when_cursor_near_and_still():
    b = _brain(1)
    _point_at(b, (1000, FLOOR - 20))
    assert b.interrupt_pending
    names = [a.anim for a in _run_actions(b)]
    assert "stalk" in names and "crouch" in names and "pounce" in names
    assert names[-1] in ("pounce_caught", "pounce_missed")
    assert b.stats["hunts"] == 1 and b.needs.energy < 0.8


def test_no_hunt_when_tired_far_or_cursor_unchanged():
    b = _brain(2, energy=0.3)
    _point_at(b, (1000, FLOOR - 20))
    assert not b.interrupt_pending
    b = _brain(3)
    _point_at(b, (800 + NEAR_PX + 150, FLOOR - 20))
    assert not b.interrupt_pending
    b = _brain(4)
    for t in range(0, 30):                       # imleç hiç oynamıyor (eski veri): av yok
        b.on_cursor(float(t), (900, FLOOR - 20))
    assert not b.interrupt_pending


@pytest.mark.parametrize("state", ["sleep", "sleep_curl", "sleep_front"])
def test_never_hunts_while_asleep(state):
    b = _brain(5, state=state)
    _point_at(b, (900, FLOOR - 20))
    assert not b.interrupt_pending


def test_hunt_gives_up_when_cursor_leaves_and_never_jumps_states():
    b = _brain(6)
    _point_at(b, (1000, FLOOR - 20))
    prev_state = b.state
    first = b.next_action(10.0)                  # av başladı
    assert first.anim != "pounce"
    b.on_cursor(11.0, (1000, FLOOR - 20))
    b.on_cursor(12.0, (b.x + GIVEUP_PX + 400, FLOOR - 20))   # imleç uzaklaştı
    assert b.interrupt_pending
    for _ in range(12):
        a = b.next_action(13.0)
        assert a.anim != "pounce"
    assert b.stats["hunts"] == 0


def test_loaf_tracks_head_then_maybe_hunts():
    hunts = 0
    for seed in range(40):
        b = _brain(seed, energy=0.9, state="loaf")
        _point_at(b, (1000, FLOOR - 20))
        acts = [b.next_action(10.0) for _ in range(1)]
        assert acts[0].anim == "loaf_head_track"
        names = [a.anim for a in _run_actions(b, limit=60)]
        hunts += "pounce" in names
    assert 20 < hunts < 40                      # olasılık = enerji (~0,9)
    b = _brain(1, energy=0.35, state="loaf")
    _point_at(b, (1000, FLOOR - 20))
    assert b.next_action(10.0).anim == "loaf_head_track"
    assert not any(a.anim == "pounce" for a in _run_actions(b, limit=15))   # enerji < %40: avlanmaz, yalnız izler


def test_scripted_cursor_visits_keep_state_graph_valid():
    lib = load_library("app/assets")
    dur = {n: a.duration_ms / 1000 for n, a in lib.items()}
    b = Brain(random.Random(7), Needs(), bounds=(110, 1800), available=set(lib))
    b.floor_y = FLOOR
    now, prev, caught, anims = 0.0, None, 0, set()
    rng = random.Random(3)
    while now < 30 * 3600:
        # her ~5 dk'da bir imleç kedinin yakınına gelip durur, sonra uzaklaşır
        phase = now % 300
        if phase < 100:
            pos = (int(b.x + 200), FLOOR - 20) if phase > 20 else (rng.randint(0, 1900), rng.randint(0, FLOOR))
        else:
            pos = (50, 50)
        b.on_cursor(now, pos)
        was = b.state
        act = b.next_action(now)
        src, dst = states.transition_of(act.anim, was)
        if prev is not None:
            assert src == prev or src in states.GRAPH[prev], f"{prev} → {src} ({act.anim})"
        prev = dst
        anims.add(act.anim)
        d = act.duration_s if act.duration_s is not None else dur.get(act.anim, 3.0)
        b.needs = tick(b.needs, d, dst)
        now += d
    assert b.stats["hunts"] > 5 and b.stats["runs"] > 5
    assert {"stalk", "crouch", "pounce", "run", "walk_to_run", "run_to_walk", "loaf_head_track"} <= anims
    assert 0.0 <= b.needs.energy <= 1.0


def test_run_requires_energy_and_stays_in_bounds():
    b = Brain(random.Random(1), Needs(energy=0.3), bounds=(110, 1800), x=900, state="stand")
    b._next_run_at = 1.0
    assert not b._maybe_run(5.0)
    b = Brain(random.Random(1), Needs(energy=0.9), bounds=(110, 1800), x=900, state="stand")
    b._next_run_at = 1.0
    assert b._maybe_run(5.0)
    run = next(a for a in b._queue if a.anim == "run")
    assert 110 <= run.move_to_x <= 1800 and 2.0 <= run.duration_s <= 17.0


def test_brain_passive_during_hunt_and_run_only():
    b = _brain(1)
    assert not b.passive
    _point_at(b, (1000, FLOOR - 20))
    assert b.passive                      # av isteği bekliyor
    b2 = _brain(2, state="run")
    assert b2.passive
    assert not _brain(3, state="sit").passive


# --- regresyon: sonuç atılış BİTİNCE, imlecin o anki yerine göre (2026-12-11) ---
def _hunt_until_pounce(b, cursor):
    """Av başlatır, 'pounce' eylemi dönene kadar sürer; (pounce'tan sonraki ilk eylem için hazır) b'yi döner."""
    _point_at(b, cursor)
    now = 10.0
    for _ in range(80):
        a = b.next_action(now)
        if a.move_to_x is not None:
            b.x = a.move_to_x
        if a.anim == "pounce":
            return a
    raise AssertionError("pounce gelmedi")


def _land_and_finish(b, left, cursor_at_landing):
    d = -1 if left else 1
    b.x += d * 36                                   # atılış kare dx toplamı
    b.on_cursor(12.0, cursor_at_landing)
    return b.next_action(12.5).anim


@pytest.mark.parametrize("left", [False, True])
def test_cursor_on_paw_at_landing_is_caught_even_if_it_moved_during_leap(left):
    d = -1 if left else 1
    b = _brain(1, energy=0.95, state="stand", x=900)
    b.facing_left = left
    start = (900 + d * 200, FLOOR - 20)
    _hunt_until_pounce(b, start)
    landed = b.x + d * 36
    # imleç atılış sırasında ~12 px kaydı; pati ucu (+62) civarında
    assert _land_and_finish(b, left, (int(landed + d * 55), FLOOR - 18)) == "pounce_caught"
    assert b.stats["caught"] == 1 and b.stats["missed"] == 0


@pytest.mark.parametrize("left", [False, True])
def test_cursor_far_at_landing_is_missed(left):
    d = -1 if left else 1
    b = _brain(1, energy=0.95, state="stand", x=900)
    b.facing_left = left
    _hunt_until_pounce(b, (900 + d * 200, FLOOR - 20))
    assert _land_and_finish(b, left, (int(b.x + d * 36 + d * 150), FLOOR - 20)) == "pounce_missed"
    assert b.stats["missed"] == 1


def test_cursor_behind_cat_is_missed():
    b = _brain(1, energy=0.95, state="stand", x=900)
    _hunt_until_pounce(b, (1100, FLOOR - 20))
    assert _land_and_finish(b, False, (int(b.x + 36 - 40), FLOOR - 20)) == "pounce_missed"
