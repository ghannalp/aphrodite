"""Davranış beyni: ihtiyaç + kişilik + rastgelelik → sıradaki eylem. Ani atlama yok: araya geçiş animasyonu girer."""
from __future__ import annotations

import random
from dataclasses import dataclass

from . import states
from .needs import Needs

# --- süreler (saniye) ---
SLEEP_S = (240.0, 1200.0)   # 4–20 dk
LOAF_S = (60.0, 360.0)      # 1–6 dk
SIT_S = (30.0, 240.0)       # 30 sn–4 dk
STAND_S = (8.0, 30.0)
WALK_S = (3.0, 15.0)
IDLE_SEGMENT_S = (5.0, 15.0)   # döngü parçaları; arada mikro hareket ve kesintiye bakma fırsatı
USER_IDLE_SLEEP_AFTER_S = 600.0
WALK_SPEED_PX_S = 36.0         # yer tutucu: 3 px / 80 ms. Gerçek hız kareden (dx) gelir.
MICRO_CHANCE = 0.85
LICK_AFTER_STRETCH = 0.5

DWELL_RANGE = {"sleep": SLEEP_S, "loaf": LOAF_S, "sit": SIT_S, "stand": STAND_S}


@dataclass
class Action:
    anim: str                      # kütüphanedeki animasyon adı
    duration_s: float | None       # döngüler için süre; tek seferlik animasyonda None
    move_to_x: int | None = None   # yürüyüşte hedef (zemin noktası x'i)
    facing_left: bool = False      # bu eylem sırasında kedinin baktığı yön


