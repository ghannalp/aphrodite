"""Davranış beyni: ihtiyaç + kişilik + rastgelelik → sıradaki eylem. Ani atlama yok: araya geçiş animasyonu girer."""
from __future__ import annotations

import random
from dataclasses import dataclass, replace

from . import states
from .props import HOODED_OUT_DX
from .hunt import (CursorTracker, GIVEUP_PX, HUNT_MIN_ENERGY, POUNCE_REACH, BODY_HEIGHT_PX, dist, is_caught)
from .needs import DRINK_FALL, EAT_FALL, FEATURES, Needs, bump_mood, drain_energy, level, most_urgent, reset_claws

# --- süreler (saniye) ---
SLEEP_S = (240.0, 1200.0)   # 4–20 dk
LOAF_S = (60.0, 360.0)      # 1–6 dk
SIT_S = (30.0, 240.0)       # 30 sn–4 dk
STAND_S = (20.0, 90.0)
WALK_S = (10.0, 40.0)
IDLE_SEGMENT_S = (5.0, 15.0)   # döngü parçaları; arada mikro hareket ve kesintiye bakma fırsatı
USER_IDLE_SLEEP_AFTER_S = 600.0
WALK_SPEED_PX_S = 22.0         # planlama için ortalama (walk 24 px/sn, walk_sniff 20); gerçek hız kareden (dx) gelir.
POSE_CHANGE_EVERY_S = (180.0, 600.0)   # uykuda 3–10 dk'da bir poz değişimi (olasılıklı)
POSE_CHANGE_CHANCE = 0.7
SLEEP_SEGMENT_S = (30.0, 90.0)         # uyku döngüsü dilimleri (arada mikro: seğirme, iç çekiş)
LICK_AFTER_STRETCH = 0.5

CORNER_S = (60.0, 300.0)
KNEAD_S = (15.0, 90.0)
DWELL_RANGE = {"sleep": SLEEP_S, "loaf": LOAF_S, "sit": SIT_S, "stand": STAND_S, "loaf_front": LOAF_S,
               "sit_corner": CORNER_S, "kneading": KNEAD_S}
EDGE_PX = 4                 # köşe oturuşu yalnızca kenara bu kadar yakınken
TURN_BEFORE_IDLE = 0.5      # boşta duruma geçmeden önce yön değiştirme olasılığı
FRONT_SLEEP_CHANCE = 0.3    # uykuya önden (sleep_front) dalma olasılığı
# --- av ve koşu ---
HUNT_APPROACH_PX = 70        # çömelmeden önce sinsice yürüyeceği mesafe (POUNCE_REACH'in ötesi)
STALK_SEG_PX = 16            # sinsi yürüyüşte her parçada gidilen mesafe (sonra imleç yeniden okunur)
STALK_MAX_SEGMENTS = 80
CROUCH_S = (1.0, 1.6)
WIGGLE_CHANCE = 0.7
HUNT_COST = (0.05, 0.06)     # her av enerji harcar; sabit bekleme yok
HUNT_MOOD_CAUGHT, HUNT_MOOD_MISSED = 0.08, 0.03
LOAF_TRACK_S = (3.0, 6.0)
RUN_EVERY_S = (1800.0, 3600.0)   # uyanıkken saatte 1–2 koşu
RUN_S = (5.0, 15.0)
RUN_SPEED_PX_S = 60.0
RUN_PRE_PX_FROM_REST = 59   # stand_to_walk (12) + walk_to_run (47): geçişlerin kat ettiği yol
RUN_PRE_PX_FROM_WALK = 47
RUN_STOP_PX = 52            # run_to_walk'un kat ettiği yol: koşu hedefi bu kadar önce biter
RUN_NEED_AT = 0.40          # kap doldurulunca bu açlık/susuzlukta koşarak gelir (kullanıcı kararı)
RUN_FULL_BOWL_AT = 0.80     # dolu kaba kendiliğinden giderken bu açlık/susuzlukta koşar, altında yürür
RUN_MIN_PX = 60             # en az ~1 sn gerçek koşu; kısa mesafede yürünür
RUN_MIN_ENERGY = 0.6
RUN_COST, RUN_MOOD = 0.04, 0.05
RUN_PRETEND_CHANCE = 0.5     # koşunun ardından hayalî fareye atılma
BRISK_CHANCE = 0.12          # yürüyüşe küçük bir hızlanma (kısa koşu) katma
SCORE_SIT, SCORE_LOAF = 1.0, 0.8   # dinlenme ~%70 hedefi (KARARLAR 2026-12-11)
IDLE_TARGETS = ("sit", "loaf", "loaf_front", "sleep", "stand")
SATED = 0.10                 # yerken/içerken bu seviyeye inince doyar
MEAL_CHUNK_S = 6.0           # yeme/içme döngüsü bu uzunlukta parçalarla oynar (kap yavaş yavaş boşalır)
WAIT_ROUNDS = 3              # boş kabın başında bekleme turu; sonra vazgeçer
HOODED_WAIT_S = (2.0, 3.0)   # kapaklı kap: kedi içeride, kap bu kadar sallanır
SQUAT_S = (2.4, 4.8)         # çömelme döngüsü 2,4 sn: bir ya da iki tur
LITTER_RELIEF = 0.05         # kullanım sonrası tuvalet ihtiyacı
GIVEUP_S = (900.0, 1500.0)   # vazgeçince bu kadar süre kaba gitmez (kullanıcı doldurursa hemen gider)
PET_S = (4.0, 8.0)           # sevilme süresi (sit_to_pet ve pet_to_sit hariç)
PET_EXTEND_S = (2.0, 4.0)    # tekrar tıklama süreyi bu kadar uzatır
PET_MAX_S = 20.0             # tek sevme oturumu en çok bu kadar sürer
PET_BLOCKED = ("run", "eat", "drink", "stalk", "crouch", "pounced", "hunt")
RUB_NEAR_PX = 140.0          # head_rub: imleç bu kadar yakında
RUB_STILL_S = 3.0
RUB_COOLDOWN_S = (180.0, 420.0)
RUB_CHANCE = 0.5
MEAL_ANIMS = {"food": ("stand_to_eat", "eat", "eat_to_stand", "eat"), "water": ("stand_to_drink", "drink", "drink_to_stand", "drink")}


