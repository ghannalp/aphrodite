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
EAT_BOWL_PER_S = 1 / 30    # yerken saniyede kabın bu kesri biter (dolu kap ≈ 3 öğün)
DRINK_BOWL_PER_S = 1 / 25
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
    fill_at: int | None = None            # dolum animasyonu: kabın dolduğu kare
    target: tuple[int, int] | None = None
    door: tuple[int, int] | None = None   # kapaklı kum kabı: kapı düzlemi sütunu, kemer tepe satırı


def palettes(assets_dir: Path) -> tuple[list[dict], str]:
    """Manifestten (palet listesi, varsayılan id). Manifest yoksa/bozuksa boş liste."""
    try:
        m = json.loads((Path(assets_dir) / "manifest.json").read_text(encoding="utf-8"))["props"]
        pals = [p for p in m["palettes"] if isinstance(p.get("id"), str) and isinstance(p.get("name"), str)]
        return pals, str(m.get("default") or (pals[0]["id"] if pals else ""))
    except (OSError, ValueError, KeyError, TypeError):
        return [], ""


def litter_info(assets_dir: Path) -> dict:
    """Manifestten kum kabı ayarları: {"types": [...], "palettes": [...], "default_type", "default_palette"}; yoksa boş."""
    try:
        m = json.loads((Path(assets_dir) / "manifest.json").read_text(encoding="utf-8"))["props"]["litter"]
        types = [t for t in m["types"] if isinstance(t.get("id"), str) and isinstance(t.get("prop"), str)]
        pals = [p for p in m["palettes"] if isinstance(p.get("id"), str)]
        return {"types": types, "palettes": pals,
                "default_type": m.get("default_type") or (types[0]["id"] if types else ""),
                "default_palette": m.get("default_palette") or (pals[0]["id"] if pals else "")}
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return {"types": [], "palettes": [], "default_type": "", "default_palette": ""}


