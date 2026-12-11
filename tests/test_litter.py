import random

from aphrodite.brain import Brain
from aphrodite.needs import Needs
from aphrodite.props import HOODED_DX, LITTER_DX, Litter, litter_info, load_prop, refill_names
from aphrodite.sprites import load_library

A = "app/assets"


def _brain(kind, x=600, box=1000, toilet=0.9):
    lib = load_library(A)
    b = Brain(random.Random(3), Needs(energy=0.8, toilet=toilet, hunger=0.1, thirst=0.1, claws=0.0),
              bounds=(110, 1800), x=x, state="stand", available=set(lib))
    b.facing_left = False
    b.floor_y = 1000
    b.litter = Litter(x=box, type=kind, palette="gri")
    b.dwell_scale = 0.1
    return b


def _chain(b, until):
    acts, now = [], 0.0
    for _ in range(60):
        a = b.next_action(now)
        acts.append(a)
        now += a.duration_s or 1.0
        if a.anim == until:
            break
    return acts


def test_litter_info_and_model_roundtrip():
    info = litter_info(A)
    assert [t["id"] for t in info["types"]] == ["open", "hooded"] and info["default_palette"] == "gri"
    L = Litter(x=800, type="hooded", palette="nane", state="wobble")
    r = Litter.from_dict(L.to_dict(), 1, info)
    assert (r.x, r.type, r.palette, r.state) == (800, "hooded", "nane", "used")
    bad = Litter.from_dict({"type": "x", "palette": "y"}, 500, info)
    assert (bad.type, bad.palette, bad.x) == ("open", "gri", 500)


def test_litter_loader_uses_litter_defaults_and_state_ms():
    p = load_prop(A, "prop_litter_hooded", "yok", "gri")
    assert p and p.door == (5, 14) and len(p.states["wobble"]["back"].frames) == 4
    assert p.states["wobble"]["back"].ms == 160
    r = load_prop(A, "prop_refill_food", None)
    assert r and r.fill_at == 10 and r.target == (28, 45) and len(r.states["play"]["front"].frames) == 19
    assert set(refill_names(A)) == {"food", "water", "litter"}


def test_open_box_chain_marks_used_at_cover_and_resets_need():
    b = _brain("open")
    acts = _chain(b, "litter_out")
    names = [a.anim for a in acts]
    i = names.index("litter_in")
    assert names[i:i + 4] == ["litter_in", "litter_squat", "litter_cover", "litter_out"]
    assert b.litter.state == "used" and b.needs.toilet <= 0.05
    assert acts[i].facing_left is False
    walk = [a for a in acts if a.anim == "walk"][-1]
    assert walk.move_to_x == 1000 - LITTER_DX          # kabın solundan girer, sağa bakar


def test_open_box_from_right_side_faces_left():
    b = _brain("open", x=1500)
    acts = _chain(b, "litter_out")
    a_in = next(a for a in acts if a.anim == "litter_in")
    assert a_in.facing_left is True
    assert [a for a in acts if a.anim == "walk"][-1].move_to_x == 1000 + LITTER_DX


def test_hooded_chain_wobble_then_used_and_exit_opposite_way():
    b = _brain("hooded")
    acts = _chain(b, "litter_hooded_out")
    names = [a.anim for a in acts]
    i = names.index("litter_hooded_in")
    assert names[i:i + 3] == ["litter_hooded_in", "litter_hooded_wait", "litter_hooded_out"]
    assert acts[i].facing_left is False and acts[i + 2].facing_left is True      # ters yöne çıkar
    assert acts[i + 2].teleport_x == 1000 + 33                                    # sola bakan (aynalı) kare 0: ax + 33
    assert 2.0 <= acts[i + 1].duration_s <= 3.0
    assert [a for a in acts if a.anim == "walk"][-1].move_to_x == 1000 - HOODED_DX
    assert b.litter.state == "used" and b.needs.toilet <= 0.05


def test_used_box_is_not_used_again_until_cleaned():
    b = _brain("open")
    b.litter.state = "used"
    acts = _chain(b, "never")
    assert all(not a.anim.startswith("litter") for a in acts)
    b.litter.clean()
    b.interrupt_pending = True
    acts = _chain(b, "litter_out")
    assert any(a.anim == "litter_in" for a in acts)


def test_grab_in_squat_does_not_return_to_box():
    b = _brain("open")
    _chain(b, "litter_squat")
    b.on_grabbed()
    assert b.state == "stand" and not b._queue
