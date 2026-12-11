import random

from aphrodite import needs as N
from aphrodite.needs import Needs, bump_mood, catch_up, level, most_urgent, tick


def test_energy_recovers_while_sleeping():
    n = Needs(energy=0.1)
    for _ in range(600):
        n = tick(n, 1.0, "sleep")
    assert n.energy > 0.1 + 0.3


def test_energy_drains_while_awake():
    n = Needs(energy=0.9)
    for _ in range(3600):
        n = tick(n, 1.0, "sit")
    assert n.energy < 0.9


def test_levels():
    assert [level(v) for v in (0.0, 0.34, 0.35, 0.6, 0.85, 0.95)] == [0, 0, 1, 2, 3, 3]


def test_needs_stay_in_range_and_never_exceed_urgent_cap():
    rng = random.Random(1)
    n = Needs()
    acts = ["sleep", "walk", "sit", "loaf", "stand", "eat", "drink", "run", "pet", "litter"]
    for _ in range(10_000):
        n = tick(n, rng.uniform(0, 600), rng.choice(acts))
        for v in (n.energy, n.hunger, n.thirst, n.toilet, n.mood):
            assert 0.0 <= v <= 1.0
        for v in (n.hunger, n.thirst, n.toilet):
            assert v <= N.NEED_CAP     # asla "acilden" kötü olmaz


def test_mood_falls_slowly_but_has_a_floor_and_rises_with_play_and_petting():
    n = Needs(mood=0.6)
    for _ in range(100):
        n = tick(n, 3600.0, "sit")
    assert n.mood == N.MOOD_FLOOR
    assert tick(Needs(mood=0.5), 60, "pet").mood > 0.5
    assert tick(Needs(mood=0.5), 60, "run").mood > 0.5
    assert bump_mood(Needs(mood=0.95), 0.2).mood == 1.0


def test_catch_up_applies_elapsed_time_and_caps_at_urgent():
    n = catch_up(Needs(hunger=0.0, thirst=0.0, toilet=0.0, energy=0.2, mood=0.6), 3 * 3600)
    assert n.thirst > 0.4 and n.hunger > 0.25 and n.toilet > 0.3
    assert n.energy > 0.2                                  # kapalıyken dinlenmiş
    assert 0.25 <= n.mood < 0.6
    long = catch_up(Needs(), 10 * 365 * 24 * 3600)         # yıllarca kapalı: hasta olmaz
    assert long.hunger <= N.NEED_CAP and long.thirst <= N.NEED_CAP and long.toilet <= N.NEED_CAP
    assert long.mood >= N.MOOD_FLOOR
    assert catch_up(Needs(), -50) == Needs()               # saat geriye alınmış: değişmez


def test_most_urgent_priority_and_feature_flags():
    on = {"bowls": True, "litter": True}
    both = Needs(toilet=0.9, thirst=0.9, hunger=0.9, energy=0.5)
    assert most_urgent(both, on) == "toilet"
    assert most_urgent(Needs(thirst=0.9, hunger=0.9, energy=0.5), on) == "water"
    assert most_urgent(Needs(hunger=0.7, energy=0.5), on) == "food"
    assert most_urgent(Needs(hunger=0.5, energy=0.5), on) is None        # yalnız hafif: harekete geçmez
    assert most_urgent(Needs(toilet=0.9, energy=0.05), on) == "sleep"    # enerji < %10: uyku hepsinden önce
    # varsayılan: kum kabı da açık (tuvalet en önde); litter kapalıysa tuvalet etkilemez
    assert most_urgent(both) == "toilet"
    assert most_urgent(both, {"bowls": True}) == "water"
    assert most_urgent(both, {}) is None
    assert most_urgent(Needs(energy=0.05)) == "sleep"


def test_claws_rise_and_priority():
    from aphrodite.needs import Needs, tick, most_urgent, level, reset_claws
    n = Needs(claws=0.0, energy=0.9)
    for _ in range(6 * 3600 // 60):
        n = tick(n, 60, "stand")
        n.energy = 0.9
    assert level(n.claws) >= 2 and most_urgent(n, {"claws": True}) == "claws"
    assert most_urgent(reset_claws(n), {"claws": True}) is None
    assert most_urgent(Needs(energy=0.05, claws=0.9)) == "sleep"           # uyku tırnaktan önce
    assert most_urgent(Needs(toilet=0.9, claws=0.9), {"litter": True, "claws": True}) == "toilet"
    capped = tick(Needs(claws=0.94), 10**6, "stand")
    assert capped.claws <= 0.95
