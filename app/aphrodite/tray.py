"""Sistem tepsisi simgesi ve menüsü."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QPoint, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .i18n import tr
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
        self.act_visible = QAction(tr("tray.hide"), self.menu)
        self.act_sleep = QAction(tr("tray.sleep"), self.menu)
        self.act_auto = QAction(tr("tray.autostart"), self.menu)
        self.act_auto.setCheckable(True)
        self.act_auto.setChecked(autostart_on)
        self.act_quit = QAction(tr("tray.quit"), self.menu)
        self.act_status = QAction(tr("tray.status"), self.menu)
        self.act_food = QAction(tr("tray.food"), self.menu)           # hızlı doldur: animasyonla anında
        self.act_water = QAction(tr("tray.water"), self.menu)
        self.act_litter_clean = QAction(tr("tray.litter_clean"), self.menu)
        self.act_fill_all = QAction(tr("tray.fill_all"), self.menu)
        self.act_game_food = QAction(tr("tray.game_food"), self.menu)    # mini oyun
        self.act_game_water = QAction(tr("tray.game_water"), self.menu)
        self.act_game_litter = QAction(tr("tray.game_litter"), self.menu)
        self.menu.addAction(self.act_status)
        for a in (self.act_game_food, self.act_game_water, self.act_game_litter):
            self.menu.addAction(a)
        self.quick_menu = self.menu.addMenu(tr("tray.quick"))
        for a in (self.act_fill_all, self.act_food, self.act_water, self.act_litter_clean):
            self.quick_menu.addAction(a)
        self.palette_menu = self.menu.addMenu(tr("tray.bowl_color"))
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
        self.litter_menu = self.menu.addMenu(tr("tray.litter_box"))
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
        self.theme_menu = self.menu.addMenu(tr("tray.panel_style"))
        self.theme_actions: dict[str, QAction] = {}
        self._theme_group = QActionGroup(self.theme_menu)
        for tid, name in THEMES:
            a = QAction(tr(name), self.theme_menu)
            a.setCheckable(True)
            a.setChecked(tid == panel_theme)
            self._theme_group.addAction(a)
            self.theme_menu.addAction(a)
            self.theme_actions[tid] = a
            a.triggered.connect(lambda _=False, i=tid: self.panel_theme_changed.emit(i))
        self.act_panel_min = QAction(tr("tray.panel_min"), self.menu)
        self.act_panel_min.setCheckable(True)
        self.act_panel_min.setChecked(panel_minimal)
        self.act_panel_min.toggled.connect(self.panel_minimal_changed)
        self.menu.addAction(self.act_panel_min)
        self.act_showcase = QAction(tr("tray.showcase"), self.menu)
        self.act_showcase.triggered.connect(self.showcase_toggled)
        self.menu.addAction(self.act_showcase)
        self.menu.addSeparator()
        for a in (self.act_visible, self.act_sleep, self.act_auto):
            self.menu.addAction(a)
        self.menu.addSeparator()
        self.menu.addAction(self.act_quit)
        self._visible, self._sleeping, self._showcase = True, False, False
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

    def retranslate(self) -> None:
        """Dil değişti: menü metinlerini yeniden yaz (durum bayraklarına göre)."""
        pairs = ((self.act_auto, "tray.autostart"), (self.act_quit, "tray.quit"), (self.act_status, "tray.status"),
                 (self.act_food, "tray.food"), (self.act_water, "tray.water"), (self.act_litter_clean, "tray.litter_clean"),
                 (self.act_fill_all, "tray.fill_all"), (self.act_game_food, "tray.game_food"),
                 (self.act_game_water, "tray.game_water"), (self.act_game_litter, "tray.game_litter"),
                 (self.act_panel_min, "tray.panel_min"))
        for a, k in pairs:
            a.setText(tr(k))
        self.act_visible.setText(tr("tray.hide" if self._visible else "tray.show"))
        self.act_sleep.setText(tr("tray.wake" if self._sleeping else "tray.sleep"))
        self.act_showcase.setText(tr("tray.showcase_stop" if self._showcase else "tray.showcase"))
        self.quick_menu.setTitle(tr("tray.quick"))
        self.palette_menu.setTitle(tr("tray.bowl_color"))
        self.litter_menu.setTitle(tr("tray.litter_box"))
        self.theme_menu.setTitle(tr("tray.panel_style"))
        for tid, name in THEMES:
            self.theme_actions[tid].setText(tr(name))

    def set_showcase(self, on: bool) -> None:
        self._showcase = on
        self.act_showcase.setText(tr("tray.showcase_stop" if on else "tray.showcase"))
        if not on:
            self.icon.setToolTip("Afrodit")

    def _on_visible(self) -> None:
        self._visible = not self._visible
        self.act_visible.setText(tr("tray.hide" if self._visible else "tray.show"))
        self.toggle_visible.emit(self._visible)

    def _on_sleep(self) -> None:
        self._sleeping = not self._sleeping
        self.act_sleep.setText(tr("tray.wake" if self._sleeping else "tray.sleep"))
        self.toggle_sleep.emit(self._sleeping)

    def show(self) -> bool:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False
        self.icon.show()
        return True