class Brain:
    def __init__(self, rng: random.Random, needs: Needs, bounds: tuple[int, int] = (110, 1800),
                 x: int | None = None, state: str = "sit") -> None:
        self.rng = rng
        self.needs = needs
        self.bounds = bounds        # zemin noktasının gidebileceği [sol, sağ]
        self.x = x if x is not None else (bounds[0] + bounds[1]) // 2
        self.state = state          # son verilen eylemin bittiği durum
        self.facing_left = False
        self.interrupt_pending = False   # True ise döngü eylemi erken bitirilip next_action çağrılmalı
        self._queue: list[Action] = []
        self._pending_dwell: tuple[str, float] | None = None
        self._dwell_state: str | None = None
        self._dwell_end = 0.0
        self._micro_next = False
        self._user_idle = False
        self._sys_idle = False
        self._manual = False
        self._sleep_for_idle = False

    # --- dış olaylar ---
    def user_idle(self, seconds: float) -> None:
        self._sys_idle = seconds >= USER_IDLE_SLEEP_AFTER_S
        self._update_idle()

    def user_returned(self) -> None:
        self._sys_idle = False
        self._update_idle()

    def set_manual_sleep(self, on: bool) -> None:
        """Tepsi menüsünden Uyut/Uyandır."""
        self._manual = on
        self._update_idle()

    def _update_idle(self) -> None:
        idle = self._sys_idle or self._manual
        if idle and not self._user_idle:
            self._user_idle = True
            self.interrupt_pending = True
        elif not idle and self._user_idle:
            self._user_idle = False
            if self.state == "sleep" and self._sleep_for_idle:
                self.interrupt_pending = True

    # --- ana giriş ---
    def next_action(self, now_s: float) -> Action:
        if self.interrupt_pending:
            self.interrupt_pending = False
            self._on_interrupt()
        while True:
            if self._queue:
                return self._emit(self._queue.pop(0))
            if self._pending_dwell is not None:
                st, dur = self._pending_dwell
                self._pending_dwell = None
                self._dwell_state, self._dwell_end, self._micro_next = st, now_s + dur, False
                if st == "sleep":
                    self._dwell_state = None
                    return self._emit(Action("sleep", dur, facing_left=self.facing_left))
            if self._dwell_state is not None and now_s < self._dwell_end:
                return self._emit(self._dwell_segment(now_s))
            self._dwell_state = None
            self._choose(now_s)

    # --- iç işler ---
    def _emit(self, act: Action) -> Action:
        act.facing_left = self.facing_left
        if act.anim == "turn":
            self.facing_left = not self.facing_left   # dönüş bittiğinde yön değişmiş olur
        src_dst = states.ANIM_STATES[act.anim]
        self.state = src_dst[1]
        if act.move_to_x is not None:
            self.x = act.move_to_x
        return act

    def _on_interrupt(self) -> None:
        self._queue.clear()
        self._pending_dwell = None
        self._dwell_state = None
        if self._user_idle:
            self._plan_sleep(for_idle=True)
        elif self.state == "sleep":
            self._plan_wake()

    def _dwell_segment(self, now_s: float) -> Action:
        st = self._dwell_state
        assert st is not None
        remaining = self._dwell_end - now_s
        micros = states.MICRO[st]
        if self._micro_next and micros and self.rng.random() < MICRO_CHANCE:
            self._micro_next = False
            names, weights = zip(*micros)
            return Action(self.rng.choices(names, weights)[0], None, facing_left=self.facing_left)
        self._micro_next = True
        seg = min(remaining, self.rng.uniform(*IDLE_SEGMENT_S))
        return Action(states.IDLE_ANIM[st], max(seg, 1.0), facing_left=self.facing_left)

    def _transition_actions(self, src: str, dst: str) -> list[Action]:
        return [Action(n, None, facing_left=self.facing_left) for n in states.path(src, dst) if n]

    def _plan_sleep(self, for_idle: bool) -> None:
        self._sleep_for_idle = for_idle
        self._queue = self._transition_actions(self.state, "sleep")
        self._pending_dwell = ("sleep", self.rng.uniform(*SLEEP_S))

    def _plan_wake(self) -> None:
        """Uyanma zinciri (sabit sıra): sleep_to_loaf → loaf_stretch → (loaf_lick %50) → loaf_to_sit → sit_yawn."""
        chain = ["sleep_to_loaf", "loaf_stretch"]
        if self.rng.random() < LICK_AFTER_STRETCH:
            chain.append("loaf_lick")
        chain += ["loaf_to_sit", "sit_yawn"]
        self._queue = [Action(n, None, facing_left=self.facing_left) for n in chain]
        self._pending_dwell = ("sit", self.rng.uniform(*SIT_S))
        self._sleep_for_idle = False

    def _scores(self) -> dict[str, float]:
        n = self.needs
        s = {
            "sit": 3.0,
            "loaf": 2.4,
            "sleep": 0.3 + 6.0 * n.energy ** 2,
            "stand": 0.15 + 0.3 * n.play + 0.2 * n.attention,
            "walk": 0.12 + 0.5 * n.play + 0.2 * n.hunger + 0.2 * n.thirst,
        }
        s.pop(self.state, None)
        if self.state == "walk":
            s.pop("walk", None)
        return {k: v * self.rng.uniform(0.7, 1.3) for k, v in s.items()}

    def _choose(self, now_s: float) -> None:
        if self.state == "sleep":
            if self._user_idle:           # kullanıcı hâlâ yok: uyku sürer, uyanma zinciri yok
                self._plan_sleep(for_idle=True)
            else:
                self._plan_wake()
            return
        scores = self._scores()
        # puanlar ağırlık: en yüksek puan her zaman kazanmaz, aksi hâlde nadir davranışlar hiç görülmezdi
        target = self.rng.choices(list(scores), weights=list(scores.values()))[0]
        if target == "sleep":
            self._plan_sleep(for_idle=False)
        elif target == "walk":
            self._plan_walk()
        else:
            self._queue = self._transition_actions(self.state, target)
            self._pending_dwell = (target, self.rng.uniform(*DWELL_RANGE[target]))

    def _plan_walk(self) -> None:
        lo, hi = self.bounds
        dur = self.rng.uniform(*WALK_S)
        dist = int(dur * WALK_SPEED_PX_S)
        go_left = self.rng.random() < 0.5
        if self.x - dist < lo:
            go_left = False
        if self.x + dist > hi:
            go_left = True if self.x - dist >= lo else (self.x - lo) > (hi - self.x)
        target = max(lo, min(hi, self.x + (-dist if go_left else dist)))
        if abs(target - self.x) < 24:      # kenara dayanmış: öbür yöne
            go_left = not go_left
            target = max(lo, min(hi, self.x + (-dist if go_left else dist)))
        queue = self._transition_actions(self.state, "walk")
        if go_left != self.facing_left:
            queue.append(Action("turn", None, facing_left=self.facing_left))
        queue.append(Action("walk", dur, target, go_left))
        self._queue = queue
        self._pending_dwell = None
