import random

from aphrodite.needs import Needs, tick


def test_needs_energy_recovers_while_sleeping():
    n = Needs(energy=0.9)
    for _ in range(600):
        n = tick(n, 1.0, "sleep")
    assert n.energy < 0.9 - 0.3


def test_energy_drains_while_awake():
    n = Needs(energy=0.1)
    for _ in range(3600):
        n = tick(n, 1.0, "sit")
    assert n.energy > 0.1


def test_needs_stay_in_unit_range():
    rng = random.Random(1)
    n = Needs()
    acts = ["sleep", "walk", "sit", "loaf", "stand", "eat", "drink", "play", "pet"]
    for _ in range(10_000):
        n = tick(n, rng.uniform(0, 600), rng.choice(acts))
        for v in (n.energy, n.hunger, n.thirst, n.play, n.attention):
            assert 0.0 <= v <= 1.0
