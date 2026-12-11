"""Vitrin modu: sıra (gruplar, hepsi bir kez), durdurma (beyin devralır), ihtiyaçlar donar, yerinde sabit."""
import json
import random
from types import SimpleNamespace

from aphrodite import states
from aphrodite.brain import Brain
from aphrodite.needs import Needs
from aphrodite.showcase import GROUPS, OTHER, HOLD_S, Showcase, ShowcasePolicy, build_order


def _lib(assets_dir):
    names = json.loads((assets_dir / "manifest.json").read_text())["animations"]
    return {n: SimpleNamespace(loop=n in states.IDLE_ANIM.values() or n in ("walk", "run"), track=None) for n in names}


def test_order_covers_every_animation_once_in_group_order(assets_dir):
    lib = _lib(assets_dir)
    order = build_order(list(lib))
    names = [n for _, n in order]
    assert sorted(names) == sorted(lib) and len(names) == len(set(names))
    groups = [g for g, _ in order]
    seq = [g for g, _ in GROUPS] + [OTHER]
    assert groups == sorted(groups, key=seq.index)           # gruplar sırayla, iç içe geçmez
    assert [g for g, _ in order if g == "walking / running"][0] == "walking / running" and order[0][1] in GROUPS[0][1]
    assert ("petting", "pet_purr") in order and ("hunting", "pounce") in order


def test_tracked_and_unknown_animations_are_skipped():
    lib = {"sit_idle": SimpleNamespace(loop=True, track=None), "loaf_head_track": SimpleNamespace(loop=False, track=object()),
           "nonsense": SimpleNamespace(loop=False, track=None)}
    assert [n for _, n in build_order(list(lib), lambda n: n in states.ANIM_STATES and lib[n].track is None)] == ["sit_idle"]


def test_policy_plays_everything_once_with_valid_poses_and_finishes(assets_dir):
    lib = _lib(assets_dir)
    done, seen = [], []
    pol = ShowcasePolicy(lib, "stand", on_name=lambda *a: seen.append(a), on_finished=lambda: done.append(1))
    prev = "stand"
    for _ in range(400):
        a = pol.next_action(0.0)
        if pol.finished:
            break
        start, end = states.ANIM_STATES[a.anim]
        assert not [n for n in states.path(prev, start) if n], f"{a.anim}: {prev} → {start}"   # önceki pozdan (animasyonsuz geçişle) başlar
        prev = end
        assert a.move_to_x is None                              # yerinde (yürüme de)
        assert (a.duration_s == HOLD_S) == lib[a.anim].loop
    assert pol.finished and done == [1]
    assert {n for _, n in pol.order} <= set(pol.log)           # liste sırası: hepsi en az bir kez (araya girenler tekrar)
    assert len(pol.log) < 400


class _Cat:
    def __init__(self, brain, library):
        self.policy, self.pinned, self.x, self.facing_left, self.dragging = brain, False, 600, False, False
        self.library = library


def test_start_pins_cat_swaps_policy_and_never_touches_needs(assets_dir):
    b = Brain(random.Random(1), Needs(energy=0.6, hunger=0.3), bounds=(110, 1800), x=600)
    cat = _Cat(b, _lib(assets_dir))
    before = vars(b.needs).copy() if hasattr(b.needs, "__dict__") else b.needs
    sc = Showcase(cat, b)
    assert sc.start() and sc.active and cat.pinned and cat.policy is sc.policy and cat.policy is not b
    for _ in range(30):
        cat.policy.next_action(0.0)
    assert (vars(b.needs) if hasattr(b.needs, "__dict__") else b.needs) == before
    assert cat.x == 600 and not sc.start()                   # çift başlatma yok


def test_stop_returns_to_brain_in_matching_pose(assets_dir):
    b = Brain(random.Random(2), Needs(), bounds=(110, 1800), x=600)
    cat = _Cat(b, _lib(assets_dir))
    changes = []
    sc = Showcase(cat, b, on_change=changes.append)
    sc.start()
    for _ in range(12):
        a = cat.policy.next_action(0.0)
    end = states.ANIM_STATES[a.anim][1]
    sc.stop()
    assert not sc.active and not cat.pinned and cat.policy is b and changes == [True, False]
    assert b.state == end and b.x == cat.x
    nxt = b.next_action(0.0)                                  # beyin devralır
    assert states.ANIM_STATES[nxt.anim][0] == end or nxt.anim in states.IDLE_ANIM.values()
    sc.stop()   # ikinci stop zararsız


def test_stop_from_hunt_pose_queues_a_way_out(assets_dir):
    b = Brain(random.Random(3), Needs(), bounds=(110, 1800), x=600)
    cat = _Cat(b, _lib(assets_dir))
    sc = Showcase(cat, b)
    sc.start()
    while sc.policy.cur != "crouch":
        cat.policy.next_action(0.0)
    sc.stop()
    assert b.state == "crouch" and [a.anim for a in b._queue] == ["pounce", "pounce_missed"]
