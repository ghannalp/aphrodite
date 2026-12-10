"""Durum paneli: ihtiyaç çubukları, anlık etkinlik, günün avları, birlikte geçen gün, ruh hâline göre küçük yüz.
Yalnızca açıkken saniyede bir güncellenir (kapalıyken zamanlayıcı durur: boşta işlemci payı artmaz)."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .needs import Needs
from .states import ANIM_STATES

# Çubuk: (ad, Needs alanı, doluluk "iyi" mi yoksa "kötü" mü). Açlık/susuzluk/tuvalet/tırnak: dolu = kötü.
BARS = (("Açlık", "hunger", True), ("Susuzluk", "thirst", True), ("Enerji", "energy", False),
        ("Keyif", "mood", False), ("Tuvalet", "toilet", True), ("Tırnak", "claws", True))

ACTIVITY_TR = {
    "walk": "yürüyor", "stand": "ayakta duruyor", "sit": "oturuyor", "loaf": "ekmek gibi yatıyor", "sit_corner": "köşede oturuyor",
    "loaf_front": "sana bakıyor", "kneading": "yoğuruyor", "run": "koşuyor", "eat": "mama yiyor", "drink": "su içiyor",
    "sleep": "uyuyor", "sleep_curl": "kıvrılıp uyuyor", "sleep_front": "uyuyor", "stalk": "av peşinde", "crouch": "pusuda",
    "pounce": "atılıyor", "pounced": "avını yakaladı", "hunt": "avlanıyor",
}
SPECIAL_TR = {"sit_wait_bowl": "boş kabın başında bekliyor", "wall_scratch": "tırnağını törpülüyor", "walk_to_run": "koşmaya başlıyor"}


def activity_text(anim: str, state: str) -> str:
    return SPECIAL_TR.get(anim) or ACTIVITY_TR.get(state, "keyfinde")


def mood_band(n: Needs) -> str:
    """Yüz seçimi: acil bir ihtiyaç ya da düşük keyif → "dull"; keyifliyse "happy"; arası "calm"."""
    if max(n.hunger, n.thirst) >= 0.85 or n.mood < 0.35:
        return "dull"
    return "happy" if n.mood >= 0.6 and max(n.hunger, n.thirst) < 0.6 else "calm"


FACE_ANIM = {"happy": "front_slow_blink", "calm": "loaf_front", "dull": "sleep_front"}


def face_image(library, band: str, scale: int = 2) -> QImage | None:
    """Mevcut önden karelerden yüzün kırpığı (karenin görünen kutusunun üst ~%58'i), yakın komşu büyütme."""
    anim = library.get(FACE_ANIM[band]) or library.get("loaf_front")
    if not anim or not anim.frames:
        return None
    f = anim.frames[0]
    img = f.image
    h = max(8, int(img.height() * 0.58))
    return img.copy(0, 0, img.width(), h).scaled(img.width() * scale, h * scale, Qt.IgnoreAspectRatio, Qt.FastTransformation)


class _Bar(QWidget):
    def __init__(self, label: str, bad_when_full: bool) -> None:
        super().__init__()
        self.label, self.bad, self.value = label, bad_when_full, 0.0
        self.setFixedHeight(18)

    def set_value(self, v: float) -> None:
        v = max(0.0, min(1.0, v))
        if abs(v - self.value) > 0.004:
            self.value = v
            self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(QColor(235, 230, 240))
        p.setFont(QFont(self.font().family(), 9))
        p.drawText(0, 0, 70, h, Qt.AlignVCenter | Qt.AlignLeft, self.label)
        track = QRectF(72, 4, w - 76, h - 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawRoundedRect(track, 4, 4)
        danger = self.value if self.bad else 1 - self.value
        col = QColor(120, 200, 140) if danger < 0.35 else QColor(235, 190, 90) if danger < 0.6 else QColor(230, 110, 100)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(track.x(), track.y(), max(6.0, track.width() * self.value), track.height()), 4, 4)


class StatusPanel(QWidget):
    feed_requested = Signal(str)     # "food" | "water"
    litter_requested = Signal()

    def __init__(self, brain, journal, library) -> None:
        super().__init__(None, Qt.Tool | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.brain, self.journal, self.library = brain, journal, library
        self._last_anim = ""
        self._band = ""
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(6)
        top = QHBoxLayout()
        self.face = QLabel()
        self.face.setFixedSize(96, 70)
        self.face.setAlignment(Qt.AlignCenter)
        head = QVBoxLayout()
        self.title = QLabel("Afrodit")
        self.title.setStyleSheet("color:#f3eef8;font-size:15px;font-weight:600")
        self.activity = QLabel()
        self.activity.setStyleSheet("color:#d8d0e4;font-size:12px")
        self.activity.setWordWrap(True)
        self.days = QLabel()
        self.days.setStyleSheet("color:#b9afc9;font-size:11px")
        for w in (self.title, self.activity, self.days):
            head.addWidget(w)
        top.addWidget(self.face)
        top.addLayout(head, 1)
        lay.addLayout(top)
        self.bars = {}
        for label, field, bad in BARS:
            b = _Bar(label, bad)
            self.bars[field] = b
            lay.addWidget(b)
        self.hunts = QLabel()
        self.hunts.setStyleSheet("color:#d8d0e4;font-size:12px")
        lay.addWidget(self.hunts)
        row = QHBoxLayout()
        self.btn_food, self.btn_water, self.btn_litter = QPushButton("Mama koy"), QPushButton("Su koy"), QPushButton("Kumu değiştir")
        self.btn_litter.setEnabled(False)
        self.btn_litter.setToolTip("Kum kabı çizimi gelince açılır")
        for b in (self.btn_food, self.btn_water, self.btn_litter):
            b.setStyleSheet("QPushButton{background:rgba(255,255,255,30);color:#f3eef8;border:1px solid rgba(255,255,255,50);"
                            "border-radius:6px;padding:4px 8px}QPushButton:disabled{color:#8a8298}QPushButton:hover:enabled{background:rgba(255,255,255,60)}")
            row.addWidget(b)
        lay.addLayout(row)
        self.btn_food.clicked.connect(lambda: self.feed_requested.emit("food"))
        self.btn_water.clicked.connect(lambda: self.feed_requested.emit("water"))
        self.btn_litter.clicked.connect(self.litter_requested)
        self.setFixedWidth(300)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update_view)

    def set_current_anim(self, anim: str) -> None:
        self._last_anim = anim

    def update_view(self) -> None:
        n = self.brain.needs
        for field, bar in self.bars.items():
            bar.set_value(getattr(n, field))
        st = self.brain.state
        anim = self._last_anim if ANIM_STATES.get(self._last_anim, ("", ""))[1] == st else ""   # eski eylem adı yeni durumu ezmesin
        self.activity.setText("Şu an " + activity_text(anim, st))
        c, m = self.journal.today_counts()
        self.hunts.setText(f"Bugünkü avlar: {c} yakalandı, {m} kaçtı")
        d = self.journal.days_together()
        self.days.setText(f"{d}. gündür birlikte")
        band = mood_band(n)
        if band != self._band:
            self._band = band
            img = face_image(self.library, band)
            if img is not None:
                from PySide6.QtGui import QPixmap
                self.face.setPixmap(QPixmap.fromImage(img))

    def showEvent(self, e) -> None:
        self.update_view()
        self._timer.start(1000)
        super().showEvent(e)

    def hideEvent(self, e) -> None:
        self._timer.stop()
        super().hideEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.setBrush(QColor(34, 28, 46, 235))
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 12, 12)
