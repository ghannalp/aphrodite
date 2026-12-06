"""Yer tutucu kareler (Adım 1).

Gerçek çizimler stüdyodan gelene kadar uygulamanın geliştirilebilmesi için, docs/sprite-format.md
sözleşmesine uyan basit silüet kareleri üretir. Gerçek kareler aynı adlarla bunların üstüne yazılır.

Çalıştır:  .venv/bin/python tools/make_placeholders.py [hedef_klasör]
"""
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

W = H = 112
AX, AY = 56, 108  # zemin noktası
CREAM = QColor(236, 220, 192)
POINT = QColor(120, 125, 140)
LINE = QColor(52, 44, 56)
EYE = QColor(200, 120, 40)

# poz: (gövde dikdörtgeni, kafa dikdörtgeni, bacak var mı)
POSES = {
    "stand": (QRect(26, 62, 52, 26), QRect(70, 44, 26, 24), True),
    "sit": (QRect(38, 54, 34, 50), QRect(46, 30, 26, 24), False),
    "loaf": (QRect(24, 78, 60, 28), QRect(70, 66, 24, 22), False),
    "sleep": (QRect(24, 84, 62, 22), QRect(66, 82, 22, 20), False),
}


def _draw(p: QPainter, pose: str, breath: int, tail: int, eyes_closed: bool, shift: int = 0, step: int = 0) -> None:
    body, head, legs = POSES[pose]
    body = body.adjusted(shift, -breath, shift, 0)
    head = head.translated(shift, -breath)
    p.setPen(LINE)
    # kuyruk
    p.setBrush(POINT)
    tx = body.left() - 10
    p.drawRect(QRect(tx, body.bottom() - 16 - tail, 12, 8))
    if legs:
        for i, lx in enumerate((30, 44, 60, 72)):
            off = (2 if (i + step) % 2 else -2) if step else 0
            p.drawRect(QRect(lx + shift + off, body.bottom(), 7, AY - body.bottom()))
    p.setBrush(CREAM)
    p.drawRect(body)
    p.setBrush(POINT)
    p.drawRect(head)
    p.setBrush(EYE if not eyes_closed else LINE)
    p.drawRect(QRect(head.right() - 8, head.top() + 8, 4, 1 if eyes_closed else 4))


def _frames(pose: str, n: int, **kw) -> list[QImage]:
    out = []
    for i in range(n):
        img = QImage(W, H, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, False)
        breath = round(math.sin(2 * math.pi * i / n)) if kw.get("breathe", True) else 0
        tail = round(2 * math.sin(2 * math.pi * i / n + 1))
        _draw(p, pose, breath, tail, kw.get("closed", lambda _i: False)(i),
              step=(i + 1) if kw.get("walk") else 0)
        p.end()
        out.append(img)
    return out


def _blend(a: str, b: str, n: int) -> list[QImage]:
    """Geçiş: ilk yarı a pozu, ikinci yarı b pozu (yer tutucu için yeterli)."""
    return _frames(a, n // 2, breathe=False) + _frames(b, n - n // 2, breathe=False)


def build() -> dict[str, tuple[list[QImage], bool, int, int]]:
    """ad -> (kareler, döngü mü, kare süresi ms, dx)."""
    blink = lambda i: i in (1, 2)
    return {
        "walk": (_frames("stand", 8, walk=True, breathe=False), True, 80, 3),
        "turn": (_frames("stand", 4, breathe=False), False, 100, 0),
        "stand_idle": (_frames("stand", 8), True, 250, 0),
        "sit_idle": (_frames("sit", 8), True, 250, 0),
        "loaf_idle": (_frames("loaf", 8), True, 300, 0),
        "sleep": (_frames("sleep", 12, closed=lambda _i: True), True, 300, 0),
        "stand_blink": (_frames("stand", 4, breathe=False, closed=blink), False, 90, 0),
        "sit_blink": (_frames("sit", 4, breathe=False, closed=blink), False, 90, 0),
        "loaf_blink": (_frames("loaf", 4, breathe=False, closed=blink), False, 90, 0),
        "stand_to_sit": (_blend("stand", "sit", 8), False, 110, 0),
        "sit_to_stand": (_blend("sit", "stand", 8), False, 110, 0),
        "sit_to_loaf": (_blend("sit", "loaf", 8), False, 120, 0),
        "loaf_to_sit": (_blend("loaf", "sit", 8), False, 120, 0),
        "loaf_to_sleep": (_blend("loaf", "sleep", 10), False, 150, 0),
        "sleep_to_loaf": (_blend("sleep", "loaf", 10), False, 150, 0),
        "loaf_stretch": (_frames("loaf", 10, breathe=False), False, 150, 0),
        "sit_yawn": (_frames("sit", 8, breathe=False, closed=lambda i: 2 <= i <= 5), False, 150, 0),
        "stand_stretch": (_frames("stand", 10, breathe=False), False, 150, 0),
        "sit_lick": (_frames("sit", 12), False, 120, 0),
        "loaf_lick": (_frames("loaf", 12), False, 120, 0),
    }


def write(assets: Path) -> None:
    assets.mkdir(parents=True, exist_ok=True)
    names = []
    for name, (frames, loop, ms, dx) in build().items():
        sheet = QImage(W * len(frames), H, QImage.Format_ARGB32)
        sheet.fill(Qt.transparent)
        p = QPainter(sheet)
        for i, f in enumerate(frames):
            p.drawImage(i * W, 0, f)
        p.end()
        sheet.save(str(assets / f"{name}.png"))
        meta = {
            "name": name, "view": "side", "frame_w": W, "frame_h": H, "loop": loop,
            "frames": [{"ms": ms, "ax": AX, "ay": AY, "dx": dx} for _ in frames],
        }
        (assets / f"{name}.json").write_text(json.dumps(meta, indent=1) + "\n")
        names.append(name)
    (assets / "manifest.json").write_text(json.dumps({"version": 1, "animations": names}, indent=1) + "\n")


if __name__ == "__main__":
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "app" / "assets"
    write(target)
    print(f"yazıldı: {target}")
