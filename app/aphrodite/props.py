"""Eşyalar (mama/su kabı): PNG+JSON yükleme (docs/sprite-format.md eki-4) ve kap modeli (doluluk, yer, palet).

Saf mantık + yükleme; pencere çizimi `propwin.py`'de.
"""
from __future__ import annotations

import json
import logging
import random
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QImage

log = logging.getLogger(__name__)

BOWL_DX = 44          # kedi, kabın zemin noktasından bu kadar uzakta durur (yan yana kap: bkz. WATER_GAP)
WATER_GAP = 48        # su kabı, mama kabının bu kadar sağında
STAND_FOOD = -BOWL_DX                  # mama: kabın solunda, sağa bakar
STAND_WATER = WATER_GAP + BOWL_DX      # su: kabın sağında, sola bakar
EMPTY_AT = 0.02       # bu seviyenin altı "boş"
HALF_BELOW = 0.5      # bunun altı "yarım", üstü "dolu"
EAT_BOWL_PER_S = 1 / 200    # yerken saniyede kabın bu kesri biter (dolu kap ≈ 3 öğün)
DRINK_BOWL_PER_S = 1 / 100
KINDS = ("food", "water")
PROP_NAME = {"food": "prop_food_bowl", "water": "prop_water_bowl"}


@dataclass
class Layer:
    frames: list[QImage]
    ms: int = 700


@dataclass
class Prop:
    name: str
    fw: int
    fh: int
    ax: int
    ay: int
    mouth: tuple[int, int] | None
    states: dict[str, dict[str, Layer]]   # durum → {"back": Layer, "front": Layer}


def palettes(assets_dir: Path) -> tuple[list[dict], str]:
    """Manifestten (palet listesi, varsayılan id). Manifest yoksa/bozuksa boş liste."""
    try:
        m = json.loads((Path(assets_dir) / "manifest.json").read_text(encoding="utf-8"))["props"]
        pals = [p for p in m["palettes"] if isinstance(p.get("id"), str) and isinstance(p.get("name"), str)]
        return pals, str(m.get("default") or (pals[0]["id"] if pals else ""))
    except (OSError, ValueError, KeyError, TypeError):
        return [], ""


def load_prop(assets_dir: Path, name: str, palette: str) -> Prop | None:
    """Eşyayı yükler; palet PNG'si yoksa `default` paleti denenir. Bozuksa None (günlüğe uyarı)."""
    assets_dir = Path(assets_dir)
    try:
        meta = json.loads((assets_dir / f"{name}.json").read_text(encoding="utf-8"))
        fw, fh = int(meta["frame_w"]), int(meta["frame_h"])
        pals, default = palettes(assets_dir)
        png = assets_dir / f"{name}_{palette}.png"
        if not png.exists():
            png = assets_dir / f"{name}_{default}.png"
        sheet = QImage(str(png))
        if sheet.isNull() or sheet.height() != fh or sheet.width() % fw:
            raise ValueError(f"PNG geçersiz: {png.name}")
        sheet = sheet.convertToFormat(QImage.Format_ARGB32)
        n = sheet.width() // fw
        ms = int(meta.get("ms", 700))
        states: dict[str, dict[str, Layer]] = {}
        for st, layers in meta["states"].items():
            states[st] = {}
            for side in ("back", "front"):
                idx = [int(i) for i in layers.get(side, [])]
                if any(not 0 <= i < n for i in idx):
                    raise ValueError(f"{st}.{side}: kare dışı indeks")
                states[st][side] = Layer([sheet.copy(i * fw, 0, fw, fh) for i in idx], int(layers.get("ms", ms)))
        mouth = tuple(meta["mouth"]) if meta.get("mouth") else None
        return Prop(name, fw, fh, int(meta["ax"]), int(meta["ay"]), mouth, states)
    except Exception as e:  # noqa: BLE001
        log.warning("eşya yüklenemedi: %s (%s)", name, e)
        return None


@dataclass
class Bowls:
    """Mama ve su kabı: konum (mama kabının zemin noktası x'i), doluluk (0..1), palet. Kullanıcı doldurur."""
    x: int
    food: float = 0.5
    water: float = 0.5
    palette: str = ""

    def level(self, kind: str) -> float:
        return self.food if kind == "food" else self.water

    def state(self, kind: str) -> str:
        v = self.level(kind)
        return "empty" if v < EMPTY_AT else "half" if v < HALF_BELOW else "full"

    def empty(self, kind: str) -> bool:
        return self.level(kind) < EMPTY_AT

    def fill(self, kind: str) -> None:
        setattr(self, kind, 1.0)

    def consume(self, kind: str, seconds: float) -> float:
        """`seconds` boyunca yenen/içilen kadar azalt; gerçekte geçen süreyi (kap bitince kısalır) döndürür."""
        rate = EAT_BOWL_PER_S if kind == "food" else DRINK_BOWL_PER_S
        have = self.level(kind) / rate
        used = min(seconds, have)
        setattr(self, kind, max(0.0, self.level(kind) - used * rate))
        return used

    def bowl_x(self, kind: str) -> int:
        return self.x + (WATER_GAP if kind == "water" else 0)

    def stand_spot(self, kind: str) -> tuple[int, bool]:
        """(kedinin zemin noktası x'i, sola mı bakar)."""
        return (self.x + (STAND_WATER if kind == "water" else STAND_FOOD)), kind == "water"

    def clamp(self, lo: int, hi: int) -> None:
        """Kedinin iki durak noktası da [lo, hi] içinde kalsın."""
        self.x = max(lo - STAND_FOOD, min(self.x, hi - STAND_WATER))

    def to_dict(self) -> dict:
        return {"x": int(self.x), "food": round(self.food, 3), "water": round(self.water, 3), "palette": self.palette}

    @classmethod
    def from_dict(cls, raw: object, default_x: int, default_palette: str, known: list[str]) -> "Bowls":
        raw = raw if isinstance(raw, dict) else {}

        def num(k: str, d: float) -> float:
            v = raw.get(k, d)
            return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else d

        pal = raw.get("palette")
        return cls(x=int(num("x", default_x)), food=min(1.0, max(0.0, num("food", 0.5))),
                   water=min(1.0, max(0.0, num("water", 0.5))),
                   palette=pal if pal in known else default_palette)
