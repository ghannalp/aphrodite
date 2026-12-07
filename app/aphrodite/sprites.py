"""Kare kütüphanesi: şerit PNG + JSON dosyalarını (docs/sprite-format.md) okur."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QBitmap, QImage, QRegion

log = logging.getLogger(__name__)


@dataclass
class Frame:
    image: QImage
    ms: int
    ax: int   # zemin noktası (karenin içinde)
    ay: int
    dx: int   # bu kare geçince kedinin ileri kayacağı piksel


@dataclass
class Animation:
    name: str
    view: str
    loop: bool
    frames: list[Frame]
    _mirror: "Animation | None" = field(default=None, repr=False, compare=False)

    @property
    def duration_ms(self) -> int:
        return sum(f.ms for f in self.frames)


def _load_one(assets_dir: Path, name: str) -> Animation:
    meta = json.loads((assets_dir / f"{name}.json").read_text(encoding="utf-8"))
    fw, fh = int(meta["frame_w"]), int(meta["frame_h"])
    metas = meta["frames"]
    if not metas:
        raise ValueError("kare listesi boş")
    sheet = QImage(str(assets_dir / f"{name}.png"))
    if sheet.isNull():
        raise ValueError("PNG okunamadı")
    if sheet.width() != fw * len(metas) or sheet.height() != fh:
        raise ValueError(f"PNG boyutu {sheet.width()}x{sheet.height()}, beklenen {fw * len(metas)}x{fh}")
    sheet = sheet.convertToFormat(QImage.Format_ARGB32)
    frames = []
    for i, m in enumerate(metas):
        ms, ax, ay, dx = int(m["ms"]), int(m["ax"]), int(m["ay"]), int(m.get("dx", 0))
        if not (20 <= ms <= 2000 and 0 <= ax < fw and 0 <= ay < fh):
            raise ValueError(f"kare {i}: geçersiz değer")
        frames.append(Frame(sheet.copy(i * fw, 0, fw, fh), ms, ax, ay, dx))
    return Animation(str(meta.get("name", name)), str(meta.get("view", "side")), bool(meta["loop"]), frames)


def load_library(assets_dir: Path) -> dict[str, Animation]:
    """Manifestteki animasyonları yükler. Bozuk/eksik olanı atlar ve günlüğe yazar; asla çökmez."""
    assets_dir = Path(assets_dir)
    lib: dict[str, Animation] = {}
    try:
        names = json.loads((assets_dir / "manifest.json").read_text(encoding="utf-8"))["animations"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        log.warning("manifest okunamadı (%s): %s", assets_dir, e)
        return lib
    for name in names:
        try:
            lib[name] = _load_one(assets_dir, name)
        except Exception as e:  # noqa: BLE001 — her türlü bozukluk atlanır
            log.warning("animasyon atlandı: %s (%s)", name, e)
    return lib


def mirrored(anim: Animation) -> Animation:
    """Yatay ayna (sola bakış). ax → frame_w-1-ax, dx → -dx. Önbellekli."""
    if anim._mirror is None:
        frames = [
            Frame(f.image.mirrored(True, False), f.ms, f.image.width() - 1 - f.ax, f.ay, -f.dx)
            for f in anim.frames
        ]
        m = Animation(anim.name, anim.view, anim.loop, frames)
        m._mirror = anim
        anim._mirror = m
    return anim._mirror


def mask_from_frame(img: QImage) -> QRegion:
    """Alfa değeri 255 olan piksellerin bölgesi (tıklama alanı)."""
    alpha = img.convertToFormat(QImage.Format_ARGB32).createAlphaMask(Qt.ThresholdAlphaDither)
    return QRegion(QBitmap.fromImage(alpha))


def frame_bbox(img: QImage) -> QRect:
    """Opak piksellerin sınır kutusu (kare koordinatları). Kare boşsa boş (null) dikdörtgen."""
    return mask_from_frame(img).boundingRect()
