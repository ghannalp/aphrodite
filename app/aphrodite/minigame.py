"""Mini oyun (mama / su / kum): varlık yükleme ve sahne mantığı (docs/sprite-format.md eki-6).

Bu modül Qt penceresi içermez (yalnız QImage ile kare kesme); çizim ve fare olayları `minigamewin.py`'de.
Sahne 120×86 doğal piksel; tüm koordinatlar doğal piksel. Açılı parçalar önceden çizilmiş karelerden
en yakın açı seçilerek gösterilir; piksel döndürülmez.
"""
from __future__ import annotations

import json
import logging
import random
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtGui import QImage

log = logging.getLogger(__name__)

W, H = 120, 86
SCALE = 3
BOWL = (36, 56)          # kap: ağız elipsinin merkezi
TRAY = (48, 62)          # kum tepsisi pivotu
BIN = (104, 60)
REST = {"food": (88, 52), "water": (92, 50), "litter": (82, 34)}   # paket / sürahi / kum paketi dinlenme noktası
SCOOP_REST = (82, 28)
POUR_RATE = 0.4          # saniyede seviye (dolum ≈ 2,5 sn)
TILT_IN_DPS = 90.0       # döküm bölgesinde eğilme hızı (derece/sn)
TILT_OUT_DPS = 180.0
POUR_AT = -60            # bu açıdan daha yatıkken akar
GRAB_R = 22
SIFT_S = 0.8
TIP_S = 0.3
SAND_PER_CLUMP = 0.1
SAND_MIN = 0.2
SAND_LOW = 0.7           # bunun altında kum paketi gerekir


def nearest(seq: list[float], v: float) -> int:
    """`seq` içinde `v`'ye en yakın elemanın sırası."""
    return min(range(len(seq)), key=lambda i: abs(seq[i] - v))


@dataclass
class Part:
    meta: dict
    frames: list[QImage]
    pal: dict[str, list[QImage]] = field(default_factory=dict)   # palet → kareler (paletli parçalar)


def _strip(path: Path, fw: int, fh: int, n: int) -> list[QImage]:
    img = QImage(str(path))
    if img.isNull() or img.width() < fw * n or img.height() < fh:
        raise ValueError(f"{path.name}: şerit boyutu beklenenden küçük")
    img = img.convertToFormat(QImage.Format_ARGB32)
    return [img.copy(i * fw, 0, fw, fh) for i in range(n)]


def minigame_info(assets_dir: Path) -> dict | None:
    try:
        m = json.loads((Path(assets_dir) / "manifest.json").read_text(encoding="utf-8"))["minigame"]
        if not isinstance(m.get("names"), list) or not isinstance(m.get("dir"), str):
            return None
        return m
    except (OSError, ValueError, KeyError, TypeError):
        return None


def load_parts(assets_dir: Path, bowl_palettes: list[str], litter_palettes: list[str]) -> dict[str, Part] | None:
    """Tüm parçalar; eksik/bozuk bir şey varsa None (uygulama hızlı doldurmaya düşer)."""
    info = minigame_info(assets_dir)
    if info is None:
        return None
    d = Path(assets_dir) / info["dir"]
    pal_parts = info.get("palette_parts") or {}
    pal_lists = {"props.palettes": bowl_palettes, "props.litter.palettes": litter_palettes}
    parts: dict[str, Part] = {}
    try:
        for name in info["names"]:
            meta = json.loads((d / f"mg_{name}.json").read_text(encoding="utf-8"))
            fw, fh, n = int(meta["frame_w"]), int(meta["frame_h"]), int(meta["frames"])
            if name in pal_parts:
                pals = pal_lists.get(pal_parts[name], [])
                parts[name] = Part(meta, [], {p: _strip(d / f"mg_{name}_{p}.png", fw, fh, n) for p in pals})
            else:
                parts[name] = Part(meta, _strip(d / f"mg_{name}.png", fw, fh, n))
    except (OSError, ValueError, KeyError, TypeError) as e:
        log.warning("mini oyun varlıkları yüklenemedi: %s", e)
        return None
    return parts


