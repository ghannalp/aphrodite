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

from . import autostart, persist
from .brain import Brain
from .cat import Cat
from .idle import IdleWatcher
from .needs import Needs, catch_up, tick as needs_tick
from .sprites import load_library
from .tray import Tray
from .window import CatWindow
from .world import World

ASSETS = Path(__file__).resolve().parent.parent / "assets"
RUN_SH = Path(__file__).resolve().parents[2] / "run.sh"
SAVE_EVERY_MS = 60_000


def run(seconds: int = 0, state_path: Path | None = None) -> int:
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)   # gizliyken kapanmasın
    state_path = state_path or persist.default_path()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(state_path.with_name("aphrodite.lock")))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        logging.error("Afrodit zaten çalışıyor.")
        return 1

    world = World.from_screen(QGuiApplication.primaryScreen())
    library = load_library(ASSETS)
    state = persist.load_state(state_path)
    x = state["x"] if state["x"] is not None else (world.left + world.right) // 2
    window = CatWindow()
    needs = Needs(**state["needs"])
    if state.get("saved_at") is not None:   # uygulama kapalıyken geçen süre
        needs = catch_up(needs, time.time() - state["saved_at"])
    brain = Brain(random.Random(), needs, bounds=(world.left + 56, world.right - 56), x=x,
                  available=set(library))
    brain.facing_left = state["facing"] == "left"

    def on_tick(dt: float, st: str) -> None:
        brain.needs = needs_tick(brain.needs, dt, st)

    cat = Cat(library, world, window, brain, x, on_tick=on_tick)

    def save() -> None:
        n = brain.needs
        persist.save_state(state_path, {
            "needs": {"energy": n.energy, "hunger": n.hunger, "thirst": n.thirst, "toilet": n.toilet,
                      "mood": n.mood, "claws": n.claws},
            "needs_version": persist.NEEDS_VERSION, "saved_at": time.time(),
            "x": cat.x, "facing": "left" if cat.facing_left else "right"})

    idle = IdleWatcher()
    idle.idle_changed.connect(brain.user_idle)

    tray = Tray(autostart.is_enabled())
    tray.toggle_visible.connect(lambda show: cat.resume() if show else cat.pause())
    tray.toggle_sleep.connect(brain.set_manual_sleep)

    def set_autostart(on: bool) -> None:
        autostart.enable(RUN_SH) if on else autostart.disable()

    tray.autostart_changed.connect(set_autostart)

    def quit_app() -> None:
        save()
        app.quit()

    tray.quit_requested.connect(quit_app)
    if not tray.show():
        logging.warning("Sistem tepsisi yok; menü kullanılamayacak")

    saver = QTimer()
    saver.timeout.connect(save)
    saver.start(SAVE_EVERY_MS)
    signal.signal(signal.SIGINT, lambda *_: quit_app())
    sig = QTimer()   # Python'un Ctrl+C'yi görebilmesi için
    sig.timeout.connect(lambda: None)
    sig.start(1000)
    if seconds:
        QTimer.singleShot(seconds * 1000, quit_app)

    cat.start()
    idle.start()
    code = app.exec()
    lock.unlock()
    return code
