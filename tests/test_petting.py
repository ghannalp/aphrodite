"""Step 10: sevme (kısa tıklama → sit_to_pet, pet_purr, pet_to_sit), uzatma, uyku/yeme/kum kuralları, head_rub."""
import random

from aphrodite import states
from aphrodite.brain import Brain, PET_MAX_S
from aphrodite.needs import Needs, tick


def _b(seed=1, state="sit", **kw):
    b = Brain(random.Random(seed), Needs(energy=0.8, hunger=0.1, thirst=0.1, toilet=0.1), bounds=(110, 1800), x=600, state=state, **kw)
    b.dwell_scale = 1.0
    if state in ("sit", "stand", "sleep"):
        b._pending_dwell = (state, 600.0)   # kararsız seçim yok: kedi bu pozda dinlenirken
    return b


def _run(b, t, n=12):
    out = []
    for _ in range(n):
        a = b.next_action(t)
        out.append(a.anim)
        t += (a.duration_s or 1.0)
    return out, t


def test_graph_wires_pet_state():
    assert states.path("sit", "pet") == ["sit_to_pet"] and states.path("pet", "sit") == ["pet_to_sit"]
    assert states.IDLE_ANIM["pet"] == "pet_purr" and states.ANIM_STATES["head_rub"] == ("sit", "sit")


def test_click_while_sitting_pets_then_returns_to_sit():
    b = _b()
    b.next_action(0.0)
    b.on_pet(1.0)
    acts, t = _run(b, 1.0, 8)
    assert acts[0] == "sit_to_pet" and "pet_purr" in acts
    i = acts.index("pet_to_sit")
    assert all(a == "pet_purr" for a in acts[1:i]) and b.state in ("sit", "pet", "stand", "walk", "loaf") and b._dwell_state != "pet"


def test_click_while_standing_goes_to_sit_first():
    b = _b(state="stand")
    b.next_action(0.0)
    b.on_pet(1.0)
    acts, _ = _run(b, 1.0, 4)
    assert acts[:2] == ["stand_to_sit", "sit_to_pet"]


def test_petting_duration_and_extension_with_cap():
    b = _b()
    b.next_action(0.0)
    b.on_pet(1.0)
    b.next_action(1.0)           # sit_to_pet
    b.next_action(2.0)           # pet_purr başlar, _dwell_end belli
    end0 = b._dwell_end
    assert 4.0 <= end0 - 2.0 <= 8.5
    b.on_pet(3.0)
    assert b._dwell_end > end0
    for i in range(40):
        b.on_pet(3.0 + i)
    assert b._dwell_end <= 1.0 + PET_MAX_S + 1e-6


def test_click_during_transition_extends_pending_dwell():
    b = _b()
    b.next_action(0.0)
    b.on_pet(1.0)
    b.next_action(1.0)           # sit_to_pet emit edildi, dwell henüz başlamadı
    d0 = b._pending_dwell[1]
    b.on_pet(1.5)
    assert b._pending_dwell[1] > d0


def test_sleeping_cat_wakes_slowly_instead_of_petting():
    b = _b(state="sleep")
    b.next_action(0.0)
    b.on_pet(1.0)
    acts, _ = _run(b, 1.0, 6)
    assert "sit_to_pet" not in acts and "loaf_stretch" in acts


def test_ignored_while_eating_or_in_litter():
    for st in ("eat", "drink", "litter", "run", "crouch"):
        b = _b(state=st)
        b.on_pet(1.0)
        assert not b._pet_request and not b.interrupt_pending, st


def test_grab_cancels_pet():
    b = _b()
    b.next_action(0.0)
    b.on_pet(1.0)
    b.on_grabbed()
    assert not b._pet_request and b.state == "sit"
    b.next_action(2.0)
    b.state = "pet"
    b.on_grabbed()
    assert b.state == "sit"


def test_pet_raises_mood():
    n = Needs(mood=0.5)
    assert tick(n, 10.0, "pet").mood > tick(n, 10.0, "sit").mood


def test_no_pet_when_animations_missing():
    b = _b(available={"sit_idle", "walk", "stand_idle"})
    b.on_pet(1.0)
    assert not b._pet_request


def test_head_rub_is_rare_and_only_when_cursor_rests_near_sitting_cat():
    b = _b()
    b.next_action(0.0)
    pos = (b.x + 60, b.floor_y - 20)
    rubs = 0
    t = 1.0
    for _ in range(3000):
        b.on_cursor(t, pos)
        if b._rub_request:
            rubs += 1
            b._rub_request = False
            b.interrupt_pending = False
        t += 1.0
    assert 0 < rubs < 40            # cooldown 3–7 dk: 50 dk'da en çok ~17 deneme
    b2 = _b()
    b2.next_action(0.0)
    for i in range(300):
        b2.on_cursor(1.0 + i, (b2.x + 600, b2.floor_y - 20))   # uzak imleç
    assert not b2._rub_request


def test_head_rub_plays_then_sit_resumes():
    b = _b()
    b.next_action(0.0)
    b._rub_request, b.interrupt_pending = True, True
    acts, _ = _run(b, 1.0, 4)
    assert acts[0] == "head_rub" and acts[1] == "sit_idle"
