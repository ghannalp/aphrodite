"""Normal çalışma: her şeyi bağlar (pencere, kedi, beyin, tepsi, kayıt, boşta izleyici)."""
from __future__ import annotations

import logging
import random
import time
import signal
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication

from . import autostart, i18n, persist
from .balloons import BalloonDirector, BalloonPlayer, load_balloons
from .brain import Brain
from .cat import Cat
from .idle import IdleWatcher
from .journal import Journal
from .minigame import Inventory, Scene, load_parts
from .minigamewin import MiniGameWindow
from .panel import StatusPanel
from .showcase import Showcase
from .props import WATER_GAP, Bowls, Litter, clamp_drag, snap_free, layout_ok, litter_info, palettes, positions
from .propwin import BowlViews, LitterView, RefillViews
from .needs import HUNGER_RISE, THIRST_RISE, Needs, catch_up, tick as needs_tick
from .sprites import load_library
from .tray import Tray
from .window import CatWindow
from .winflags import ab
from .world import World

ASSETS = Path(__file__).resolve().parent.parent / "assets"
RUN_SH = Path(__file__).resolve().parents[2] / "run.sh"


def launcher() -> Path:
    """What "Start on login" should run: the installed binary when packaged, run.sh from a source checkout."""
    return Path(sys.executable) if getattr(sys, "frozen", False) else RUN_SH
SAVE_EVERY_MS = 60_000


DEMO_RATE = 40.0   # --demo: açlık/susuzluk bu kat hızlı artar (≈1 dk içinde kaba gider)


EAT_KIND = {"stand_to_eat": "food", "eat": "food", "eat_to_stand": "food",
            "stand_to_drink": "water", "drink": "water", "drink_to_stand": "water"}

def layer_mode_for(anim: str):
    """Sandviç (arka < kedi < ön): yalnız kapta yeme/içme ve kum kabı kullanımında; aksi hâlde kedi kapların arkasından geçer."""
    if anim.startswith("litter") and anim != "litter_hooded_wait":
        return ("litter", None)
    kind = EAT_KIND.get(anim)
    return ("eat", kind) if kind else ("behind", None)


