"""Kediyi yöneten parça: politika (beyin) → animasyon → konum → pencere."""
from __future__ import annotations

import logging
import random
import time

from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QCursor

from .animator import Animator
from .brain import Action
from .hunt import track_index
from .states import ANIM_STATES as ANIM_STATE
from .sprites import Animation, choose_variant, mirrored
from .window import CatWindow
from .winflags import ab
from .world import World

log = logging.getLogger(__name__)

CURSOR_IDLE_S = 0.1   # av/izleme yokken imleç örnekleme aralığı
MOVE_TICK_MS = 40   # yürürken/koşarken zemin hareketi 25 Hz (kullanıcı onayı 2026-12-11; 30 Hz ~%5,6, 20 Hz kesik bulundu); --move-hz ile değişir; duran kedide yavaş tick
FALL_S = 0.3   # bırakınca zemine iniş süresi
LEAN_PX_S = 220.0   # sürükleme hızı (px/sn) bu kadar olunca bir yatma düzeyi
FALLBACK_ANIMS = ("sit_idle", "stand_idle", "loaf_idle", "sleep")


class Cat(QObject):
    """`policy.next_action(now_s) -> Action` veren herhangi bir nesneyle çalışır."""

    def __init__(self, library: dict[str, Animation], world: World, window: CatWindow, policy,
                 x: int | None = None, on_tick=None, on_action=None) -> None:
        super().__init__()
        self.library, self.world, self.window, self.policy = library, world, window, policy
        self.animator = Animator()
        self._rng = random.Random()
        self._variants = getattr(library, "variants", {})
        self.x = world.clamp_anchor(x if x is not None else (world.left + world.right) // 2, 112)
        self.facing_left = False
        self.action: Action | None = None
        self._action_elapsed = 0.0
        self._action_done = False
        self._last = time.monotonic()
        self._warned: set[str] = set()
        self.on_action = on_action   # on_action(Action, x): her yeni eylemde (teşhis kaydı için)
        self.on_tick = on_tick   # on_tick(dt_s, durum_adı): ihtiyaçları ilerletmek için
        self._x_rem = 0.0          # kesirli piksel birikimi (yumuşak hareket)
        self.lift = 0.0            # zeminden yükseklik (px): sürüklerken ve düşerken > 0
        self.dragging = False
        self.pinned = False        # vitrin modu: yürüme yerinde sayar (x değişmez)
        self._grab_dx = 0
        self._grab_dy = 0
        self._fall_from = 0.0
        self._fall_t = 0.0
        self.on_landed = None
        self.on_grab = None
        self.balloons = None   # balloons.BalloonPlayer (yoksa balon yok)
        self._pending: list[Action] = []   # sıradaki zorunlu eylemler (scruff_land → stand_idle), beyinden önce
        self._vx = 0.0                     # yumuşatılmış yatay sürükleme hızı (px/sn)
        self._prev_x = self.x
        self._lean_level = 0
        self._lean_f = 0.0
        self.window.drag_started.connect(lambda: self.begin_drag(QCursor.pos().x(), QCursor.pos().y()))
        self.window.dragged.connect(lambda p: self.drag_to(p.x(), p.y()))
        self.window.dropped.connect(lambda p: self.end_drag())
        self._cursor_at = -1.0
        self.move_tick_ms = MOVE_TICK_MS   # --move-hz: yürürken/koşarken tick aralığı (px/s aynı, adım büyür)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._on_timer)

    # --- yaşam döngüsü ---
    def start(self) -> None:
        self._begin(self._next())
        self._render()
        self.window.show()
        self._render()
        self._last = time.monotonic()
        self._schedule()

    def stop(self) -> None:
        self._timer.stop()

    def pause(self) -> None:
        """Gizlenince: pencereyi gizle, zamanlayıcıyı durdur (işlemci harcama)."""
        self._timer.stop()
        if self.balloons is not None:
            self.balloons.clear()
        self.window.hide()

    def resume(self) -> None:
        self._last = time.monotonic()
        self.window.show()
        self._render()
        self._schedule()

    def now_s(self) -> float:
        return time.monotonic()

    # --- eylem ---
    def _next(self) -> Action:
        if self._pending:
            return self._pending.pop(0)
        for _ in range(8):  # eksik animasyon varsa o eylemi atla
            if hasattr(self.policy, "x"):
                self.policy.x = self.x   # beyin gerçek konumu bilsin
            if hasattr(self.policy, "floor_y"):
                self.policy.floor_y = self.world.floor_y
            act = self.policy.next_action(self.now_s())
            if choose_variant(act.anim, self._variants, self._rng) in self.library:
                return act
            if act.anim not in self._warned:
                self._warned.add(act.anim)
                log.warning("animasyon kütüphanede yok, atlanıyor: %s", act.anim)
        for name in FALLBACK_ANIMS:
            if name in self.library:
                return Action(name, 5.0, facing_left=self.facing_left)
        raise RuntimeError("kullanılabilir hiç animasyon yok")

    def _begin(self, act: Action) -> None:
        self.action = act
        if self.on_action is not None:
            self.on_action(act, self.x)
        self.facing_left = act.facing_left
        if act.teleport_x is not None:   # kapaklı kum kabı: kedi gizliyken çıkış noktasına geçer
            self.x = act.teleport_x
        self._action_elapsed = 0.0
        self._action_done = False
        self._play(act)

    def _play(self, act: Action) -> None:
        """Animasyonu başlatır; döngüyse her turun sonunda çeşidi yeniden seçer (dikişsiz: ilk/son kare aynı poz)."""
        anim = self.library[choose_variant(act.anim, self._variants, self._rng)]
        if act.facing_left and anim.view != "front":   # önden görünüm simetrik: aynalanmaz
            anim = mirrored(anim)
        if anim.track is not None:   # kafa takibi: yön çizelgesi, imleci izler
            self.animator.play_track(anim, on_done=self._one_shot_done)
        elif anim.loop:
            self.animator.play(anim, on_loop=lambda: self._play(act))
        else:
            self.animator.play(anim, on_done=self._one_shot_done)

    def _one_shot_done(self) -> None:
        self._action_done = True

    def _action_finished(self) -> bool:
        act = self.action
        assert act is not None
        if self._action_done:
            return True
        if self.animator.tracking:   # süre dolunca ya da kesinti gelince başı düzeltip biter (on_done)
            if (act.duration_s is not None and self._action_elapsed >= act.duration_s) \
                    or getattr(self.policy, "interrupt_pending", False):
                self.animator.release()
            return self._action_done
        if act.duration_s is not None and self._action_elapsed >= act.duration_s:
            return True
        if act.move_to_x is not None:
            if (not act.facing_left and self.x >= act.move_to_x) or (act.facing_left and self.x <= act.move_to_x):
                return True
        interrupt = getattr(self.policy, "interrupt_pending", False)
        return bool(interrupt) and self.animator.animation is not None and self.animator.animation.loop

    # --- sürükleme (basit hâli; sevme Adım 10'da) ---
    def begin_drag(self, cx: int, cy: int) -> None:
        self.dragging = True
        if self.on_grab is not None:
            self.on_grab()
        if hasattr(self.policy, "on_grabbed"):
            self.policy.on_grabbed()
        self._pending.clear()
        self._fall_t = 0.0
        self._grab_dx = cx - self.x
        self._grab_dy = (self.world.floor_y - 1 - round(self.lift)) - cy   # imleç zemin noktasının bu kadar üstünde
        self._vx, self._prev_x, self._lean_level, self._lean_f = 0.0, self.x, 0, 0.0
        anim = self._start_drag_pose()
        if anim is not None and anim.nape is not None:
            # ense imlecin altında: pencere imleç ense noktasında kalacak şekilde taşınır (sola bakışta x aynalı)
            f = anim.frames[0]
            self._grab_dx = anim.nape[0] - f.ax   # aynalı animasyonda nape zaten aynalı
            self._grab_dy = f.ay - anim.nape[1]
            self.x = self.world.clamp_anchor(cx - self._grab_dx, 112)
            self.lift = max(0.0, (self.world.floor_y - 1) - (cy + self._grab_dy))
            self._prev_x = self.x

    def drag_to(self, cx: int, cy: int) -> None:
        if not self.dragging:
            return
        self.x = self.world.clamp_anchor(cx - self._grab_dx, 112)
        self.lift = max(0.0, (self.world.floor_y - 1) - (cy + self._grab_dy))
        self._render()

    def drag_pose(self, vx: float) -> None:
        """Yatma düzeyi: sürükleme hızı (bakış yönüne göre işaretli) −2…2'ye yuvarlanır; blok `lean.order`'a göre seçilir.
        Pozitif = kedi baktığı yöne doğru sürükleniyor. Küçük titreşimi önlemek için histerezis."""
        anim = self.animator.animation
        if anim is None or anim.lean is None:
            return
        f = vx * (-1 if self.facing_left else 1) / LEAN_PX_S
        if abs(f - self._lean_f) > 0.65 or (self._lean_level == 0 and abs(f) < 0.3):
            self._lean_f = f
        lvl = max(-2, min(2, round(self._lean_f)))
        if lvl != self._lean_level or self.animator.block is None:
            self._lean_level = lvl
            self.animator.set_block(anim.lean["order"].index(lvl))

    def _start_drag_pose(self):
        """Tutulunca (hangi durumda olursa olsun, yerken de) `drag_scruff` varsa o oynar (düzey 0 bloğu); yoksa mevcut kare donar."""
        name = choose_variant("drag_scruff", self._variants, self._rng)
        if name not in self.library:
            return None
        anim = self.library[name]
        if self.facing_left and anim.view != "front":
            anim = mirrored(anim)
        self.animator.play(anim, on_loop=None)
        if anim.lean is not None:
            self.animator.set_block(anim.lean["order"].index(0))
        return anim

    def end_drag(self) -> None:
        self.dragging = False
        self._fall_from, self._fall_t = self.lift, 0.0
        if self.lift <= 0:
            self._landed()
        self._schedule()

    def _landed(self) -> None:
        """Bırakma bitti: beyin yeni konumu bilir, eski zincir iptal; şimdiki eylem hemen biter, taze eylem seçilir."""
        if hasattr(self.policy, "on_dropped"):
            self.policy.on_dropped(self.x)
        self._x_rem = 0.0
        if "scruff_land" in self.library and "drag_scruff" in self.library:
            # ense tutma biter: scruff_land (silkinip durur) → stand_idle → beyin taze seçer
            if hasattr(self.policy, "state"):
                self.policy.state = "stand"   # scruff_land ayakta biter; beyin buradan sürer
            self._pending = [Action("stand_idle", 1.5, facing_left=self.facing_left)]
            self._begin(Action("scruff_land", None, facing_left=self.facing_left))
        else:
            self._action_done = True

    def step_lift(self, dt: float) -> None:
        """Bırakıldıktan sonra zemine iniş (hızlanarak, FALL_S saniyede)."""
        if self.dragging or self.lift <= 0:
            return
        self._fall_t += dt
        u = min(1.0, self._fall_t / FALL_S)
        self.lift = self._fall_from * (1 - u * u)
        if u >= 1.0:
            self.lift = 0.0
            self._render()   # iniş günlüğü/geri çağrısı son konumu görsün (eski kareyi değil)
            self._landed()
            if self.on_landed is not None:
                self.on_landed()

    # --- zamanlayıcı ---
    def _on_timer(self) -> None:
        now = time.monotonic()
        dt = now - self._last
        self._last = now
        self._action_elapsed += dt
        if self.on_tick is not None and self.action is not None:
            self.on_tick(dt, ANIM_STATE.get(self.action.anim, ("", ""))[1])
        self._feed_cursor(now)
        if self.dragging and dt > 0:
            self._vx = 0.7 * self._vx + 0.3 * (self.x - self._prev_x) / dt
            self._prev_x = self.x
            self.drag_pose(self._vx)
        self.animator.tick(max(1, round(dt * 1000)))
        self.step_lift(dt)
        if not self.dragging and self.lift <= 0:
            want = (0.0 if self.pinned else self.animator.smooth_dx()) + self._x_rem
            step = round(want)
            self._x_rem = want - step
            self.x = self.world.clamp_anchor(self.x + step, 112)
        guard = 0
        while not self.dragging and self.lift <= 0 and self._action_finished() and guard < 4:
            self._begin(self._next())
            guard += 1
        self._render()
        self._schedule()

    def _feed_cursor(self, now: float) -> None:
        """İmleç konumunu beyne verir (QCursor.pos yalnız XWayland üstünde güncel: eski veri av başlatmaz) ve başı çevirir."""
        if not hasattr(self.policy, "on_cursor") or "nocursor" in ab():
            return
        trk = self.animator._track
        # İmleç sorgusu X'e tur atar (~0,4 ms): av/izleme/sürükleme dışında ~10 Hz yeter (2 sn "durdu" tespiti için bol)
        if (trk is None and not self.dragging and not getattr(self.policy, "passive", False)
                and now - self._cursor_at < CURSOR_IDLE_S):
            return
        self._cursor_at = now
        p = QCursor.pos()
        pos = (p.x(), p.y())
        self.policy.on_cursor(now, pos)
        if trk is not None:
            self.animator.set_track_target(track_index(self.x, self.world.floor_y, pos, self.facing_left,
                                                       trk["levels"], trk["step"], trk["back"]))

    def _balloon_arg(self):
        """(kare, sol, üst) ya da None: balon çapası (kuyruk ucu) başın üstünde, ekran koordinatında; aynalanmaz."""
        bp = self.balloons
        if bp is None:
            return None
        bf = bp.current()
        if bf is None:
            return None
        anim = self.animator.animation
        dx, dy = bp.head_point(anim.name if anim else "", self.facing_left, anim.view if anim else "side")
        ax = self.x + dx
        ay = self.world.floor_y - 1 - round(self.lift) + dy
        return bf, ax - (bf.ax - bf.ox), ay - (bf.ay - bf.oy)

    def _render(self) -> None:
        # av/koşu sırasında pencere tıklama almaz: pencere duran imlecin üstüne binerse Mutter imleç odağını
        # eski pencerede tutabiliyor (bkz. HANDOFF 2e)
        self.window.set_click_through(bool(getattr(self.policy, "passive", False)))
        self.window.show_frame(self.animator.current_frame, self.x, self.world.floor_y - round(self.lift),
                               self._balloon_arg())

    def _schedule(self) -> None:
        act = self.action
        wait = self.animator.ms_to_next()
        if act is not None and act.duration_s is not None:
            wait = min(wait, max(1, int((act.duration_s - self._action_elapsed) * 1000)))
        if self.balloons is not None:
            b = self.balloons.ms_to_next()
            if b is not None:
                wait = min(wait, b)
        # policy kesinti isteyebilir (kullanıcı döndü vb.): en geç 250 ms'de bir bak
        if self.dragging or self.lift > 0:
            wait = min(wait, 16)
        elif self.animator.moving:
            wait = min(wait, self.move_tick_ms)
        self._timer.start(max(10, min(wait, 250)))