@dataclass
class Action:
    anim: str                      # kütüphanedeki animasyon adı
    duration_s: float | None       # döngüler için süre; tek seferlik animasyonda None
    move_to_x: int | None = None   # yürüyüşte hedef (zemin noktası x'i)
    facing_left: bool = False      # bu eylem sırasında kedinin baktığı yön
    teleport_x: int | None = None  # eylem başlarken kedinin zemin noktası bu x'e alınır (kapaklı kum kabından çıkış)


class Brain:
    def __init__(self, rng: random.Random, needs: Needs, bounds: tuple[int, int] = (110, 1800),
                 x: int | None = None, state: str = "sit", available: set[str] | None = None) -> None:
        self.available = available   # kütüphanede olan animasyon adları (None = hepsi); eksik mikro/poz kullanılmaz
        self.rng = rng
        self.needs = needs
        self.bounds = bounds        # zemin noktasının gidebileceği [sol, sağ]
        self.x = x if x is not None else (bounds[0] + bounds[1]) // 2
        self.state = state          # son verilen eylemin bittiği durum
        self.facing_left = False
        self.on_alert = None   # kap dolunca, ihtiyaç RUN_NEED_AT üstündeyse çağrılır ("!" balonu)
        self._rush: set[str] = set()   # doldurulup koşarak gidilecek kaplar
        self.interrupt_pending = False   # True ise döngü eylemi erken bitirilip next_action çağrılmalı
        self._queue: list[Action] = []
        self._replan: str | None = None   # kap taşındı: sıra boşalınca bu kap için yeniden plan
        self._pending_dwell: tuple[str, float] | None = None
        self._dwell_state: str | None = None
        self._dwell_end = 0.0
        self._micro_next = False
        self._user_idle = False
        self._sys_idle = False
        self._manual = False
        self._sleep_for_idle = False
        self._next_pose_change = 0.0
        self.dwell_scale = 1.0         # --demo: bekleme sürelerini kısaltır
        self.floor_y = 1080            # Cat/app doğru değeri verir (imleç uzaklığı için)
        self.tracker = CursorTracker()
        self._hunt: dict | None = None
        self._pet_request = False
        self._pet_end_cap = 0.0          # bu andan sonra sevme uzatılamaz
        self._next_rub = 0.0
        self._rub_request = False
        self._hunt_request: str | None = None   # "hunt" | "track" (yatarken kafa takibi)
        self._next_run_at = 0.0
        self.stats = {"hunts": 0, "caught": 0, "missed": 0, "runs": 0, "meals": 0}
        self.bowls = None                  # props.Bowls (yoksa kaplar kapalı)
        self.litter = None                 # props.Litter (yoksa kum kabı kapalı)
        self._meal: dict | None = None     # {"kind", "phase": "eat"|"wait", "n"}
        self._giveup_until: dict[str, float] = {}

    @property
    def passive(self) -> bool:
        """Av/koşu sürerken pencere tıklamayı geçirir (imleç üstüne binebilir)."""
        return self._hunt is not None or self._hunt_request is not None or self.state in ("run", "stalk", "crouch", "pounced", "hunt")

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

    def _hunt_ok(self) -> bool:
        return self._ok("stand_to_stalk", "stalk", "stalk_to_crouch", "crouch", "pounce", "pounce_missed", "turn")

    def _pet_ok(self) -> bool:
        return self._ok("sit_to_pet", "pet_purr", "pet_to_sit")

    def on_pet(self, now_s: float) -> None:
        """Kediye kısa tıklandı (tutup sürükleme değil): oturup mırlar. Uyuyorsa yavaş uyanma zinciri (ani sevme yok);
        yerken/içerken/kumdayken/avdayken yok sayılır; sevilirken tekrar tıklama süreyi uzatır."""
        if self.state in states.SLEEP_STATES:
            self.interrupt_pending = True   # _on_interrupt uyanma zincirini kurar
            return
        if self.state.startswith("litter") or self.state in PET_BLOCKED or self._meal is not None \
                or self._hunt is not None or self._hunt_request or self._user_idle or not self._pet_ok():
            return
        if self._pending_dwell is not None and self._pending_dwell[0] == "pet":   # geçiş sürerken tıklandı
            st, dur = self._pending_dwell
            self._pending_dwell = (st, dur + self.rng.uniform(*PET_EXTEND_S))
            return
        if self._dwell_state == "pet":
            if self._dwell_end < self._pet_end_cap:
                self._dwell_end = min(self._pet_end_cap, self._dwell_end + self.rng.uniform(*PET_EXTEND_S) * self.dwell_scale)
            return
        if self.state == "pet" or self._pet_request:
            return   # pet_to_sit çalışıyor ya da istek zaten bekliyor
        self._pet_request = True
        self._pet_end_cap = now_s + PET_MAX_S * self.dwell_scale
        self.interrupt_pending = True

    def _plan_pet(self) -> None:
        self._queue = self._transition_actions(self.state, "sit") + [Action("sit_to_pet", None, facing_left=self.facing_left)]
        self._pending_dwell = ("pet", self.rng.uniform(*PET_S))

    def _plan_rub(self) -> None:
        self._queue = [Action("head_rub", None, facing_left=self.facing_left)]
        self._pending_dwell = ("sit", self.rng.uniform(20.0, 90.0))

    def on_cursor(self, now_s: float, pos: tuple[int, int] | None) -> None:
        """Her tick'te imleç konumu (QCursor.pos; yalnız XWayland üstünde güncel). Av/kafa takibini tetikler."""
        self.tracker.update(now_s, pos)
        if self._user_idle or self.state in states.SLEEP_STATES or self._hunt_request or self._pet_request:
            return
        if self.state == "pet":
            return
        if (self.state == "sit" and self._hunt is None and self._dwell_state == "sit" and now_s >= self._next_rub
                and self.tracker.near(self.x, self.floor_y, RUB_NEAR_PX) and self.tracker.still_for(now_s) >= RUB_STILL_S):
            self._next_rub = now_s + self.rng.uniform(*RUB_COOLDOWN_S) * self.dwell_scale
            if self._ok("head_rub") and self.rng.random() < RUB_CHANCE:
                self._rub_request = True
                self.interrupt_pending = True
                return
        h = self._hunt
        if h is not None:
            if h["phase"] in ("go", "stalk") and self._cursor_gone():
                self.interrupt_pending = True   # imleç uzaklaştı: vazgeç
            return
        if not self.tracker.triggered(now_s, self.x, self.floor_y):
            return
        energy = self.needs.energy
        if self.state in ("stand", "sit", "walk"):
            if energy >= HUNT_MIN_ENERGY and self._hunt_ok():
                self._hunt_request = "hunt"
        elif self.state == "loaf" and self._ok("loaf_head_track"):
            self._hunt_request = "track"
        if self._hunt_request:
            self.tracker.consume()
            self.interrupt_pending = True

    def _cursor_gone(self) -> bool:
        pos = self.tracker.pos
        return pos is None or dist(pos, (self.x, self.floor_y - BODY_HEIGHT_PX)) > GIVEUP_PX

    def _update_idle(self) -> None:
        idle = self._sys_idle or self._manual
        if idle and not self._user_idle:
            self._user_idle = True
            self.interrupt_pending = True
        elif not idle and self._user_idle:
            self._user_idle = False
            if self.state in states.SLEEP_STATES and self._sleep_for_idle:
                self.interrupt_pending = True

    # --- ana giriş ---
    def next_action(self, now_s: float) -> Action:
        if self.interrupt_pending:
            self.interrupt_pending = False
            self._on_interrupt()
        while True:
            if self._queue:
                return self._emit(self._queue.pop(0))
            if self._hunt is not None:
                act = self._hunt_step()
                if act is not None:
                    return self._emit(act)
                continue
            if self._replan is not None:
                kind, self._replan = self._replan, None
                if kind == "litter":
                    self._plan_litter(now_s)
                else:
                    self._plan_meal(kind, now_s)
                continue
            if self._meal is not None:
                act = self._meal_step(now_s)
                if act is not None:
                    return self._emit(act)
                continue
            if self._pending_dwell is not None:
                st, dur = self._pending_dwell
                self._pending_dwell = None
                self._dwell_state, self._dwell_end, self._micro_next = st, now_s + dur * self.dwell_scale, False
                self._next_pose_change = now_s + self.rng.uniform(*POSE_CHANGE_EVERY_S)
            if self._dwell_state is not None and now_s < self._dwell_end:
                return self._emit(self._dwell_segment(now_s))
            self._dwell_state = None
            self._choose(now_s)

    # --- iç işler ---
    def _emit(self, act: Action) -> Action:
        if act.anim == "litter_hooded_out":
            self.facing_left = not self.facing_left   # kabın içinden ters yöne çıkar
        act.facing_left = self.facing_left
        self._litter_effects(act)
        if act.anim == "turn":
            self.facing_left = not self.facing_left   # dönüş bittiğinde yön değişmiş olur
        if act.anim == "wall_scratch":
            self.needs = reset_claws(self.needs)
        src_dst = states.transition_of(act.anim, self.state)
        self.state = src_dst[1]
        if act.move_to_x is not None:
            self.x = act.move_to_x
        return act

    def _litter_effects(self, act: Action) -> None:
        """Kum kabı durumu ve tuvalet ihtiyacı: açık tipte `litter_cover` başlarken, kapaklıda çıkışta kap `used` olur."""
        L = self.litter
        if L is None:
            return
        if act.anim == "litter_hooded_wait":
            L.state = "wobble"
        elif act.anim in ("litter_cover", "litter_hooded_out"):
            L.state = "used"
            self.needs = replace(self.needs, toilet=min(self.needs.toilet, LITTER_RELIEF))
            self.stats["litter"] = self.stats.get("litter", 0) + 1

    def on_prop_moved(self, kind: str) -> None:
        """Kullanıcı bir kabı (food/water/litter) taşıdı: o kaba yürüyen/orada yiyen kedi yeni yere yeniden yönelir.
        Sürüyen eylem biter (yürüyüş hedefine varır, yeme parçası tamamlanır), sonra kuyruk yeni yere göre kurulur."""
        if kind == "litter":
            if self.state.startswith("litter") or not any(a.anim.startswith("litter_") for a in self._queue):
                return   # kapta ya da yolda değil (kap içindeyken taşınamaz)
            self._queue.clear()
            self._replan = "litter"
        elif self._meal is not None and self._meal["kind"] == kind:
            self._queue = self._transition_actions(self.state, "stand")
            self._meal = None
            self._replan = kind
        else:
            return
        self._pending_dwell = self._dwell_state = None

    def on_grabbed(self) -> None:
        """Kullanıcı kediyi tuttu: sürüyen eylem zinciri, av, yemek planı ve bekleyen kesinti hepsi geçersiz.
        (Eski hedef x'ler artık yanlış yeri gösterir; kedi bırakılınca yeniden karar verir.)"""
        self._queue.clear()
        self._replan = None
        self._pending_dwell = self._dwell_state = None
        self._hunt = self._meal = None
        self._hunt_request = None
        self.interrupt_pending = False
        self._pet_request = self._rub_request = False
        if self.state == "pet":   # mırlarken tutuldu: oturuşa döner
            self.state = "sit"
        if self.state.startswith("litter"):   # çömelmişken tutuldu: kum kabına dönmez
            self.state = "stand"
            if self.litter is not None and self.litter.state == "wobble":
                self.litter.state = "used"
        self.tracker.consume()
        if self.state in ("crouch", "stalk", "pounced", "hunt"):
            self.state = "stand"

    def on_dropped(self, x: int) -> None:
        """Bırakıldı: konum bırakılan yer (sınırlar içinde), taze karar. Hâlâ acıkmışsa yeniden kaba yürür."""
        self.on_grabbed()
        self.x = max(self.bounds[0], min(self.bounds[1], int(x)))
        self.interrupt_pending = True

    def _on_interrupt(self) -> None:
        if self.state.startswith("litter"):   # kum kabındaki zincir yarıda kesilmez (kedi kapta gizli olabilir)
            return
        self._queue.clear()
        self._replan = None
        self._pending_dwell = None
        self._dwell_state = None
        self._hunt = None
        self._meal = None
        if self.state == "crouch":          # çömelmişken vazgeçilmez: atıl, ıska
            self._queue = [Action("pounce", None, facing_left=self.facing_left),
                           Action("pounce_missed", None, facing_left=self.facing_left)]
            self._hunt_request = None
            return
        pet, self._pet_request = self._pet_request, False
        rub, self._rub_request = self._rub_request, False
        if pet and not self._user_idle and self._pet_ok():
            self._hunt_request = None
            self._plan_pet()
            return
        if rub and not self._user_idle and self.state == "sit":
            self._hunt_request = None
            self._plan_rub()
            return
        req, self._hunt_request = self._hunt_request, None
        if req and not self._user_idle:
            self._start_hunt(req)
            return
        if self._user_idle:
            self._plan_sleep(for_idle=True)
        elif self.state in states.SLEEP_STATES:
            self._plan_wake()

    def _ok(self, *names: str) -> bool:
        return self.available is None or all(n in self.available for n in names)

    def _pose_change(self, pose: str) -> list[Action] | None:
        """Uykuda başka bir poza geçiş (yalnızca gereken animasyonlar kütüphanede varsa)."""
        if pose not in states.SIDE_SLEEP:
            return None
        others = [p for p in states.SIDE_SLEEP if p != pose]
        self.rng.shuffle(others)
        for target in others:
            names = [n for n in states.path(pose, target) if n]
            if self._ok(states.IDLE_ANIM[target], *names):
                return [Action(n, None, facing_left=self.facing_left) for n in names]
        return None

    def _dwell_segment(self, now_s: float) -> Action:
        st = self._dwell_state
        assert st is not None
        remaining = self._dwell_end - now_s
        pose = self.state if st == "sleep" and self.state in states.SLEEP_STATES else st
        if st == "sleep" and now_s >= self._next_pose_change:
            self._next_pose_change = now_s + self.rng.uniform(*POSE_CHANGE_EVERY_S)
            if remaining > 90 and self.rng.random() < POSE_CHANGE_CHANCE:
                change = self._pose_change(pose)
                if change:   # uyku süresi bölünmez, uyanma tetiklenmez: yalnızca poz değişir
                    self._queue = change[1:]
                    return self._emit(change[0])
        micros = [(n, w) for n, w in states.MICRO[pose] if self._ok(n)]
        if self._micro_next and micros and self.rng.random() < states.MICRO_CHANCE.get(pose, states.MICRO_CHANCE_DEFAULT):
            self._micro_next = False
            names, weights = zip(*micros)
            return Action(self.rng.choices(names, weights)[0], None, facing_left=self.facing_left)
        self._micro_next = True
        seg = min(remaining, self.rng.uniform(*(SLEEP_SEGMENT_S if st == "sleep" else IDLE_SEGMENT_S)))
        return Action(states.IDLE_ANIM[pose], max(seg, 1.0), facing_left=self.facing_left)

    def _transition_actions(self, src: str, dst: str) -> list[Action]:
        """Geçiş animasyonları; kütüphanede olmayan adım atlanır (kare sözleşmesinde "" gibi anında geçiş sayılır)."""
        return [Action(n, None, facing_left=self.facing_left) for n in states.path(src, dst) if n and self._ok(n)]

    def _turn_actions(self, st: str) -> list[Action]:
        """`turn` ayaktan ayakta: önce ayakta durana geç, dön. Boş liste = dönüş çizimi yok."""
        if not self._ok("turn"):
            return []
        return self._transition_actions(st, "stand") + [Action("turn", None)]

    def _state_ok(self, st: str) -> bool:
        """Durumun döngüsü ve `sit`'ten oraya giden yol kütüphanede var mı (yoksa o durum devre dışı)."""
        return self._ok(states.IDLE_ANIM[st], *[n for n in states.path("sit", st) if n])

    def _maybe_turn(self) -> list[Action]:
        """Yön serbestliği: ayaktayken/yürürken boşta duruma geçmeden önce %50 dönüş (yürüme yönünden bağımsız)."""
        if self.state in ("walk", "stand") and self.rng.random() < TURN_BEFORE_IDLE:
            return self._turn_actions(self.state)
        return []

    def _plan_to(self, target: str, dwell: tuple[str, float] | None) -> None:
        turn = self._maybe_turn()
        src = "stand" if turn else self.state
        self._queue = turn + self._transition_actions(src, target)
        self._pending_dwell = dwell

    def _plan_sleep(self, for_idle: bool) -> None:
        self._sleep_for_idle = for_idle
        dwell = ("sleep", self.rng.uniform(*SLEEP_S))
        if self.state in states.SLEEP_STATES:
            self._queue, self._pending_dwell = [], dwell
            return
        pose = "sleep_front" if self._state_ok("sleep_front") and self.rng.random() < FRONT_SLEEP_CHANCE else "sleep"
        self._plan_to(pose, dwell)

    def _plan_wake(self) -> None:
        """Uyanma zinciri: (uyku pozundan loaf'a) → loaf_stretch → (loaf_lick %50) → loaf_to_sit → sit_yawn.
        Yandan pozlar önce `sleep`'e döner (sleep_to_loaf); önden uyku önce önden yatışa, sonra yandan loaf'a."""
        chain = [n for n in states.path(self.state, "loaf") if n]
        chain.append("loaf_stretch")
        if self.rng.random() < LICK_AFTER_STRETCH:
            chain.append("loaf_lick")
        chain += ["loaf_to_sit", "sit_yawn"]
        self._queue = [Action(n, None, facing_left=self.facing_left) for n in chain]
        self._pending_dwell = ("sit", self.rng.uniform(*SIT_S))
        self._sleep_for_idle = False

    def _at_edge(self) -> bool:
        lo, hi = self.bounds
        return self.x - lo <= EDGE_PX or hi - self.x <= EDGE_PX

    def _scores(self) -> dict[str, float]:
        n = self.needs
        s = {
            "sit": SCORE_SIT,
            "loaf": SCORE_LOAF,
            "sleep": 0.2 + 3.0 * (1.0 - n.energy) ** 2,
            "stand": 3.0 + 1.0 * n.energy,
            "walk": 2.6 + 1.4 * max(0.0, n.energy - 0.2),
        }
        if self._state_ok("loaf_front"):
            s["loaf_front"] = 0.4
        if self._state_ok("sit_corner") and self._ok("walk", "turn"):
            s["corner"] = 1.5 if self._at_edge() else 0.35   # kenardaysa daha olası; değilse kenara yürür
        if self._ok("wall_scratch", "turn"):
            s["scratch"] = 0.5 if self._at_edge() else 0.05   # kenarda daha olası; değilse önce kenara yürür
        if self._state_ok("kneading"):
            s["kneading"] = 0.5
        s.pop(self.state, None)
        if self.state == "sit_corner":
            s.pop("corner", None)
        if self.state == "walk":
            s.pop("walk", None)
        return {k: v * self.rng.uniform(0.7, 1.3) for k, v in s.items()}

    def _choose(self, now_s: float) -> None:
        if self.state == "pet":   # süre doldu: mırlamadan çık
            self._queue = [Action("pet_to_sit", None, facing_left=self.facing_left)]
            self._pending_dwell = ("sit", self.rng.uniform(*SIT_S))
            return
        if self.state in states.SLEEP_STATES:
            if self._user_idle:           # kullanıcı hâlâ yok: uyku sürer, uyanma zinciri yok
                self._plan_sleep(for_idle=True)
            else:
                self._plan_wake()
            return
        if most_urgent(self.needs) == "sleep":   # enerji < %10: olduğu yerde uyur
            self._plan_sleep(for_idle=False)
            return
        for kind in ("food", "water"):   # doldurma sesini duydu: her şeyden (tuvalet, öbür kap) önce o kaba koşar
            if kind in self._rush and self._meal_wanted(kind) and self._plan_meal(kind, now_s):
                return
        if most_urgent(self.needs) == "toilet" and self._plan_litter(now_s):
            return
        for kind in ("water", "food"):   # öncelik: tuvalet > su > yemek
            if self._meal_wanted(kind) and self._plan_meal(kind, now_s):
                return
        if FEATURES.get("claws") and level(self.needs.claws) >= 2 and self._ok("wall_scratch", "turn") and self.state != "sit_corner":
            self._plan_scratch()   # tırnak uzadı: en yakın kenara yürür, törpüler (wall_scratch sıfırlar)
            return
        if self._maybe_run(now_s):
            return
        scores = self._scores()
        # puanlar ağırlık: en yüksek puan her zaman kazanmaz, aksi hâlde nadir davranışlar hiç görülmezdi
        target = self.rng.choices(list(scores), weights=list(scores.values()))[0]
        if target == "sleep":
            self._plan_sleep(for_idle=False)
        elif target == "walk":
            if not (self.needs.energy >= 0.5 and self.rng.random() < BRISK_CHANCE and self._plan_run(brisk=True)):
                self._plan_walk()
        elif target == "corner":
            self._plan_corner()
        elif target == "scratch":
            self._plan_scratch()
        else:
            self._plan_to(target, (target, self.rng.uniform(*DWELL_RANGE[target])))

    # --- mama / su ---
    def on_refill(self, kind: str) -> None:
        """Kullanıcı kabı doldurdu: vazgeçme sayacı sıfırlanır; kedi aç/susuzsa hemen gitsin (kesinti)."""
        self._giveup_until.pop(kind, None)
        if self.is_red(kind):
            self._rush.add(kind)   # sesi duydu: eşik altı (%60) olsa da hemen ve koşarak gider
            if self.on_alert is not None:
                self.on_alert()
        busy_other = self._meal is not None and self._meal["kind"] != kind
        if self._meal_wanted(kind) and (self._meal is None or (kind in self._rush and (self._queue or busy_other))):
            # yoldayken de (boş kaba bekleme yürüyüşü) ses duyulunca yeniden planla: koşuya geçsin
            self.interrupt_pending = True

    def is_red(self, kind: str) -> bool:
        """Kapla eşleşen ihtiyaç (açlık→mama, susuzluk→su) doldurma sesine koşacak kadar yüksek mi (>= RUN_NEED_AT)."""
        return (self.needs.hunger if kind == "food" else self.needs.thirst) >= RUN_NEED_AT

    def _run_to(self, st: str, facing: bool, x_from: int, x_to: int, q: list[Action]) -> tuple[str, bool] | None:
        """Koşarak x_to'ya gider (geçişler + koşu + koşudan yürüyüşe). Mesafe koşu zincirine yetmezse ya da çizim
        eksikse None (çağıran yürür). Geçiş animasyonlarının kat ettiği yol hesaba katılır: kedi tam x_to'da durur."""
        if not self._ok("walk_to_run", "run", "run_to_walk"):
            return None
        d = 1 if x_to > x_from else -1
        pre = RUN_PRE_PX_FROM_WALK if st in ("walk", "run") else RUN_PRE_PX_FROM_REST
        if abs(x_to - x_from) < pre + RUN_STOP_PX + RUN_MIN_PX:
            return None
        if (d < 0) != facing:
            turn = self._turn_actions(st)
            if not turn:
                return None
            q += turn
            st, facing = "stand", not facing
        q += self._transition_actions(st, "run")
        target = int(x_to - d * RUN_STOP_PX)
        q.append(Action("run", abs(target - x_from) / RUN_SPEED_PX_S + 3.0, target))
        q += self._transition_actions("run", "walk")
        self.stats["runs"] += 1
        return "walk", facing

    def _meal_wanted(self, kind: str) -> bool:
        need = self.needs.hunger if kind == "food" else self.needs.thirst
        return bool(self.bowls and FEATURES.get("bowls") and (level(need) >= 2 or kind in self._rush))

    def _plan_meal(self, kind: str, now_s: float) -> bool:
        """Kaba yürür, kaba dönük durur; kap doluysa yer/içer, boşsa oturup bekler. Çizim eksikse/vazgeçildiyse False."""
        a_in, a_loop, a_out, _ = MEAL_ANIMS[kind]
        if now_s < self._giveup_until.get(kind, 0.0) or not self._ok(a_in, a_loop, a_out, "sit_wait_bowl", "stand_to_sit"):
            return False
        sx, face_left = self.bowls.stand_spot(kind)
        lo, hi = self.bounds
        if not lo <= sx <= hi:
            return False
        q: list[Action] = []
        st, facing = self.state, self.facing_left
        empty = self.bowls.empty(kind)
        rush = kind in self._rush
        self._rush.discard(kind)
        if abs(self.x - sx) > 3:
            need = self.needs.hunger if kind == "food" else self.needs.thirst
            fast = rush or need >= RUN_FULL_BOWL_AT
            ran = None if empty or not fast else self._run_to(st, facing, self.x, sx, q)
            if ran is None:
                del q[:]
                ran = self._walk_to(st, facing, self.x, sx, q)
            st, facing = ran
        if facing != face_left and self._ok("turn"):
            q += self._turn_actions(st)
            st = "stand"
        q += self._transition_actions(st, "sit" if empty else "stand")
        self._queue = q
        self._meal = {"kind": kind, "phase": "wait" if empty else "eat", "n": 0, "face_left": face_left, "x": sx}
        return True

    def _plan_litter(self, now_s: float) -> bool:
        """Kum kabına yürür (kedi hangi yandaysa o yandan), girer, işini görür, çıkar. Kap kirliyse/çizim eksikse False."""
        L = self.litter
        hooded = L is not None and L.type == "hooded"
        anims = ("litter_hooded_in", "litter_hooded_wait", "litter_hooded_out") if hooded else \
                ("litter_in", "litter_squat", "litter_cover", "litter_out")
        if L is None or L.state != "clean" or not self._ok("turn", "stand_idle", *anims):
            return False
        sx, face_left = L.stand_spot(self.x)
        lo, hi = self.bounds
        if not lo <= sx <= hi:
            return False
        L.flip = hooded and face_left
        q: list[Action] = []
        st, facing = self.state, self.facing_left
        if abs(self.x - sx) > 3:
            st, facing = self._walk_to(st, facing, self.x, sx, q)
        if facing != face_left:
            q += self._turn_actions(st)
            st = "stand"
        q += self._transition_actions(st, "stand")
        if hooded:
            # kare 0 çıkışta: girdiği yönün tersinde, kabın ax'ından 33 px ötede
            out_x = L.x - HOODED_OUT_DX if face_left else L.x + HOODED_OUT_DX
            q += [Action("litter_hooded_in", None), Action("litter_hooded_wait", self.rng.uniform(*HOODED_WAIT_S)),
                  Action("litter_hooded_out", None, teleport_x=out_x)]
        else:
            q += [Action("litter_in", None), Action("litter_squat", self.rng.uniform(*SQUAT_S)),
                  Action("litter_cover", None), Action("litter_out", None)]
        self._queue = q
        return True

    def _meal_step(self, now_s: float) -> Action | None:
        m, b = self._meal, self.bowls
        kind = m["kind"]
        a_in, a_loop, a_out, activity = MEAL_ANIMS[kind]
        face = m["face_left"]
        need = self.needs.hunger if kind == "food" else self.needs.thirst
        if self.state == "eat" and activity != "eat" or self.state == "drink" and activity != "drink":
            self._meal = None
            return None
        if m["phase"] == "wait":
            if not b.empty(kind):           # kullanıcı doldurdu: kalk, ye
                self._queue = self._transition_actions(self.state, "stand")
                m["phase"] = "eat"
                return None
            if m["n"] >= 2 * WAIT_ROUNDS:   # bekleme bitti: vazgeç (bir süre kaba gitmez)
                self._giveup_until[kind] = now_s + self.rng.uniform(*GIVEUP_S)
                self._meal = None
                return None
            m["n"] += 1
            return Action("sit_wait_bowl", None, facing_left=face) if m["n"] % 2 else Action("sit_idle", 4.0, facing_left=face)
        # phase == "eat"
        if self.state == activity:            # yeme/içme döngüsünde
            if need <= SATED or b.empty(kind):
                self._meal = None
                if need <= SATED:
                    self.stats["meals"] += 1
                return Action(a_out, None, facing_left=face)
            want = min(MEAL_CHUNK_S, (need - SATED) / (EAT_FALL if kind == "food" else DRINK_FALL))
            used = b.consume(kind, max(1.0, want))
            return Action(a_loop, max(1.0, used), facing_left=face)
        if b.empty(kind) or need <= SATED:    # kap yolda boşaldı / zaten tok
            self._meal = None
            return None
        return Action(a_in, None, facing_left=face)

    def _walk_to(self, st: str, facing: bool, x_from: int, x_to: int, q: list[Action]) -> tuple[str, bool]:
        """`q`'ya x_to'ya yürüyüşü ekler (gerekirse önce dönerek); (son durum, son yön) döner."""
        go_left = x_to < x_from
        if go_left != facing and self._ok("turn"):
            q += self._turn_actions(st)
            st, facing = "stand", not facing
        q += self._transition_actions(st, "walk")
        q.append(Action("walk", abs(x_to - x_from) / WALK_SPEED_PX_S + 5.0, x_to))
        return "walk", facing

    def _plan_corner(self) -> None:
        """Kenara yürür, sırtı kenara gelecek yöne döner, oturup köşe oturuşuna geçer."""
        lo, hi = self.bounds
        left = (self.x - lo) <= (hi - self.x)
        edge = lo if left else hi
        need_left = not left              # sol kenarda sağa bakar (sırt sola), sağ kenarda sola
        q: list[Action] = []
        st, facing = self.state, self.facing_left
        if abs(self.x - edge) > EDGE_PX:
            st, facing = self._walk_to(st, facing, self.x, edge, q)
        if facing != need_left and self._ok("turn"):
            q += self._turn_actions(st)
            st = "stand"
        q += self._transition_actions(st, "sit_corner")
        self._queue = q
        self._pending_dwell = ("sit_corner", self.rng.uniform(*CORNER_S))

    def _plan_scratch(self) -> None:
        """Duvar kenarında kenara dönük tırnak törpüleme (yalnız stand'da): kenara yürür, duvara döner, `wall_scratch`."""
        lo, hi = self.bounds
        right = (hi - self.x) < (self.x - lo)
        edge = hi if right else lo
        q: list[Action] = []
        st, facing = self.state, self.facing_left
        if abs(self.x - edge) > EDGE_PX:
            st, facing = self._walk_to(st, facing, self.x, edge, q)
        if facing != (not right) and self._ok("turn"):   # sağ kenarda sağa (facing_left=False) bakar
            q += self._turn_actions(st)
            st, facing = "stand", not facing
        q += self._transition_actions(st, "stand")
        q.append(Action("wall_scratch", None))
        self._queue = q
        self._pending_dwell = ("stand", self.rng.uniform(*STAND_S))

    def _plan_walk(self) -> None:
        lo, hi = self.bounds
        dur = self.rng.uniform(*WALK_S)
        dist = int(dur * WALK_SPEED_PX_S)
        go_left = self.rng.random() < 0.5
        if self.x - dist < lo:
            go_left = False
        if self.x + dist > hi:
            go_left = True if self.x - dist >= lo else (self.x - lo) > (hi - self.x)
        if go_left != self.facing_left and not self._ok("turn"):
            go_left = self.facing_left     # dönüş çizimi yoksa baktığı yöne yürür
        target = max(lo, min(hi, self.x + (-dist if go_left else dist)))
        if abs(target - self.x) < 24:      # kenara dayanmış: öbür yöne
            go_left = not go_left
            target = max(lo, min(hi, self.x + (-dist if go_left else dist)))
        queue: list[Action] = []
        st = self.state
        if go_left != self.facing_left and self._ok("turn"):
            queue += self._turn_actions(st)
            st = "stand"
        queue += self._transition_actions(st, "walk")
        queue.append(Action("walk", dur, target, go_left))
        self._queue = queue
        self._pending_dwell = None

    # --- av ---
    def _start_hunt(self, req: str) -> None:
        if req == "track":
            self._queue = [Action("loaf_head_track", self.rng.uniform(*LOAF_TRACK_S), facing_left=self.facing_left)]
            e = self.needs.energy
            if e >= HUNT_MIN_ENERGY and self._hunt_ok() and self.rng.random() < e:   # yatarken: olasılık = enerji
                self._hunt = {"phase": "go", "restarts": 0, "segments": 0}
            else:
                self._pending_dwell = ("loaf", self.rng.uniform(30.0, 90.0))
        else:
            self._hunt = {"phase": "go", "restarts": 0, "segments": 0}

    def _end_hunt(self) -> None:
        self._hunt = None
        self._queue = self._transition_actions(self.state, "stand")
        self._pending_dwell = ("stand", self.rng.uniform(4.0, 10.0))

    def _hunt_step(self) -> Action | None:
        h = self._hunt
        assert h is not None
        pos = self.tracker.pos
        lo, hi = self.bounds
        ph = h["phase"]
        gone = self._cursor_gone()
        d = 1 if (pos is not None and pos[0] > self.x) else -1
        if ph == "go":
            if gone or pos is None:
                return self._abort_hunt()
            q: list[Action] = []
            st, facing = self.state, self.facing_left
            stand_off = POUNCE_REACH + HUNT_APPROACH_PX
            if abs(pos[0] - self.x) > stand_off + 10:
                x_to = int(max(lo, min(hi, pos[0] - d * stand_off)))
                if abs(x_to - self.x) > 8:
                    st, facing = self._walk_to(st, facing, self.x, x_to, q)
            if facing != (d < 0):
                turn = self._turn_actions(st)
                if not turn:
                    return self._abort_hunt()
                q += turn
                st = "stand"
            q += self._transition_actions(st, "stalk")
            self._queue = q
            h["phase"] = "stalk"
            return None
        if ph == "stalk":
            if gone or pos is None or h["segments"] > STALK_MAX_SEGMENTS:
                return self._abort_hunt()
            if (d < 0) != self.facing_left:   # imleç arkada kaldı: dönüp yeniden sinsile
                h["restarts"] += 1
                if h["restarts"] > 2:
                    return self._abort_hunt()
                h["phase"] = "go"
                self._queue = self._turn_actions(self.state)
                if not self._queue:
                    return self._abort_hunt()
                self._queue += self._transition_actions("stand", "stalk")
                h["phase"] = "stalk"
                return None
            ahead = abs(pos[0] - self.x)
            seg = min(STALK_SEG_PX, ahead - POUNCE_REACH)
            x_to = int(max(lo, min(hi, self.x + d * seg)))
            if ahead <= POUNCE_REACH + 6 or abs(x_to - self.x) < 1:
                self._queue = self._transition_actions("stalk", "crouch")
                h["phase"] = "crouch"
                return None
            h["segments"] += 1
            return Action("stalk", 4.0, x_to)
        if ph == "crouch":
            h["phase"] = "wiggle"
            return Action("crouch", self.rng.uniform(*CROUCH_S))
        if ph == "wiggle":
            h["phase"] = "pounce"
            if self._ok("crouch_wiggle") and self.rng.random() < WIGGLE_CHANCE:
                return Action("crouch_wiggle", None)
            return None
        if ph == "pounce":
            # Sonuç atılışın BİTİŞİNDE (konma anı, imlecin o anki yeri) belirlenir: kullanıcı patinin imlece değdiğini
            # gördüğü an. (Eskiden atılıştan önce örneklenen imleç konumuna bakılıyordu.)
            self._queue = [Action("pounce", None)]
            h["phase"] = "resolve"
            return None
        # resolve: kedi konduğu yerde (self.x gerçek konum); imleç şimdi patinin/başın altında mı
        caught = (pos is not None and is_caught(pos, self.x, self.floor_y, self.facing_left)
                  and self._ok("pounce_caught"))
        self._queue = [Action("pounce_caught" if caught else "pounce_missed", None)]
        self._hunt = None
        self._pending_dwell = ("sit", self.rng.uniform(4.0, 12.0))
        self.stats["hunts"] += 1
        self.stats["caught" if caught else "missed"] += 1
        self.needs = bump_mood(drain_energy(self.needs, self.rng.uniform(*HUNT_COST)),
                               HUNT_MOOD_CAUGHT if caught else HUNT_MOOD_MISSED)
        return None

    def _abort_hunt(self) -> None:
        self._end_hunt()
        return None

    # --- koşu ---
    def _maybe_run(self, now_s: float) -> bool:
        if self._next_run_at == 0.0:
            self._next_run_at = now_s + self.rng.uniform(600.0, RUN_EVERY_S[1])
            return False
        if now_s < self._next_run_at:
            return False
        self._next_run_at = now_s + self.rng.uniform(*RUN_EVERY_S)
        if self.needs.energy < RUN_MIN_ENERGY:
            return False
        return self._plan_run(brisk=False)

    def _plan_run(self, brisk: bool) -> bool:
        if not self._ok("walk_to_run", "run", "run_to_walk", "turn"):
            return False
        lo, hi = self.bounds
        dur = self.rng.uniform(2.0, 4.0) if brisk else self.rng.uniform(*RUN_S)
        pretend = (not brisk and self.rng.random() < RUN_PRETEND_CHANCE
                   and self._ok("stand_to_stalk", "stalk_to_crouch", "crouch", "pounce", "pounce_missed"))
        margin = 99 + (60 if pretend else 0) + 10    # geçiş animasyonlarının kat ettiği yol + atılma payı
        room_l, room_r = self.x - lo - margin, hi - self.x - margin
        go_left = self.rng.random() < 0.5
        if (room_l if go_left else room_r) < 3 * RUN_SPEED_PX_S:
            go_left = room_l > room_r
        room = room_l if go_left else room_r
        dur = min(dur, room / RUN_SPEED_PX_S)
        if dur < 2.0:
            return False
        dist_px = int(dur * RUN_SPEED_PX_S)
        target = int(self.x + (-dist_px if go_left else dist_px))
        q: list[Action] = []
        st = self.state
        if go_left != self.facing_left:
            q += self._turn_actions(st)
            st = "stand"
        q += self._transition_actions(st, "run")
        q.append(Action("run", dur + 2.0, target))
        q += self._transition_actions("run", "walk")
        if pretend:
            q += self._transition_actions("walk", "crouch")
            q.append(Action("crouch", self.rng.uniform(0.8, 1.2)))
            q += [Action("pounce", None), Action("pounce_missed", None)]
            self._pending_dwell = ("sit", self.rng.uniform(4.0, 12.0))
        else:
            self._pending_dwell = None
        self._queue = q
        if not brisk:
            self.stats["runs"] += 1
        self.needs = bump_mood(drain_energy(self.needs, RUN_COST * (0.4 if brisk else 1.0)),
                               RUN_MOOD * (0.4 if brisk else 1.0))
        return True
