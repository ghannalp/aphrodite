"""Durum paneli temaları. Veri (`PanelData`, `build_data`, `diary_lines`) çizimden ayrıdır; üç görünüm yalnızca
`PanelData` okuyup çizer: "retro" (oyun), "diary" (anı defteri), "card" (karakter kartı)."""
from __future__ import annotations

from .i18n import tr, trn, upper
from dataclasses import dataclass, field

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

THEMES = (("retro", "theme.retro"), ("diary", "theme.diary"), ("card", "theme.card"))   # ikinci alan: i18n anahtarı
DEFAULT_THEME = "retro"
PANEL_W = 300

ICONS = {   # 7×7 piksel simgeler
    "food": [".......", "#######", "#######", ".#####.", "..###..", ".......", "......."],
    "water": ["...#...", "..###..", ".#####.", "#######", "#######", ".#####.", "..###.."],
    "energy": ["...##..", "..##...", ".##....", "#######", "...##..", "..##...", ".##...."],
    "mood": [".##.##.", "#######", "#######", "#######", ".#####.", "..###..", "...#..."],
    "litter": [".......", ".......", "#######", "#.....#", "#.....#", "#######", "......."],
    "claws": ["#.#.#..", "#.#.#..", "#####..", ".###...", ".###...", "..#....", "......."],
    "paw": [".#...#.", "#.#.#.#", ".#...#.", "..###..", ".#####.", ".#####.", "..#.#.."],
}
FIELDS = (("bar.hunger", "hunger", "food", True), ("bar.thirst", "thirst", "water", True), ("bar.energy", "energy", "energy", False),
          ("bar.mood", "mood", "mood", False), ("bar.toilet", "toilet", "litter", True), ("bar.claws", "claws", "claws", True))   # ilk alan: i18n anahtarı


@dataclass
class PanelData:
    hunger: float = 0.0
    thirst: float = 0.0
    energy: float = 0.0
    mood: float = 0.0
    toilet: float = 0.0
    claws: float = 0.0
    activity: str = ""
    band: str = "calm"          # happy | calm | dull
    caught: int = 0
    missed: int = 0
    meals: int = 0
    drinks: int = 0
    litter: int = 0
    days: int = 1
    date: str = ""
    face: QPixmap | None = field(default=None, compare=False)


def build_data(needs, activity: str, band: str, journal, face: QPixmap | None = None) -> PanelData:
    c, m = journal.today_counts()
    return PanelData(needs.hunger, needs.thirst, needs.energy, needs.mood, needs.toilet, needs.claws, activity, band,
                     c, m, journal.meals, journal.drinks, journal.litter, journal.days_together(), journal.date, face)


def danger(d: PanelData, key: str, bad: bool) -> float:
    v = getattr(d, key)
    return v if bad else 1 - v


def diary_lines(d: PanelData) -> list[str]:
    """Anı defteri cümleleri (saf metin)."""
    parts = []
    if d.caught:
        parts.append(trn("diary.hunted", d.caught))
    if d.meals:
        parts.append(trn("diary.ate", d.meals))
    if d.drinks:
        parts.append(trn("diary.drank", d.drinks))
    if d.litter:
        parts.append(trn("diary.litter", d.litter))
    lines = [tr("diary.today", parts=", ".join(parts)) if parts else tr("diary.quiet")]
    if d.thirst >= 0.85:
        lines.append(tr("diary.very_thirsty"))
    elif d.thirst >= 0.6:
        lines.append(tr("diary.thirsty"))
    elif d.hunger >= 0.6:
        lines.append(tr("diary.hungry"))
    elif d.toilet >= 0.6:
        lines.append(tr("diary.toilet"))
    elif d.energy < 0.3:
        lines.append(tr("diary.sleepy"))
    elif d.mood >= 0.6:
        lines.append(tr("diary.good_mood"))
    else:
        lines.append(tr("diary.calm"))
    lines.append(tr("diary.now", activity=d.activity))
    lines.append(tr("diary.days", n=d.days))
    return lines


def card_badges(d: PanelData) -> list[str]:
    b = [tr("badge.day", n=d.days)]
    if d.caught:
        b.append(tr("badge.hunter", n=d.caught))
    if d.hunger < 0.3 and d.thirst < 0.3:
        b.append(tr("badge.full"))
    if d.toilet < 0.3:
        b.append(tr("badge.clean"))
    if d.energy > 0.7:
        b.append(tr("badge.lively"))
    return b


def _icon(p: QPainter, name: str, x: float, y: float, px: float, color: QColor) -> None:
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    for r, row in enumerate(ICONS[name]):
        for c, ch in enumerate(row):
            if ch == "#":
                p.drawRect(QRectF(x + c * px, y + r * px, px, px))


