"""Kare kütüphanesi: şerit PNG + JSON dosyalarını (docs/sprite-format.md) okur."""
from __future__ import annotations

import json
import logging
import random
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
    # Bellek: `image` yalnızca görünen piksellerin kutusuna kırpılmıştır (ox, oy = kutunun tam karedeki sol-üst köşesi;
    # fw, fh = tam kare boyu). ax/ay tam kare koordinatlarında kalır.
    ox: int = 0
    oy: int = 0
    fw: int = 0
    fh: int = 0

    def __post_init__(self) -> None:
        if not self.fw:
            self.fw, self.fh = self.image.width(), self.image.height()


@dataclass
class Animation:
    name: str
    view: str
    loop: bool
    frames: list[Frame]
    track: dict | None = None   # yön çizelgesi (loaf_head_track): {"levels", "step", "back"}; kareler zamanla değil yönle seçilir
    nape: tuple[int, int] | None = None   # drag_scruff: ense noktası (karede); sola bakışta x aynalanır
    lean: dict | None = None    # drag_scruff: {"loop", "step", "order"}; kareler blok blok (her blok bir yatma düzeyi)
    _mirror: "Animation | None" = field(default=None, repr=False, compare=False)

    @property
    def duration_ms(self) -> int:
        return sum(f.ms for f in self.frames)


def _alpha_bbox(img: QImage) -> QRect:
    """Alfa > 0 piksellerin sınır kutusu (boşsa boş dikdörtgen)."""
    a = img.convertToFormat(QImage.Format_Alpha8)
    w, h, stride = a.width(), a.height(), a.bytesPerLine()
    raw = bytes(a.constBits())
    top = bottom = -1
    left, right = w, -1
    for y in range(h):
        row = raw[y * stride:y * stride + w]
        stripped = row.lstrip(b"\0")
        if not stripped:
            continue
        if top < 0:
            top = y
        bottom = y
        left = min(left, w - len(stripped))
        right = max(right, len(row.rstrip(b"\0")) - 1)
    if top < 0:
        return QRect()
    return QRect(left, top, right - left + 1, bottom - top + 1)


def _cropped(full: QImage, ms: int, ax: int, ay: int, dx: int) -> Frame:
    box = _alpha_bbox(full)
    if box.isEmpty():
        box = QRect(0, 0, 1, 1)
    return Frame(full.copy(box), ms, ax, ay, dx, box.x(), box.y(), full.width(), full.height())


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
        frames.append(_cropped(sheet.copy(i * fw, 0, fw, fh), ms, ax, ay, dx))
    track = meta.get("track")
    if track is not None:
        if not (isinstance(track, dict) and all(isinstance(track.get(k), int) for k in ("levels", "step", "back"))
                and 0 < track["levels"] <= track["back"] < len(frames)):
            raise ValueError("track alanı geçersiz")
    nape = tuple(int(v) for v in meta["nape"]) if meta.get("nape") else None
    lean = meta.get("lean")
    if lean is not None:
        order = lean.get("order") if isinstance(lean, dict) else None
        loop = lean.get("loop") if isinstance(lean, dict) else None
        if not (isinstance(order, list) and isinstance(loop, int) and loop > 0 and len(order) * loop == len(frames)):
            raise ValueError("lean alanı geçersiz")
    return Animation(str(meta.get("name", name)), str(meta.get("view", "side")), bool(meta["loop"]), frames, track,
                     nape, lean)


class Library(dict):
    """Ad → Animation sözlüğü; ek olarak döngü çeşitleri (manifest v2 `variants`)."""

    def __init__(self) -> None:
        super().__init__()
        self.variants: dict[str, list[str]] = {}


def choose_variant(name: str, variants: dict[str, list[str]], rng: random.Random) -> str:
    """Döngü adının çeşitlerinden ağırlıklı rastgele biri: ilk ad 3, diğerleri 1. Çeşidi yoksa adın kendisi."""
    opts = variants.get(name)
    if not opts:
        return name
    return rng.choices(opts, weights=[3] + [1] * (len(opts) - 1))[0]


def load_library(assets_dir: Path) -> Library:
    """Manifestteki animasyonları yükler. Bozuk/eksik olanı atlar ve günlüğe yazar; asla çökmez."""
    assets_dir = Path(assets_dir)
    lib = Library()
    try:
        manifest = json.loads((assets_dir / "manifest.json").read_text(encoding="utf-8"))
        names = manifest["animations"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        log.warning("manifest okunamadı (%s): %s", assets_dir, e)
        return lib
    for name in names:
        try:
            lib[name] = _load_one(assets_dir, name)
        except Exception as e:  # noqa: BLE001 — her türlü bozukluk atlanır
            log.warning("animasyon atlandı: %s (%s)", name, e)
    raw = manifest.get("variants", {})
    if isinstance(raw, dict):   # sürüm 1'de yok; yüklenemeyen çeşitler listeden düşer
        for base, opts in raw.items():
            if isinstance(opts, list):
                ok = [n for n in opts if n in lib]
                if len(ok) > 1 or (ok and ok[0] != base):
                    lib.variants[base] = ok
    hi = lib.get("litter_hooded_in")
    if hi is not None and hi.frames:   # kapaklı kap: kedi içeride, gizli bekleme = girişin son (boş) karesi döngüde
        from dataclasses import replace
        lib["litter_hooded_wait"] = replace(hi, name="litter_hooded_wait", loop=True, _mirror=None,
                                            frames=[replace(hi.frames[-1], dx=0, ms=500)])
    _trim_heap()
    return lib


def _trim_heap() -> None:
    """Yükleme sırasında geçici büyük görüntülerin bıraktığı boş bellek işletim sistemine geri verilir (yalnız glibc)."""
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


def mirrored(anim: Animation) -> Animation:
    """Yatay ayna (sola bakış). ax → frame_w-1-ax, dx → -dx. Önbellekli."""
    if anim._mirror is None:
        frames = [
            Frame(f.image.mirrored(True, False), f.ms, f.fw - 1 - f.ax, f.ay, -f.dx,
                  f.fw - f.ox - f.image.width(), f.oy, f.fw, f.fh)
            for f in anim.frames
        ]
        m = Animation(anim.name, anim.view, anim.loop, frames, anim.track,
                      (anim.frames[0].fw - 1 - anim.nape[0], anim.nape[1]) if anim.nape else None, anim.lean)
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
