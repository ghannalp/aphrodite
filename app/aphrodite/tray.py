"""Sistem tepsisi simgesi ve menüsü."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QPoint, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .panelthemes import THEMES

ICON = Path(__file__).resolve().parent.parent / "assets" / "tray_icon.png"


def placeholder_icon() -> QIcon:
    """Yer tutucu: koyu zemin üstünde turuncu kedi kafası (stüdyodan gerçek simge gelince tray_icon.png olur)."""
    if ICON.exists():
        return QIcon(str(ICON))
    img = QImage(32, 32, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    p = QPainter(img)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(224, 150, 80))
    p.drawEllipse(4, 8, 24, 20)
    p.drawPolygon([QPoint(5, 14), QPoint(6, 2), QPoint(14, 9)])
    p.drawPolygon([QPoint(27, 14), QPoint(26, 2), QPoint(18, 9)])
    p.setBrush(QColor(40, 30, 40))
    p.drawEllipse(10, 15, 3, 4)
    p.drawEllipse(19, 15, 3, 4)
    p.end()
    return QIcon(QPixmap.fromImage(img))


SHOWCASE_START, SHOWCASE_STOP = "Show all animations", "Stop showcase"


class Tray(QObject):
    toggle_visible = Signal(bool)    # True = göster
    toggle_sleep = Signal(bool)      # True = uyut
    autostart_changed = Signal(bool)
    quit_requested = Signal()
    status_requested = Signal()
    feed_requested = Signal(str)     # "food" | "water" (hızlı doldur)
    game_requested = Signal(str)     # "food" | "water" | "litter" (mini oyun)
    palette_changed = Signal(str)    # palet kimliği
    litter_type_changed = Signal(str)      # "open" | "hooded"
    litter_palette_changed = Signal(str)   # kum kabı paleti
    litter_clean_requested = Signal()
    panel_theme_changed = Signal(str)      # "retro" | "diary" | "card"
    fill_all_requested = Signal()          # "Fill all"
    showcase_toggled = Signal()            # "Show all animations" / "Stop showcase"
    panel_minimal_changed = Signal(bool)   # panel sağ kenara gizlensin

    def __init__(self, autostart_on: bool, parent: QObject | None = None,
                 palettes: list[dict] | None = None, palette: str = "",
                 litter: dict | None = None, litter_type: str = "", litter_palette: str = "", panel_theme: str = "retro", panel_minimal: bool = False) -> None:
        super().__init__(parent)
        self.icon = QSystemTrayIcon(placeholder_icon(), self)
        self.icon.setToolTip("Afrodit")
        self.menu = QMenu()
        self.act_visible = QAction("Hide", self.menu)
        self.act_sleep = QAction("Put to sleep", self.menu)
        self.act_auto = QAction("Start on login", self.menu)
        self.act_auto.setCheckable(True)
        self.act_auto.setChecked(autostart_on)
        self.act_quit = QAction("Quit", self.menu)
        self.act_status = QAction("Status", self.menu)
        self.act_food = QAction("Food", self.menu)           # hızlı doldur: animasyonla anında
        self.act_water = QAction("Water", self.menu)
        self.act_litter_clean = QAction("Clean litter", self.menu)
        self.act_fill_all = QAction("Fill all", self.menu)
        self.act_game_food = QAction("Give food…", self.menu)    # mini oyun
        self.act_game_water = QAction("Give water…", self.menu)
        self.act_game_litter = QAction("Clean litter…", self.menu)
        self.menu.addAction(self.act_status)
        for a in (self.act_game_food, self.act_game_water, self.act_game_litter):
            self.menu.addAction(a)
        self.quick_menu = self.menu.addMenu("Quick fill")
        for a in (self.act_fill_all, self.act_food, self.act_water, self.act_litter_clean):
            self.quick_menu.addAction(a)
        self.palette_menu = self.menu.addMenu("Bowl color")
        self.palette_group = QActionGroup(self.palette_menu)
        self.palette_actions: dict[str, QAction] = {}
        for p in palettes or []:
            a = QAction(p["name"], self.palette_menu)
            a.setCheckable(True)
            a.setChecked(p["id"] == palette)
            self.palette_group.addAction(a)
            self.palette_menu.addAction(a)
            self.palette_actions[p["id"]] = a
            a.triggered.connect(lambda _=False, pid=p["id"]: self.palette_changed.emit(pid))
        self.palette_menu.setEnabled(bool(palettes))
        info = litter or {"types": [], "palettes": []}
        self.litter_menu = self.menu.addMenu("Litter box")
        self.litter_actions: dict[str, QAction] = {}
        self.litter_palette_actions: dict[str, QAction] = {}
        for items, cur, sig, store in ((info["types"], litter_type, self.litter_type_changed, self.litter_actions),
                                       (info["palettes"], litter_palette, self.litter_palette_changed, self.litter_palette_actions)):
            if store is self.litter_palette_actions:
                self.litter_menu.addSeparator()
            group = QActionGroup(self.litter_menu)
            for it in items:
                a = QAction(it.get("name", it["id"]), self.litter_menu)
                a.setCheckable(True)
                a.setChecked(it["id"] == cur)
                group.addAction(a)
                self.litter_menu.addAction(a)
                store[it["id"]] = a
                a.triggered.connect(lambda _=False, i=it["id"], s=sig: s.emit(i))
            setattr(self, "_grp%d" % len(store), group)   # grup nesneleri yaşasın
        self.litter_menu.setEnabled(bool(info["types"]))
        self.theme_menu = self.menu.addMenu("Panel style")
        self.theme_actions: dict[str, QAction] = {}
        self._theme_group = QActionGroup(self.theme_menu)
        for tid, name in THEMES:
            a = QAction(name, self.theme_menu)
            a.setCheckable(True)
            a.setChecked(tid == panel_theme)
            self._theme_group.addAction(a)
            self.theme_menu.addAction(a)
            self.theme_actions[tid] = a
            a.triggered.connect(lambda _=False, i=tid: self.panel_theme_changed.emit(i))
        self.act_panel_min = QAction("Panel: tuck into edge (minimal)", self.menu)
        self.act_panel_min.setCheckable(True)
        self.act_panel_min.setChecked(panel_minimal)
        self.act_panel_min.toggled.connect(self.panel_minimal_changed)
        self.menu.addAction(self.act_panel_min)
        self.act_showcase = QAction(SHOWCASE_START, self.menu)
        self.act_showcase.triggered.connect(self.showcase_toggled)
        self.menu.addAction(self.act_showcase)
        self.menu.addSeparator()
        for a in (self.act_visible, self.act_sleep, self.act_auto):
            self.menu.addAction(a)
        self.menu.addSeparator()
        self.menu.addAction(self.act_quit)
        self._visible, self._sleeping = True, False
        self.act_visible.triggered.connect(self._on_visible)
        self.act_sleep.triggered.connect(self._on_sleep)
        self.act_auto.toggled.connect(self.autostart_changed)
        self.act_quit.triggered.connect(self.quit_requested)
        self.act_status.triggered.connect(self.status_requested)
        self.act_fill_all.triggered.connect(self.fill_all_requested)
        self.act_food.triggered.connect(lambda: self.feed_requested.emit("food"))
        self.act_water.triggered.connect(lambda: self.feed_requested.emit("water"))
        self.act_litter_clean.triggered.connect(self.litter_clean_requested)
        self.act_game_food.triggered.connect(lambda: self.game_requested.emit("food"))
        self.act_game_water.triggered.connect(lambda: self.game_requested.emit("water"))
        self.act_game_litter.triggered.connect(lambda: self.game_requested.emit("litter"))
        self.icon.setContextMenu(self.menu)

    def set_showcase(self, on: bool) -> None:
        self.act_showcase.setText(SHOWCASE_STOP if on else SHOWCASE_START)
        if not on:
            self.icon.setToolTip("Afrodit")

    def _on_visible(self) -> None:
        self._visible = not self._visible
        self.act_visible.setText("Hide" if self._visible else "Show")
        self.toggle_visible.emit(self._visible)

    def _on_sleep(self) -> None:
        self._sleeping = not self._sleeping
        self.act_sleep.setText("Wake up" if self._sleeping else "Put to sleep")
        self.toggle_sleep.emit(self._sleeping)

    def show(self) -> bool:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False
        self.icon.show()
        return True
