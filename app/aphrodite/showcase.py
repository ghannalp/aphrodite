"""Vitrin modu: tepsiden "Show all animations" kedinin bütün animasyonlarını sırayla bir kez oynatır.

Beyin devre dışıdır (ihtiyaçlar donar, kap/kum/günlük etkisi yok); kedi olduğu yerde durur (yürüme yerinde sayar).
Animasyonlar gruplanmış sırayla oynar; bir animasyonun başladığı pozdan farklı pozdaysa araya durum grafındaki
geçişler girer. Tıklama ya da tepsi öğesi vitrini bitirir ve beyin kaldığı yerden devralır.
"""
from __future__ import annotations

import logging

from . import states
from .brain import Action

log = logging.getLogger(__name__)

HOLD_S = 3.0   # döngü animasyonlarının oynama süresi

# Gruplar (sıra): her grupta önce listedeki, sonra grubun kalanı; hiçbir gruba girmeyenler en sonda "other".
GROUPS: list[tuple[str, list[str]]] = [
    ("walking / running", ["stand_idle", "stand_blink", "stand_look_around", "stand_tail_swish", "stand_watch", "stand_to_walk",
                           "walk", "walk_sniff", "turn", "walk_to_run", "run", "run_hop", "run_to_walk"]),
    ("sitting", ["sit_idle", "sit_idle_b", "sit_blink", "sit_look_around", "sit_ear_twitch", "sit_tail_swish", "sit_watch",
                 "sit_wait_bowl", "sit_to_corner", "sit_corner", "corner_to_sit"]),
    ("lying / sleeping", ["sit_to_loaf", "loaf_idle", "loaf_idle_b", "loaf_blink", "loaf_look_around", "loaf_tail_swish", "loaf_watch",
                          "loaf_to_sleep", "sleep", "sleep_twitch", "sleep_sigh", "sleep_to_curl", "sleep_curl", "curl_to_sleep",
                          "sleep_to_side", "sleep_side", "side_to_sleep", "sleep_to_loaf"]),
    ("grooming", ["sit_lick", "sit_yawn", "loaf_lick", "loaf_stretch", "stand_stretch", "wall_scratch"]),
    ("front view", ["loaf_to_front", "loaf_front", "front_blink", "front_slow_blink", "front_to_knead", "knead", "knead_loop",
                    "knead_to_front", "front_to_sleep_front", "sleep_front", "sleep_front_to_front", "front_to_loaf"]),
    ("eating / litter", ["stand_to_eat", "eat", "eat_to_stand", "stand_to_drink", "drink", "drink_to_stand", "litter_in",
                         "litter_squat", "litter_cover", "litter_out", "litter_hooded_in", "litter_hooded_wait", "litter_hooded_out"]),
    ("hunting", ["stand_to_stalk", "stalk", "stalk_to_crouch", "crouch", "crouch_wiggle", "pounce", "pounce_missed", "pounce_caught",
                 "stalk_to_stand"]),
    ("petting", ["sit_to_pet", "pet_purr", "pet_to_sit", "head_rub"]),
]
OTHER = "other"


def build_order(names, playable=None) -> list[tuple[str, str]]:
    """[(grup, animasyon)]: `names` içindeki her animasyon (ve `playable` süzgecinden geçen) tam bir kez, grup sırasıyla."""
    have = [n for n in names if playable is None or playable(n)]
    seen: set[str] = set()
    out: list[tuple[str, str]] = []
    for group, listed in GROUPS:
        for n in listed:
            if n in have and n not in seen:
                seen.add(n)
                out.append((group, n))
    for n in have:
        if n not in seen:
            seen.add(n)
            out.append((OTHER, n))
    return out