def _mono() -> QFont:
    f = QFont("DejaVu Sans Mono", 8)
    f.setStyleHint(QFont.Monospace)
    return f


def _serif(pt: int = 10, italic: bool = False) -> QFont:
    f = QFont("DejaVu Serif", pt)
    f.setStyleHint(QFont.Serif)
    f.setItalic(italic)
    return f


class ThemeView(QWidget):
    """Tema görünümü taban sınıfı: `set_data` ile veri alır, kendi arka planını `paint_bg` ile çizer."""
    height_px = 280

    def __init__(self) -> None:
        super().__init__()
        self.data = PanelData()
        self.setFixedSize(PANEL_W, self.height_px)
        self.btn_css = ""

    def set_data(self, d: PanelData) -> None:
        if d != self.data or d.face is not self.data.face:
            self.data = d
            self.update()

    def paint_bg(self, p: QPainter, rect: QRectF) -> None:  # pragma: no cover - alt sınıflar
        raise NotImplementedError


class RetroView(ThemeView):
    height_px = 262
    btn_css = ("QPushButton{background:#2b2140;color:#9be8ff;border:2px solid #9be8ff;border-radius:0;padding:3px 6px;"
               "font-family:'DejaVu Sans Mono';font-size:10px}QPushButton:hover{background:#3d2f5c}")

    def paint_bg(self, p, rect) -> None:
        p.fillRect(rect, QColor(0x1b, 0x14, 0x26))
        p.setPen(QPen(QColor(0x9b, 0xe8, 0xff), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(rect.adjusted(1, 1, -1, -1))

    def paintEvent(self, _e) -> None:
        d, p = self.data, QPainter(self)
        p.setFont(_mono())
        cyan, txt = QColor(0x9b, 0xe8, 0xff), QColor(0xee, 0xe6, 0xf6)
        p.setPen(cyan)
        p.drawText(14, 22, tr("retro.title", n=d.days))
        p.fillRect(14, 30, 68, 58, QColor(0x2b, 0x21, 0x40))   # portre kutusu
        p.setPen(QPen(cyan, 2))
        p.drawRect(14, 30, 68, 58)
        if d.face is not None:
            pm = d.face.scaled(62, 52, Qt.KeepAspectRatio, Qt.FastTransformation)
            p.drawPixmap(17 + (62 - pm.width()) // 2, 33 + (52 - pm.height()) // 2, pm)
        p.setPen(txt)
        p.drawText(QRectF(92, 30, PANEL_W - 104, 36), Qt.TextWordWrap, f"> {d.activity}")
        p.setPen(QColor(0xff, 0xd9, 0x66))
        p.drawText(92, 82, f"{tr('retro.hunt')}  ✓{d.caught}  ✗{d.missed}")
        y = 98
        for label, key, icon, bad in FIELDS:
            dg = danger(d, key, bad)
            col = QColor(0x7e, 0xe0, 0x8a) if dg < 0.35 else QColor(0xff, 0xc8, 0x57) if dg < 0.6 else QColor(0xff, 0x6b, 0x6b)
            _icon(p, icon, 14, y - 1, 2, col)
            p.setPen(txt)
            p.drawText(34, y + 10, upper(tr(label))[:8])
            filled = round(getattr(d, key) * 10)
            for i in range(10):
                p.fillRect(QRectF(104 + i * 18, y, 15, 10), col if i < filled else QColor(0x3a, 0x2e, 0x55))
            y += 20
        p.setPen(cyan)
        p.drawText(14, y + 8, tr("retro.totals", m=d.meals, d=d.drinks, l=d.litter))


class DiaryView(ThemeView):
    height_px = 292
    btn_css = ("QPushButton{background:#e8dcc0;color:#4a3a28;border:1px solid #b9a67f;border-radius:3px;padding:4px 8px;"
               "font-family:'DejaVu Serif';font-size:10px}QPushButton:hover{background:#f0e6cf}")

    def paint_bg(self, p, rect) -> None:
        p.setPen(QPen(QColor(0xb9, 0xa6, 0x7f), 1))
        p.setBrush(QColor(0xf4, 0xec, 0xd8))
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)

    def paintEvent(self, _e) -> None:
        d, p = self.data, QPainter(self)
        ink = QColor(0x4a, 0x3a, 0x28)
        p.setPen(ink)
        f = _serif(14)
        f.setBold(True)
        p.setFont(f)
        p.drawText(18, 30, tr("diary.title"))
        p.setFont(_serif(8, True))
        p.setPen(QColor(0x8a, 0x78, 0x58))
        p.drawText(18, 46, d.date)
        p.setPen(QPen(QColor(0xcf, 0xbf, 0x98), 1))
        p.drawLine(18, 54, PANEL_W - 18, 54)
        p.setPen(ink)
        p.setFont(_serif(10))
        text = "\n".join(diary_lines(d))
        p.drawText(QRectF(18, 62, PANEL_W - 36, 150), Qt.TextWordWrap, text)
        x = 18
        for icon, n in (("paw", d.caught), ("food", d.meals), ("water", d.drinks), ("litter", d.litter)):   # küçük sayı simgeleri
            _icon(p, icon, x, 226, 2, QColor(0x8a, 0x6a, 0x3c))
            p.setPen(ink)
            p.setFont(_serif(9))
            p.drawText(x + 18, 240, f"×{n}")
            x += 66


class CardView(ThemeView):
    height_px = 322
    btn_css = ("QPushButton{background:rgba(255,255,255,28);color:#f3eef8;border:1px solid rgba(255,255,255,60);"
               "border-radius:8px;padding:4px 8px;font-size:11px}QPushButton:hover{background:rgba(255,255,255,60)}")

    def paint_bg(self, p, rect) -> None:
        p.setPen(QPen(QColor(255, 255, 255, 50), 1))
        p.setBrush(QColor(0x2a, 0x24, 0x3e))
        p.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)

    def paintEvent(self, _e) -> None:
        d, p = self.data, QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0x3a, 0x32, 0x56))
        p.drawRoundedRect(QRectF(14, 14, PANEL_W - 28, 104), 10, 10)   # portre alanı
        if d.face is not None:
            pm = d.face.scaled(PANEL_W - 40, 96, Qt.KeepAspectRatio, Qt.FastTransformation)
            p.drawPixmap(14 + (PANEL_W - 28 - pm.width()) // 2, 14 + (104 - pm.height()) // 2, pm)
        f = QFont(self.font().family(), 13)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(0xf3, 0xee, 0xf8))
        p.drawText(18, 140, "Afrodit")
        badge = tr("mood." + d.band) if d.band in ("happy", "calm", "dull") else tr("mood.calm")   # ruh hâli rozeti
        col = {"happy": QColor(0x7e, 0xe0, 0x8a), "calm": QColor(0x9b, 0xc4, 0xff), "dull": QColor(0xc9, 0xa0, 0xb8)}[d.band]
        p.setFont(QFont(self.font().family(), 9))
        w = p.fontMetrics().horizontalAdvance(badge) + 18
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(PANEL_W - 18 - w, 124, w, 22), 11, 11)
        p.setPen(QColor(0x22, 0x1c, 0x32))
        p.drawText(QRectF(PANEL_W - 18 - w, 124, w, 22), Qt.AlignCenter, badge)
        tw, th, gap = (PANEL_W - 36 - 2 * 8) / 3, 50, 8   # 3×2 sayı karoları
        for i, (label, key, _icon_name, bad) in enumerate(FIELDS):
            r, c = divmod(i, 3)
            rect = QRectF(18 + c * (tw + gap), 156 + r * (th + gap), tw, th)
            dg = danger(d, key, bad)
            accent = QColor(0x7e, 0xe0, 0x8a) if dg < 0.35 else QColor(0xff, 0xc8, 0x57) if dg < 0.6 else QColor(0xff, 0x6b, 0x6b)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 22))
            p.drawRoundedRect(rect, 8, 8)
            p.setPen(QColor(0xb9, 0xaf, 0xc9))
            p.setFont(QFont(self.font().family(), 8))
            p.drawText(rect.adjusted(8, 6, 0, 0), Qt.AlignTop | Qt.AlignLeft, tr(label))
            p.setPen(accent)
            g = QFont(self.font().family(), 13)
            g.setBold(True)
            p.setFont(g)
            p.drawText(rect.adjusted(8, 0, 0, -6), Qt.AlignBottom | Qt.AlignLeft, f"%{round(getattr(d, key) * 100)}")
        p.setFont(QFont(self.font().family(), 9))   # rozet satırı
        x, y = 18.0, 280.0
        for b in card_badges(d):
            bw = p.fontMetrics().horizontalAdvance(b) + 14
            if x + bw > PANEL_W - 18:
                x, y = 18.0, y + 26
            p.setPen(QPen(QColor(255, 255, 255, 70), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(x, y, bw, 20), 10, 10)
            p.setPen(QColor(0xe6, 0xdf, 0xf2))
            p.drawText(QRectF(x, y, bw, 20), Qt.AlignCenter, b)
            x += bw + 6


VIEWS = {"retro": RetroView, "diary": DiaryView, "card": CardView}