def run(seconds: int = 0, state_path: Path | None = None, demo: bool = False, game: str = "", move_hz: float = 0.0, hungry: bool = False) -> int:
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)   # gizliyken kapanmasın
    state_path = state_path or persist.default_path()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(state_path.with_name("aphrodite.lock")))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        logging.error("Afrodit is already running.")
        return 1

    world = World.from_screen(QGuiApplication.primaryScreen())
    library = load_library(ASSETS)
    state = persist.load_state(state_path)
    x = state["x"] if state["x"] is not None else (world.left + world.right) // 2
    window = CatWindow()
    needs = Needs(**state["needs"])
    if demo:
        needs = Needs(energy=0.8, hunger=0.65, thirst=0.7, claws=0.5)
    elif state.get("saved_at") is not None:   # uygulama kapalıyken geçen süre
        needs = catch_up(needs, time.time() - state["saved_at"])
    if hungry:   # test: çok aç ve enerjik, kaplar dolu, kedi kaplardan uzakta -> birkaç saniye içinde mama kabına yürür
        needs = Needs(energy=0.95, hunger=0.95, thirst=0.2, toilet=0.1, claws=0.1)
        x = world.left + 150
    brain = Brain(random.Random(), needs, bounds=(world.left + 56, world.right - 56), x=x,
                  available=set(library))
    brain.facing_left = state["facing"] == "left"
    pals, default_pal = palettes(ASSETS)
    bowls = Bowls.from_dict(state.get("bowls"), world.right - 170, default_pal, [p["id"] for p in pals])
    brain.bowls = bowls
    if demo:
        brain.dwell_scale = 0.1
        bowls.food, bowls.water = 0.0, 1.0   # mama kabı boş: sit_wait_bowl görünsün, sonra tepsiden "Mama koy"
    linfo = litter_info(ASSETS)
    if hungry:
        bowls.food, bowls.water = 1.0, 1.0
        brain.dwell_scale = 0.1
    litter = Litter.from_dict(state.get("litter"), bowls.x - 260, linfo)
    lo_b, hi_b = world.left + 56, world.right - 56
    if not layout_ok(bowls, litter, lo_b, hi_b):   # kayıtlı yerler ekrana sığmıyor (çözünürlük değişti) ya da çakışıyor: varsayılan
        bowls.x, bowls.water_dx = world.right - 170, WATER_GAP
        litter.x = bowls.x - 260
        bowls.clamp(lo_b, hi_b)
        litter.clamp(lo_b, hi_b)
    brain.litter = litter
    if demo:
        brain.needs.toilet = 0.7
    views = BowlViews(ASSETS, bowls, world.floor_y)
    lview = LitterView(ASSETS, litter, world.floor_y)
    journal = Journal(state.get("first_run"), state.get("daily"))
    bags = Inventory.from_dict(state.get("bags"))
    mg_parts = load_parts(ASSETS, [p["id"] for p in pals], [p["id"] for p in linfo["palettes"]])
    mg_win: list = []   # açık mini oyun penceresi (en fazla bir)

    sc_active = [False]   # vitrin: ihtiyaçlar donar, günlük tutulmaz

    def on_tick(dt: float, st: str) -> None:
        if sc_active[0]:
            return
        brain.needs = needs_tick(brain.needs, dt, st, 120.0 if demo else 1.0)
        if demo:
            n = brain.needs
            n.hunger = min(0.95, n.hunger + (DEMO_RATE - 1) * HUNGER_RISE * dt)
            n.thirst = min(0.95, n.thirst + (DEMO_RATE - 1) * THIRST_RISE * dt)

    cat = Cat(library, world, window, brain, x, on_tick=on_tick)
    if move_hz > 0:
        cat.move_tick_ms = max(10, round(1000 / move_hz))
    cat.balloons = BalloonPlayer(load_balloons(ASSETS))
    director = BalloonDirector(cat.balloons)
    showcase = Showcase(cat, brain)

    def on_grab_cat() -> None:
        if showcase.active:
            showcase.stop()
        director.on_grabbed()

    cat.on_grab = on_grab_cat
    brain.on_alert = lambda: director.trigger("exclaim", user=True)
    def on_cat_clicked() -> None:
        if showcase.active:
            showcase.stop()   # herhangi bir tıklama vitrini bitirir
            return
        director.on_clicked()
        brain.on_pet(time.monotonic())

    window.clicked.connect(on_cat_clicked)

    i18n.set_lang(state.get("lang") if isinstance(state.get("lang"), str) else i18n.DEFAULT_LANG)
    panel = StatusPanel(brain, journal, library, state.get("panel_theme") or "retro")
    pp = state.get("panel_pos")
    if isinstance(pp, list) and len(pp) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in pp):
        panel.saved_pos = (pp[0], pp[1])
    if state.get("panel_minimal") is True:
        panel.set_minimal(True)

    layer_mode: list = [None]

    def apply_layers(anim: str) -> None:
        mode = layer_mode_for(anim)
        views.set_active(mode[1])
        if mode == layer_mode[0]:
            return   # aynı kip: yeniden dizme yok (titreme/öne alma yok)
        layer_mode[0] = mode
        if mode[0] == "behind":
            window.raise_()
            lview.raise_all()
            views.raise_all()
            return
        window.raise_()
        if mode[0] == "litter":
            lview.raise_front()
        else:
            views.raise_front()

    def restack() -> None:
        """Pencereler eşlendikten sonra (raise eşlenmemiş pencerede etkisiz) sırayı yeniden kur."""
        layer_mode[0] = None
        apply_layers(cat.action.anim if cat.action else "")

    def restack_soon() -> None:
        for ms in (500, 1500):
            QTimer.singleShot(ms, restack)

    def on_action(act, _x) -> None:
        panel.set_current_anim(act.anim)
        director.on_action(act.anim, brain.needs, brain.stats)
        if not sc_active[0]:
            journal.on_anim(act.anim)
        apply_layers(act.anim)
        if act.anim in ("stand_to_eat", "eat", "eat_to_stand", "stand_to_drink", "drink", "drink_to_stand", "sit_wait_bowl"):
            views.refresh()   # kap doluluğu değişti (az sayıda eylemde; her karede değil)
        if act.anim.startswith("litter"):
            lview.refresh()   # kum kabı: flip/used/wobble

    cat.on_action = on_action

    drag0: dict[str, int] = {}   # sürükleme başında eşyanın x'i

    def move_prop(kind: str, x: int) -> None:
        if kind == "litter":
            litter.x = x
            lview.refresh()
        else:
            bowls.set_bowl_x(kind, x)
            views.refresh()

    def prop_drag(ev: str, kind: str, dx: int) -> None:
        if kind == "litter" and brain.state.startswith("litter"):
            return   # kedi kum kabının içinde/üstünde: taşınmaz
        if ev == "begin":
            drag0[kind] = positions(bowls, litter)[kind]
        elif ev == "move" and kind in drag0:
            move_prop(kind, clamp_drag(kind, drag0[kind] + dx, positions(bowls, litter), lo_b, hi_b))
        elif ev == "end" and kind in drag0:
            start = drag0.pop(kind)
            pos = positions(bowls, litter)
            move_prop(kind, snap_free(kind, pos[kind], pos, lo_b, hi_b, start))   # çakışıyorsa en yakın boş yere
            brain.on_prop_moved(kind)
            save()

    views.drag_hook = prop_drag
    lview.drag_hook = prop_drag

    def save() -> None:
        n = brain.needs
        persist.save_state(state_path, {
            "needs": {"energy": n.energy, "hunger": n.hunger, "thirst": n.thirst, "toilet": n.toilet,
                      "mood": n.mood, "claws": n.claws},
            "needs_version": persist.NEEDS_VERSION, "saved_at": time.time(),
            "x": cat.x, "facing": "left" if cat.facing_left else "right",
            "bowls": bowls.to_dict(), "litter": litter.to_dict(), "panel_theme": panel.theme, "lang": i18n.get_lang(), "panel_minimal": panel.minimal, "panel_pos": list(panel.saved_pos) if panel.saved_pos else None, "bags": bags.to_dict(), **journal.to_dict()})

    idle = IdleWatcher()
    idle.idle_changed.connect(brain.user_idle)

    tray = Tray(autostart.is_enabled(), palettes=pals, palette=bowls.palette,
                litter=linfo, litter_type=litter.type, litter_palette=litter.palette, panel_theme=panel.theme, panel_minimal=panel.minimal)
    def toggle_visible(show: bool) -> None:
        if not show:
            showcase.stop()
        if show:
            refill.enabled = True
            views.show()
            lview.show()
            cat.resume()
            views.show_front()
            lview.show_front()
            restack()
            restack_soon()
        else:
            cat.pause()
            refill.enabled = False
            refill.hide()
            views.hide()
            lview.hide()

    tray.toggle_visible.connect(toggle_visible)
    tray.toggle_sleep.connect(lambda on: (showcase.stop(), brain.set_manual_sleep(on)))

    def fill_now(kind: str) -> None:
        """Dolum anı (animasyonun `fill_at` karesi ya da animasyonsuz hâl): kap dolar / kum temizlenir."""
        if kind == "litter":
            litter.clean()
            lview.refresh()
            return
        bowls.fill(kind)
        views.refresh()
        brain.on_refill(kind)

    refill = RefillViews(ASSETS, bowls, litter, world.floor_y, fill_now)
    if "noprops" in ab():   # teşhis (APHRODITE_AB): yalnız kedi penceresi
        for o in (views, lview):
            o.show = o.show_front = o.refresh = o.raise_front = o.raise_all = lambda *a, **k: None
        refill.play = lambda *a, **k: None

    def feed(kind: str) -> None:
        refill.play(kind)

    def set_palette(pid: str) -> None:
        bowls.palette = pid
        views.refresh()
        save()

    def litter_cfg(**kw) -> None:
        for k, v in kw.items():
            setattr(litter, k, v)
        lview.refresh()
        save()

    def clean_litter() -> None:
        refill.play("litter")

    def play_game(kind: str) -> None:
        """Mini oyun sahnesi (mama / su / kum); varlık yoksa hızlı doldurmaya düşer."""
        if mg_win:
            return
        if mg_parts is None:
            feed(kind) if kind != "litter" else clean_litter()
            return
        sc = Scene(mg_parts, kind, level=bowls.level(kind) if kind != "litter" else 0.0, sand=litter.sand,
                   used=litter.state != "clean", inv=bags, bowl_pal=bowls.palette, litter_pal=litter.palette)
        win = MiniGameWindow(mg_parts, sc, QGuiApplication.primaryScreen().geometry())
        win.finished.connect(game_done)
        mg_win.append(win)
        win.start()

    def game_done(sc) -> None:
        """Sahne nasıl kapanırsa kapansın yapılan ilerleme korunur (kap seviyesi, alınan topaklar, kullanılan paket)."""
        win = mg_win.pop() if mg_win else None
        if win is not None:
            win.deleteLater()
        sc.apply_inventory()
        if sc.kind == "litter":
            litter.sand = sc.level
            if not sc.clumps:        # tüm topaklar alındı (küreğe yüklü olan da)
                fill_now("litter")
            lview.refresh()
        elif sc.level > sc.level0 + 1e-6:
            if sc.level >= 1.0:
                fill_now(sc.kind)
            else:
                setattr(bowls, sc.kind, sc.level)
                views.refresh()
                brain.on_refill(sc.kind)
        save()

    def show_status() -> None:
        if panel.isVisible():
            panel.close_panel()
            return
        if panel.minimal:          # tepsi tıklaması yalnız tam paneli açar (şerit kalkar)
            panel.set_minimal(False)
            tray.act_panel_min.setChecked(False)
            save()
        panel.show_panel()

    tray.feed_requested.connect(feed)

    def fill_all() -> None:
        """Mama + su + kum temizliği tek tıkla; animasyonlar üst üste binmesin diye 0,9 sn arayla."""
        feed("food")
        QTimer.singleShot(900, lambda: feed("water"))
        QTimer.singleShot(1800, clean_litter)
    tray.fill_all_requested.connect(fill_all)

    def showcase_toggle() -> None:
        if showcase.active:
            showcase.stop()
        else:
            showcase.start()

    def showcase_label(name: str, group: str, n: int, total: int) -> None:
        logging.getLogger(__name__).info("showcase %d/%d [%s] %s", n, total, group, name)
        tray.icon.setToolTip(i18n.tr("tray.tip_showcase", n=n, total=total, name=name, group=group))

    showcase.on_name = showcase_label
    showcase.on_change = lambda on: (sc_active.__setitem__(0, on), tray.set_showcase(on))
    tray.showcase_toggled.connect(showcase_toggle)
    tray.game_requested.connect(play_game)
    def panel_theme(name: str) -> None:
        panel.set_theme(name)
        save()
        if panel.isVisible():
            panel.adjustSize()
    tray.panel_theme_changed.connect(panel_theme)

    def change_language(code: str) -> None:
        i18n.set_lang(code)
        tray.retranslate()
        panel.retranslate()
        save()
    panel.language_requested.connect(change_language)
    tray.retranslate()   # kayıtlı dil tepsi menüsüne uygulansın

    def panel_minimal(on: bool) -> None:
        panel.set_minimal(on)
        save()
    tray.panel_minimal_changed.connect(panel_minimal)

    def panel_minimal_from_panel(on: bool) -> None:
        tray.act_panel_min.blockSignals(True)
        tray.act_panel_min.setChecked(on)
        tray.act_panel_min.blockSignals(False)
        save()
    panel.minimal_changed.connect(panel_minimal_from_panel)
    panel.feed_requested.connect(feed)
    panel.moved.connect(save)
    tray.palette_changed.connect(set_palette)
    tray.status_requested.connect(show_status)
    tray.litter_type_changed.connect(lambda t: litter_cfg(type=t))
    tray.litter_palette_changed.connect(lambda p: litter_cfg(palette=p))
    tray.litter_clean_requested.connect(clean_litter)
    panel.litter_requested.connect(clean_litter)

    def set_autostart(on: bool) -> None:
        autostart.enable(launcher()) if on else autostart.disable()

    tray.autostart_changed.connect(set_autostart)

    def quit_app() -> None:
        save()
        app.quit()

    tray.quit_requested.connect(quit_app)
    if not tray.show():
        logging.warning("No system tray; the menu will be unavailable")

    saver = QTimer()
    saver.timeout.connect(save)
    saver.start(SAVE_EVERY_MS)
    signal.signal(signal.SIGINT, lambda *_: quit_app())
    sig = QTimer()   # Python'un Ctrl+C'yi görebilmesi için
    sig.timeout.connect(lambda: None)
    sig.start(1000)
    if seconds:
        QTimer.singleShot(seconds * 1000, quit_app)

    lview.show()
    views.show()          # sıra: arka katman → kedi → ön katman (kedinin burnu kaseye girer)
    cat.start()
    views.show_front()
    lview.show_front()
    apply_layers(cat.action.anim if cat.action else "")
    restack_soon()
    idle.start()
    if game in ("food", "water", "litter"):   # --game: açılışta sahneyi aç (deneme)
        QTimer.singleShot(1500, lambda: play_game(game))
    code = app.exec()
    lock.unlock()
    return code
