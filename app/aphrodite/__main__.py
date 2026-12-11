"""Başlatıcı:  python -m aphrodite [--demo]   (çalışma klasörü app/)"""
from __future__ import annotations

import argparse
import logging
import os
import signal
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from .brain import Action  # noqa: E402
from .cat import Cat  # noqa: E402
from .sprites import load_library  # noqa: E402
from .window import CatWindow  # noqa: E402
from .world import World  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"


class PacingPolicy:
    """Adım 5 denemesi: ekranın altında sağa-sola yürür, kenarda `turn` oynar."""

    def __init__(self, world: World, x: int) -> None:
        self.lo, self.hi = world.left + 56, world.right - 56
        self.x, self.left = x, False
        self._queue: list[Action] = []

    def next_action(self, _now: float) -> Action:
        if self._queue:
            return self._queue.pop(0)
        target = self.lo if self.left else self.hi
        walk = Action("walk", None, target, self.left)
        turn = Action("turn", None, None, self.left)
        self.left = not self.left
        self._queue = [turn]
        return walk


DEMO_DWELL_SCALE = 0.1   # --demo: bekleme süreleri onda bire
DEMO_CLAWS_SPEED = 120.0  # --demo: tırnak ~dakikalar içinde uzar


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="aphrodite")
    ap.add_argument("--demo", action="store_true", help="run with the brain and log clicks (exits after --seconds)")
    ap.add_argument("--pace", action="store_true", help="walking test without the brain")
    ap.add_argument("--log", default="/tmp/aphrodite-demo.log", help="diagnostic log file (clicks, mouse, actions)")
    ap.add_argument("--verbose", action="store_true", help="also log to the terminal (default: warnings only; demo logs go to the file)")
    ap.add_argument("--seconds", type=int, default=0, help="quit after this many seconds (0 = never)")
    ap.add_argument("--game", choices=("food", "water", "litter"), default="", help="open a mini game on start (for testing)")
    ap.add_argument("--move-hz", type=float, default=0.0, help="update rate while walking/running (default ~25; lower = less CPU, bigger steps)")
    ap.add_argument("--hungry", action="store_true", help="test: start very hungry, bowls full, cat far away: she walks to the food bowl within seconds (for testing bowl dragging)")
    ap.add_argument("--install", action="store_true", help="packaged build: copy to ~/.local/bin and add an app-menu entry, then exit")
    ap.add_argument("--uninstall", action="store_true", help="packaged build: remove what --install added (add --purge to also delete settings)")
    ap.add_argument("--purge", action="store_true", help="with --uninstall: also delete ~/.config/aphrodite")
    args = ap.parse_args(argv)
    if args.install or args.uninstall:
        from . import install
        return install.install() if args.install else install.uninstall(args.purge)
    if args.demo:   # beyin + kaplar + tepsi: normal uygulama, hızlandırılmış ihtiyaçlarla (kayıt dosyası XDG_CONFIG_HOME'a göre)
        logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(asctime)s %(name)s: %(message)s")
        from .app import run
        return run(args.seconds, demo=True, game=args.game, move_hz=args.move_hz, hungry=args.hungry)
    if not (args.demo or args.pace):
        logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(asctime)s %(name)s: %(message)s")
        from .app import run
        return run(args.seconds, game=args.game, move_hz=args.move_hz, hungry=args.hungry)
    # Terminale akan günlük, Claude'un terminal panelini meşgul eder: demo kaydı yalnız dosyaya gider (--verbose: terminale de)
    handlers = [logging.FileHandler(args.log, mode="w", encoding="utf-8")] + ([logging.StreamHandler()] if args.verbose else [])
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s", handlers=handlers)

    app = QApplication(sys.argv[:1])
    world = World.from_screen(QGuiApplication.primaryScreen())
    library = load_library(ASSETS)
    window = CatWindow()
    x = (world.left + world.right) // 2
    policy = PacingPolicy(world, x)
    if args.pace:
        on_tick, idle = None, None
    else:
        import random
        from .brain import Brain
        from .idle import IdleWatcher
        from .needs import Needs, tick as needs_tick
        brain = Brain(random.Random(), Needs(energy=0.8, claws=0.5) if args.demo else Needs(), bounds=(world.left + 56, world.right - 56), x=x,
                  available=set(library))
        if args.demo:
            brain.dwell_scale = DEMO_DWELL_SCALE   # bekleme süreleri kısa: durumlar hızla döner
        policy = brain
        idle = IdleWatcher()
        idle.idle_changed.connect(brain.user_idle)

        def on_tick(dt, state):
            brain.needs = needs_tick(brain.needs, dt, state, DEMO_CLAWS_SPEED if args.demo else 1.0)
    cat = Cat(library, world, window, policy, x, on_tick=on_tick)
    if idle is not None:
        idle.start()
    logging.info("platform=%s zemin=%d sol=%d sağ=%d", QGuiApplication.platformName(), world.floor_y,
                 world.left, world.right)
    if args.demo or args.pace:
        window.clicked.connect(lambda: logging.info("kediye tıklandı"))
    if args.demo or args.pace:
        window.entered.connect(lambda: logging.info("fare kedinin üstüne girdi"))
        window.left.connect(lambda: logging.info("fare kediden çıktı"))
        window.drag_started.connect(lambda: logging.info("sürükleme başladı"))
        window.drag_started.connect(lambda: logging.info("sürükleme başladı pencere=%s", window.geometry().getRect()))
        window.dropped.connect(lambda p: logging.info("bırakıldı %d,%d pencere=%s x=%d", p.x(), p.y(),
                                                      window.geometry().getRect(), cat.x))
        cat.on_landed = lambda: logging.info("yere indi pencere=%s x=%d", window.geometry().getRect(), cat.x)
        cat.on_action = lambda a, cx: logging.info("eylem %s süre=%s hedef=%s sol=%s x=%d pencere=%s", a.anim,
                                                   a.duration_s, a.move_to_x, a.facing_left, cx,
                                                   window.geometry().getRect())
    cat.start()
    logging.info("pencere=%s", window.geometry().getRect())

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    tick = QTimer()  # Python'un Ctrl+C'yi görebilmesi için
    tick.start(500)
    tick.timeout.connect(lambda: None)
    if args.seconds:
        QTimer.singleShot(args.seconds * 1000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