@dataclass
class Inventory:
    """Açık paketin kalan kullanımı. 0 = açık paket yok; sonraki oyunda yeni, kapalı paket gelir."""
    food: int = 0
    litter: int = 0

    def left(self, kind: str) -> int:
        return self.food if kind == "food" else self.litter

    def set_left(self, kind: str, v: int) -> None:
        if kind == "food":
            self.food = v
        else:
            self.litter = v

    def to_dict(self) -> dict:
        return {"food": self.food, "litter": self.litter}

    @classmethod
    def from_dict(cls, raw: object) -> "Inventory":
        raw = raw if isinstance(raw, dict) else {}

        def n(k: str) -> int:
            v = raw.get(k, 0)
            return min(9, max(0, int(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0

        return cls(food=n("food"), litter=n("litter"))


@dataclass
class Draw:
    """Çizim komutu: `part` karesi (x, y) = pivot noktasına konur. `stream` ise dikey döşenir (y0..y1)."""
    part: str
    frame: int
    x: int
    y: int
    y1: int | None = None       # akış: ağızdan buraya kadar döşe
    pal: str | None = None


class Scene:
    """Bir mini oyun turu. `kind`: food | water | litter. Fare: press/move/release; zaman: tick."""

    def __init__(self, parts: dict[str, Part], kind: str, *, level: float, sand: float, used: bool,
                 inv: Inventory, bowl_pal: str, litter_pal: str, rng: random.Random | None = None) -> None:
        self.p = parts
        self.kind = kind
        self.rng = rng or random.Random()
        self.inv = inv
        self.bowl_pal, self.litter_pal = bowl_pal, litter_pal
        self.t = 0.0
        self.completed = False
        self.cancelled = False
        self.phase = "play"            # play | return | finish | wait
        self.held: str | None = None   # "item" | "scoop" | "bowl"
        self.off = (0, 0)
        self.ang = 0.0
        self.pouring = False
        self.used_bag = False
        self.tear_t: float | None = None
        self.sift_t: float | None = None
        self.tip_t: float | None = None
        self.bin_open_t = 0.0
        self.finish_t = 0.0
        self.mouse = (0, 0)
        # kap / tepsi hedefi
        self.is_bag = kind in ("food", "litter")
        self.bagname = "food_bag" if kind == "food" else "litter_bag" if kind == "litter" else "jug"
        if kind == "litter":
            self.level = max(SAND_MIN, min(1.0, sand))
            self.target = (TRAY[0], 34)
            self.clumps = self._make_clumps() if used else []
            self.loaded = False
            self.scoop = list(SCOOP_REST)
            self.phase = "play" if (self.clumps or self.level < SAND_LOW) else "finish"
        else:
            self.level = max(0.0, min(1.0, level))
            self.target = (BOWL[0], 22)
            self.clumps = []
            self.loaded = False
            self.scoop = list(SCOOP_REST)
            if kind == "food" and self.level >= 0.02:
                self.phase = "wait"     # mama kabı önce bitsin
        self.level0 = self.level
        total = int(self.p[self.bagname].meta.get("uses_per_bag", 1)) if self.is_bag else 0
        self.total = total
        left = inv.left(kind) if self.is_bag else 0
        self.bag_open = (not self.is_bag) or left > 0
        self.left_start = left if left > 0 else total
        self.item = list(REST[kind])
        self.bowl_pos = list(BOWL)
        self.bowl_moved = 0.0
        if self.phase == "finish":
            self.finish_t = 1.4

    # ---- kurulum -------------------------------------------------------
    def _make_clumps(self) -> list[dict]:
        a = self.p["tray"].meta["clump_area"]
        n = self.rng.randint(2, 3)
        out: list[dict] = []
        for _ in range(60):
            if len(out) >= n:
                break
            x = self.rng.randint(a["x"][0] + 6, a["x"][1] - 6)
            y = self.rng.randint(a["y"][0], a["y"][1])
            if all(abs(x - c["x"]) > 16 for c in out):
                out.append({"x": TRAY[0] + x, "y": TRAY[1] + y, "v": self.rng.randrange(3)})
        return out

    # ---- yardımcılar ---------------------------------------------------
    @property
    def progress(self) -> float:
        """Bu turdaki dolum ilerlemesi 0..1."""
        span = 1.0 - self.level0
        return 1.0 if span <= 1e-6 else min(1.0, max(0.0, (self.level - self.level0) / span))

    def angles(self) -> list[float]:
        return list(self.p[self.bagname].meta["angles"])

    def max_tilt(self) -> float:
        a = self.angles()
        return max(a[-1], -120.0) if self.is_bag else a[-1]

    def item_frame(self) -> int:
        meta = self.p[self.bagname].meta
        ai = nearest(self.angles(), self.ang)
        if not self.is_bag:
            return ai
        if not self.bag_open:
            if self.tear_t is not None:
                return min(meta["tear"][1], meta["tear"][0] + int(self.tear_t * meta["tear_fps"]))
            return int(meta["closed"])
        frac = max(0.0, (self.left_start - self.progress) / max(1, self.total))
        li = nearest(list(meta["lefts"]), frac)
        return int(meta["opened_start"]) + li * len(meta["angles"]) + ai

    def mouth(self) -> tuple[float, float]:
        meta = self.p[self.bagname].meta
        ai = nearest(self.angles(), self.ang)
        mx, my = (meta["mouth"][ai] if self.is_bag else meta["spout"][ai])
        return self.item[0] + mx, self.item[1] + my

    def surface_y(self) -> float:
        if self.kind == "litter":
            return TRAY[1] - 4
        m = self.p["bowl_" + ("food" if self.kind == "food" else "water")].meta
        i = nearest(list(m["levels"]), self.level * (m["levels"][-1] if self.kind == "water" else 1.0))
        return BOWL[1] - m["pivot"][1] + m["surface_y"][i]

    def in_zone(self) -> bool:
        """Eşya döküm bölgesinde mi (ağız hedefin üstünde olacak biçimde)?"""
        tx, half = self.target
        return abs(self.item[0] - (tx + 16)) <= half + 4 and self.item[1] < self.surface_y() - 4

    def hint(self) -> str:
        if self.phase == "wait":
            return "wait"
        if self.phase in ("return", "finish"):
            return "full" if self.phase == "finish" else "drag"
        if self.kind == "litter" and (self.clumps or self.loaded):
            return "bin" if self.loaded else "drag"
        if self.is_bag and not self.bag_open:
            return "tear"
        if self.pouring:
            return "hold"
        return "tilt" if self.held == "item" else "drag"

    def _item_phase(self) -> bool:
        """Eşya (paket/sürahi) sahnede etkin mi?"""
        if self.kind == "litter":
            return self.phase == "play" and not self.clumps and not self.loaded and self.level < SAND_LOW
        return self.phase == "play"

    # ---- fare ----------------------------------------------------------
    def press(self, x: int, y: int) -> None:
        self.mouse = (x, y)
        if self.phase == "return":
            bx, by = self.bowl_pos
            if abs(x - bx) <= 30 and abs(y - by) <= 18:
                self.held, self.off = "bowl", (bx - x, by - y)
            return
        if self.kind == "litter" and self.phase == "play" and (self.clumps or self.loaded):
            if abs(x - self.scoop[0]) <= GRAB_R and abs(y - self.scoop[1]) <= GRAB_R:
                self.held, self.off = "scoop", (self.scoop[0] - x, self.scoop[1] - y)
            return
        if self._item_phase() and abs(x - self.item[0]) <= GRAB_R and abs(y - self.item[1]) <= GRAB_R:
            if self.is_bag and not self.bag_open:
                if self.tear_t is None:
                    self.tear_t = 0.0      # yırtma: basılı tutunca animasyon oynar
                return
            self.held, self.off = "item", (self.item[0] - x, self.item[1] - y)

    def move(self, x: int, y: int) -> None:
        self.mouse = (x, y)
        if self.held == "item":
            self.item = [max(10, min(W - 10, x + self.off[0])), max(10, min(H - 6, y + self.off[1]))]
        elif self.held == "scoop":
            self.scoop = [max(8, min(W - 8, x + self.off[0])), max(10, min(H - 4, y + self.off[1]))]
            self._scoop_check()
        elif self.held == "bowl":
            self.bowl_pos = [x + self.off[0], y + self.off[1]]

    def release(self, x: int, y: int) -> None:
        self.mouse = (x, y)
        h, self.held = self.held, None
        if h == "item":
            self.item = list(REST[self.kind])
            self.ang = 0.0
            self.pouring = False
        elif h == "scoop":
            self.sift_t = None
            self.tip_t = None
        elif h == "bowl":
            dx = self.bowl_pos[0] - BOWL[0]
            dy = self.bowl_pos[1] - BOWL[1]
            if (dx * dx + dy * dy) ** 0.5 >= 18:
                self._complete()
            else:
                self.bowl_pos = list(BOWL)
        # basılı tutma bırakılınca yırtma yarım kalırsa baştan başlar
        if self.tear_t is not None and not self.bag_open:
            self.tear_t = None

    def cancel(self) -> None:
        """Kapatma (Esc / dışarı tık / ×): yapılan ilerleme KORUNUR; atma yolu yok."""
        self.cancelled = True

    def _complete(self) -> None:
        self.completed = True

    def apply_inventory(self) -> None:
        """Paketten dökülen her şey sayılır: bir kullanım düşer (iptalde de)."""
        if self.is_bag and self.used_bag:
            self.inv.set_left(self.kind, max(0, self.left_start - 1))

    # ---- kürek ---------------------------------------------------------
    def _scoop_check(self) -> None:
        sx, sy = self.scoop
        if not self.loaded:
            tgt = next((c for c in self.clumps if abs(c["x"] - sx) <= 9 and abs(c["y"] - sy) <= 9), None)
            if tgt is None:
                self.sift_t = None
            elif self.sift_t is None:
                self.sift_t = 0.0
        else:
            bx, by = BIN[0] + self.p["bin"].meta["mouth"][0], BIN[1] + self.p["bin"].meta["mouth"][1]
            near = abs(sx - bx) <= 16 and abs(sy - by) <= 18
            if near and self.tip_t is None:
                self.tip_t = 0.0
            elif not near:
                self.tip_t = None

    # ---- zaman ---------------------------------------------------------
    def tick(self, dt: float) -> None:
        self.t += dt
        if self.bin_open_t > 0:
            self.bin_open_t = max(0.0, self.bin_open_t - dt)
        if self.tear_t is not None and not self.bag_open:
            self.tear_t += dt
            meta = self.p[self.bagname].meta
            if self.tear_t * meta["tear_fps"] >= meta["tear"][1] - meta["tear"][0] + 1:
                self.bag_open = True
                self.tear_t = None
                self.held = None
        if self.held == "item":
            inz = self.in_zone()
            step = (TILT_IN_DPS if inz else TILT_OUT_DPS) * dt
            goal = self.max_tilt() if inz else 0.0
            self.ang = max(goal, self.ang - step) if goal < self.ang else min(goal, self.ang + step)
        self.pouring = False
        if self.held == "item" and self.phase == "play" and self.ang <= POUR_AT and self.level < 1.0:
            mx, my = self.mouth()
            tx, half = self.target
            if abs(mx - tx) <= half and my < self.surface_y():
                self.pouring = True
                self.used_bag = True
                self.level = min(1.0, self.level + POUR_RATE * dt)
                if self.level >= 1.0:
                    self.held, self.ang, self.pouring = None, 0.0, False
                    self.item = list(REST[self.kind])
                    if self.kind == "litter":
                        self._finish()
                    else:
                        self._finish()
        if self.sift_t is not None:
            self.sift_t += dt
            if self.sift_t >= SIFT_S and not self.loaded:
                sx, sy = self.scoop
                tgt = next((c for c in self.clumps if abs(c["x"] - sx) <= 9 and abs(c["y"] - sy) <= 9), None)
                self.sift_t = None
                if tgt is not None:
                    self.clumps.remove(tgt)
                    self.loaded = True
                    self.level = max(SAND_MIN, self.level - SAND_PER_CLUMP)
                    self.level0 = self.level
        if self.tip_t is not None:
            self.tip_t += dt
            if self.tip_t >= TIP_S:
                self.tip_t = None
                self.loaded = False
                self.bin_open_t = 0.7
                if not self.clumps and self.phase == "play" and self.level >= SAND_LOW:
                    self._finish()
        if self.phase == "finish":
            self.finish_t -= dt
            if self.finish_t <= 0 and not self.completed:
                self._complete()

    def _finish(self) -> None:
        self.phase = "finish"
        self.finish_t = 1.2

    # ---- çizim listesi -------------------------------------------------
    def draw_list(self, tick_ms: int) -> list[Draw]:
        out = [Draw("panel", 0, 0, 0)]
        shimmer = (tick_ms // 400) % 2
        if self.kind == "litter":
            ti = max(0, min(4, round((self.level - 0.2) / 0.2)))
            out.append(Draw("tray", ti, TRAY[0], TRAY[1], pal=self.litter_pal))
            for c in self.clumps:
                out.append(Draw("clump", c["v"] * 2, c["x"], c["y"]))
            b_open = self.bin_open_t > 0 or (self.loaded and self.tip_t is not None) or (
                self.loaded and abs(self.scoop[0] - BIN[0]) < 30 and abs(self.scoop[1] - BIN[1]) < 34)
            out.append(Draw("bin", 1 if b_open else 0, BIN[0], BIN[1]))
            if self.phase == "play" and (self.clumps or self.loaded):
                out.append(self._scoop_draw())
        else:
            name = "bowl_food" if self.kind == "food" else "bowl_water"
            m = self.p[name].meta
            if self.kind == "food":
                fi = nearest(list(m["levels"]), self.level)
            else:
                fi = nearest(list(m["levels"]), self.level * m["levels"][-1]) * 2 + shimmer
            out.append(Draw(name, fi, self.bowl_pos[0], self.bowl_pos[1], pal=self.bowl_pal))
        if self._item_phase() or (self.kind != "litter" and self.phase == "play"):
            if self.pouring:
                mx, my = self.mouth()
                stream = {"food": "pour_kibble", "water": "pour_water", "litter": "pour_sand"}[self.kind]
                out.append(Draw(stream, int(self.t * 10) % 6, int(mx), int(my), y1=int(self.surface_y())))
                if self.kind != "food":
                    sp = "splash_water" if self.kind == "water" else "splash_sand"
                    out.append(Draw(sp, int(self.t * 10) % 4, int(mx), int(self.surface_y())))
            out.append(Draw(self.bagname, self.item_frame(), int(self.item[0]), int(self.item[1])))
        hn = self.p["hint"].meta["names"]
        out.append(Draw("hint", hn.index(self.hint()), 4, 4))
        return out

    def _scoop_draw(self) -> Draw:
        if self.tip_t is not None and self.loaded:
            f = 6 + min(2, int(self.tip_t / TIP_S * 3))
        elif self.sift_t is not None:
            f = 2 + int(self.sift_t * 10) % 4
        else:
            f = 1 if self.loaded else 0
        return Draw("scoop", f, int(self.scoop[0]), int(self.scoop[1]))