class ShowcasePolicy:
    """Cat'in `policy`'si: sıradaki animasyonu (ve gereken geçişleri) verir. Beyne dokunmaz."""

    passive = False
    interrupt_pending = False

    def __init__(self, library, state: str = "stand", facing_left: bool = False, x: int = 0, floor_y: int = 1080,
                 on_name=None, on_finished=None, hold_s: float = HOLD_S) -> None:
        self.library = library
        self.cur = state              # son verilen eylemin bittiği durum
        self.facing_left = facing_left
        self.x, self.floor_y = x, floor_y
        self.on_name, self.on_finished = on_name, on_finished
        self.hold_s = hold_s
        self.order = build_order(list(library), self._playable)
        self.index = 0                # sıradaki hedef
        self.played: set[str] = set()   # oynanan (araya giren geçişler dahil)
        self.log: list[str] = []        # oynama sırası (test/teşhis)
        self.finished = False
        self._queue: list[str] = []

    def _playable(self, name: str) -> bool:
        a = self.library[name]
        return name in states.ANIM_STATES and getattr(a, "track", None) is None

    def _emit(self, name: str, group: str = "") -> Action:
        anim = self.library[name]
        self.played.add(name)
        self.log.append(name)
        self.cur = states.ANIM_STATES[name][1]
        if self.on_name is not None:
            self.on_name(name, group, len(self.played), len(self.order))
        return Action(name, self.hold_s if getattr(anim, "loop", False) else None, facing_left=self.facing_left)

    def next_action(self, now_s: float) -> Action:
        if self._queue:
            return self._emit(self._queue.pop(0))
        while self.index < len(self.order):
            group, name = self.order[self.index]
            self.index += 1
            if name in self.played:   # araya giren geçiş olarak zaten oynadı
                continue
            try:
                path = [n for n in states.path(self.cur, states.ANIM_STATES[name][0]) if n and n in self.library]
            except ValueError:
                log.warning("vitrin: %s için poz yolu yok, atlandı", name)
                continue
            self._queue = path
            self._queue.append(name)
            return self._emit(self._queue.pop(0), group)
        if not self.finished:
            self.finished = True
            if self.on_finished is not None:
                self.on_finished()
        return Action(states.IDLE_ANIM.get(self.cur, "stand_idle"), 1.0, facing_left=self.facing_left)


class Showcase:
    """Vitrini başlatır/bitirir: kedinin `policy`'sini değiştirir, yerinde sabitler, bitince beyni toparlar."""

    SAFE_START = ("stand", "sit", "loaf", "walk", "sit_corner", "loaf_front", "sleep", "sleep_curl", "sleep_side", "sleep_front",
                  "kneading", "run", "eat", "drink", "stalk", "crouch", "pounced")

    def __init__(self, cat, brain, on_name=None, on_change=None) -> None:
        self.cat, self.brain = cat, brain
        self.on_name, self.on_change = on_name, on_change
        self.active = False
        self.policy: ShowcasePolicy | None = None

    def start(self) -> bool:
        if self.active or self.brain.state.startswith("litter") or getattr(self.cat, "dragging", False):
            return False
        self.brain.on_grabbed()   # sıra, yemek/av planı, bekleyen kesinti iptal
        st = self.brain.state
        if st in ("crouch", "stalk", "pounced", "hunt"):
            st = self.brain.state = "stand"
        self.policy = ShowcasePolicy(self.cat.library, st, self.cat.facing_left, self.cat.x, self.brain.floor_y,
                                     on_name=self.on_name, on_finished=self._finished)
        self.cat.policy = self.policy
        self.cat.pinned = True
        self.active = True
        if self.on_change:
            self.on_change(True)
        self.brain.interrupt_pending = False
        return True

    def _finished(self) -> None:
        self.stop()

    def stop(self) -> None:
        if not self.active:
            return
        self.active = False
        pol = self.policy
        self.cat.pinned = False
        self.cat.policy = self.brain
        b = self.brain
        b.x = self.cat.x
        b.facing_left = self.cat.facing_left
        b.state = pol.cur if pol else "stand"
        b._queue.clear()
        if b.state in ("crouch", "stalk", "pounced"):   # bu pozlardan beyin devralamaz: önce durağan pozlara dön
            b._queue = b._transition_actions(b.state, "sit" if b.state in ("crouch", "pounced") else "stand")
        elif b.state.startswith("litter"):
            b._queue = b._transition_actions(b.state, "stand")
        else:
            b.interrupt_pending = True   # sürüyen döngü biter, beyin taze karar verir
        if self.on_change:
            self.on_change(False)