def refill_names(assets_dir: Path) -> dict[str, str]:
    try:
        m = json.loads((Path(assets_dir) / "manifest.json").read_text(encoding="utf-8"))["props"]["refill"]
        return {k: v for k, v in m.items() if isinstance(v, str)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def load_prop(assets_dir: Path, name: str, palette: str, default: str | None = None) -> Prop | None:
    """Eşyayı yükler; palet PNG'si yoksa `default` (verilmezse kap paleti varsayılanı) denenir. Paletsiz eşya
    (`prop_refill_*`): `palette=None` → `<ad>.png`. Bozuksa None (günlüğe uyarı)."""
    assets_dir = Path(assets_dir)
    try:
        meta = json.loads((assets_dir / f"{name}.json").read_text(encoding="utf-8"))
        fw, fh = int(meta["frame_w"]), int(meta["frame_h"])
        if default is None:
            default = palettes(assets_dir)[1]
        png = assets_dir / (f"{name}_{palette}.png" if palette is not None else f"{name}.png")
        if palette is not None and not png.exists():
            png = assets_dir / f"{name}_{default}.png"
        sheet = QImage(str(png))
        if sheet.isNull() or sheet.height() != fh or sheet.width() % fw:
            raise ValueError(f"PNG geçersiz: {png.name}")
        sheet = sheet.convertToFormat(QImage.Format_ARGB32)
        n = sheet.width() // fw
        ms = int(meta.get("ms", 700))
        state_ms = meta.get("state_ms") if isinstance(meta.get("state_ms"), dict) else {}
        states: dict[str, dict[str, Layer]] = {}
        for st, layers in meta["states"].items():
            states[st] = {}
            for side in ("back", "front"):
                idx = [int(i) for i in layers.get(side, [])]
                if any(not 0 <= i < n for i in idx):
                    raise ValueError(f"{st}.{side}: kare dışı indeks")
                states[st][side] = Layer([sheet.copy(i * fw, 0, fw, fh) for i in idx], int(layers.get("ms", state_ms.get(st, ms))))
        mouth = tuple(meta["mouth"]) if meta.get("mouth") else None
        pair = lambda v: (int(v[0]), int(v[1])) if v else None  # noqa: E731
        return Prop(name, fw, fh, int(meta["ax"]), int(meta["ay"]), mouth, states,
                    int(meta["fill_at"]) if meta.get("fill_at") is not None else None,
                    pair(meta.get("target")), pair(meta.get("door")))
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
    water_dx: int = WATER_GAP   # su kabı, mama kabının x'inden bu kadar sağda (sürüklenince değişir; negatif = solda)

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
        return self.x + (self.water_dx if kind == "water" else 0)

    def set_bowl_x(self, kind: str, x: int) -> None:
        """Tek bir kabı yerine koyar (öbürü yerinde kalır)."""
        if kind == "water":
            self.water_dx = int(x) - self.x
        else:
            self.water_dx += self.x - int(x)   # su kabı yerinde kalsın
            self.x = int(x)

    def stand_spot(self, kind: str) -> tuple[int, bool]:
        """(kedinin zemin noktası x'i, sola mı bakar)."""
        right = self.water_dx >= 0 if kind == "water" else self.water_dx < 0   # iki kabın dış yanında durur
        return self.bowl_x(kind) + (BOWL_DX if right else -BOWL_DX), right

    def clamp(self, lo: int, hi: int) -> None:
        """Kedinin iki durak noktası da [lo, hi] içinde kalsın."""
        for k in KINDS:
            self.set_bowl_x(k, max(lo + BOWL_DX, min(self.bowl_x(k), hi - BOWL_DX)))

    def fits(self, lo: int, hi: int) -> bool:
        return all(lo + BOWL_DX <= self.bowl_x(k) <= hi - BOWL_DX for k in KINDS) and abs(self.water_dx) >= BOWL_GAP

    def to_dict(self) -> dict:
        return {"x": int(self.x), "water_dx": int(self.water_dx), "food": round(self.food, 3), "water": round(self.water, 3), "palette": self.palette}

    @classmethod
    def from_dict(cls, raw: object, default_x: int, default_palette: str, known: list[str]) -> "Bowls":
        raw = raw if isinstance(raw, dict) else {}

        def num(k: str, d: float) -> float:
            v = raw.get(k, d)
            return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else d

        pal = raw.get("palette")
        return cls(x=int(num("x", default_x)), water_dx=int(num("water_dx", WATER_GAP)), food=min(1.0, max(0.0, num("food", 0.5))),
                   water=min(1.0, max(0.0, num("water", 0.5))),
                   palette=pal if pal in known else default_palette)


LITTER_DX = 69        # açık kum kabı: kedi kabın zemin noktasının bu kadar solunda (sola bakarken sağında) durur
HOODED_DX = 92        # kapaklı kum kabı
HOODED_OUT_DX = 33    # çıkışta kedinin zemin noktası, girdiği yönün ters yönünde kabın ax'ından bu kadar uzakta başlar
HOODED_OUT_WALK = 130
LITTER_MARGIN = HOODED_OUT_WALK + 4   # kum kabının zemin noktası kenarlardan en az bu kadar içeride
BOWL_GAP = WATER_GAP            # iki kap arası en az (zemin noktaları)
LITTER_GAP = 130                # kum kabı ile bir kap arası en az
LITTER_NAME = {"open": "prop_litter_box", "hooded": "prop_litter_hooded"}


@dataclass
class Litter:
    """Kum kabı: konum (kabın zemin noktası x'i), tip (açık/kapaklı), kum paleti, durum (clean/used/wobble)."""
    x: int
    type: str = "open"
    palette: str = "gri"
    state: str = "clean"
    flip: bool = False        # kapaklı kap: kapı sağda (kedi kabın sağından gelir)
    sand: float = 1.0         # kum seviyesi 0.2..1 (yalnız mini oyun yakın planında görünür)

    def stand_spot(self, from_x: int) -> tuple[int, bool]:
        """(kedinin zemin noktası x'i, sola mı bakar): kedi kabın hangi yanındaysa o yandan girer."""
        dx = HOODED_DX if self.type == "hooded" else LITTER_DX
        return (self.x + dx, True) if from_x > self.x else (self.x - dx, False)

    def clamp(self, lo: int, hi: int) -> None:
        m = LITTER_MARGIN
        self.x = max(lo + m, min(self.x, hi - m))

    def fits(self, lo: int, hi: int) -> bool:
        return lo + LITTER_MARGIN <= self.x <= hi - LITTER_MARGIN

    def clean(self) -> None:
        self.state = "clean"

    def to_dict(self) -> dict:
        return {"x": int(self.x), "type": self.type, "palette": self.palette,
                "state": "used" if self.state != "clean" else "clean", "sand": round(self.sand, 3)}

    @classmethod
    def from_dict(cls, raw: object, default_x: int, info: dict) -> "Litter":
        raw = raw if isinstance(raw, dict) else {}
        types = [t["id"] for t in info["types"]]
        pals = [p["id"] for p in info["palettes"]]
        x = raw.get("x")
        x = int(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else default_x
        t = raw.get("type") if raw.get("type") in types else (info["default_type"] or "open")
        pal = raw.get("palette") if raw.get("palette") in pals else (info["default_palette"] or "gri")
        sand = raw.get("sand")
        sand = min(1.0, max(0.2, float(sand))) if isinstance(sand, (int, float)) and not isinstance(sand, bool) else 1.0
        return cls(x=x, type=t, palette=pal, state="used" if raw.get("state") == "used" else "clean", sand=sand)


def positions(bowls: Bowls, litter: Litter) -> dict[str, int]:
    return {"food": bowls.bowl_x("food"), "water": bowls.bowl_x("water"), "litter": litter.x}


def _range(kind: str, lo: int, hi: int) -> tuple[int, int]:
    return (lo + LITTER_MARGIN, hi - LITTER_MARGIN) if kind == "litter" else (lo + BOWL_DX, hi - BOWL_DX)


def _gap(a: str, b: str) -> int:
    return LITTER_GAP if "litter" in (a, b) else BOWL_GAP


def clamp_drag(kind: str, x: int, pos: dict[str, int], lo: int, hi: int) -> int:
    """Sürükleme sırasında eşyanın x'i: yalnız ekranın kullanılabilir alanı [lo, hi] ile sınırlı;
    diğer eşyaların üstünden/arkasından serbestçe geçer (çakışma bırakınca çözülür: snap_free)."""
    lo_k, hi_k = _range(kind, lo, hi)
    return max(lo_k, min(int(x), hi_k))


def snap_free(kind: str, x: int, pos: dict[str, int], lo: int, hi: int, fallback: int | None = None) -> int:
    """Bırakma anında: x boşsa aynen; çakışıyorsa bırakılan noktaya en yakın boş x (iki yandan hangisi yakınsa,
    o yanda yer yoksa öbür yan). Hiç yer yoksa `fallback` (sürükleme başındaki x)."""
    lo_k, hi_k = _range(kind, lo, hi)
    others = [(o, ox) for o, ox in pos.items() if o != kind]

    def free(c: int) -> bool:
        return lo_k <= c <= hi_k and all(abs(c - ox) >= _gap(kind, o) for o, ox in others)

    x = max(lo_k, min(int(x), hi_k))
    if free(x):
        return x
    cands = [c for c in {v for o, ox in others for v in (ox - _gap(kind, o), ox + _gap(kind, o))} | {lo_k, hi_k} if free(c)]
    if not cands:
        return pos[kind] if fallback is None else fallback
    return min(cands, key=lambda c: (abs(c - x), c))


def layout_ok(bowls: Bowls, litter: Litter, lo: int, hi: int) -> bool:
    """Kayıtlı yerleşim ekrana sığıyor ve eşyalar çakışmıyor mu (çözünürlük değiştiyse False)."""
    if not (bowls.fits(lo, hi) and litter.fits(lo, hi)):
        return False
    return all(abs(litter.x - bowls.bowl_x(k)) >= LITTER_GAP for k in KINDS)
