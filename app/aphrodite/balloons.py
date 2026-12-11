"""Balonlar: kedinin başının üstünde kısa süre beliren küçük simgeler (docs/sprite-format.md "Eki-5").

`BalloonPlayer` yalnız zamanı kareye çevirir (intro → loop → outro); `BalloonDirector` ne zaman gösterileceğine karar
verir (nadir ve sakin: genel bekleme + tür başına bekleme). Balon ASLA aynalanmaz; çapası kuyruk ucudur.
"""
from __future__ import annotations

import json
import logging
import random
import time
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtGui import QImage

from .sprites import Frame, _cropped

log = logging.getLogger(__name__)

KINDS = ("angry", "heart", "drop", "food", "zzz", "exclaim", "question")
HOLD_S = {"angry": (2.5, 3.5), "heart": (2.5, 3.5), "drop": (3.0, 4.0), "food": (3.0, 4.0),
          "zzz": (4.0, 6.0), "exclaim": (1.5, 2.5), "question": (2.5, 3.5)}
GLOBAL_GAP_S = 90.0          # kendiliğinden gelen balonlar arası en az süre
USER_GAP_S = 6.0             # kullanıcı etkileşimiyle gelenler (tutma, tıklama) için
KIND_COOLDOWN_S = {"angry": 30.0, "heart": 120.0, "drop": 900.0, "food": 900.0, "zzz": 600.0,
                   "exclaim": 120.0, "question": 120.0}
NEED_CHANCE = 0.5            # aç/susamış balonu: her uygun eylem sınırında bu olasılıkla
ZZZ_CHANCE = 0.35


@dataclass
class BalloonDef:
    name: str
    frames: list[Frame]
    intro: list[int]
    loop: list[int]
    outro: list[int]
    ms_intro: int
    ms_loop: int
    ms_outro: int


@dataclass
class BalloonSet:
    defs: dict[str, BalloonDef] = field(default_factory=dict)   # tür ("food") → tanım
    head_top: dict[str, tuple[int, int]] = field(default_factory=dict)
    gap: int = 2


def _load_def(assets_dir: Path, name: str) -> BalloonDef:
    meta = json.loads((assets_dir / f"{name}.json").read_text(encoding="utf-8"))
    fw, fh, n = int(meta["frame_w"]), int(meta["frame_h"]), int(meta["frames"])
    sheet = QImage(str(assets_dir / f"{name}.png"))
    if sheet.isNull() or sheet.width() != fw * n or sheet.height() != fh:
        raise ValueError("PNG okunamadı ya da boyutu yanlış")
    sheet = sheet.convertToFormat(QImage.Format_ARGB32)
    ax, ay = int(meta["ax"]), int(meta["ay"])
    frames = [_cropped(sheet.copy(i * fw, 0, fw, fh), 100, ax, ay, 0) for i in range(n)]
    seqs = []
    for k in ("intro", "loop", "outro"):
        s = [int(i) for i in meta.get(k, [])]
        if any(not 0 <= i < n for i in s):
            raise ValueError(f"{k}: kare numarası geçersiz")
        seqs.append(s)
    if not seqs[1]:
        raise ValueError("loop boş")
    ms = meta.get("ms", {})
    return BalloonDef(name, frames, *seqs, int(ms.get("intro", 90)), int(ms.get("loop", 450)), int(ms.get("outro", 90)))


def load_balloons(assets_dir: Path) -> BalloonSet:
    """Manifestin `balloons` bölümünü yükler; bozuk/eksik olanı atlar, asla çökmez."""
    assets_dir = Path(assets_dir)
    out = BalloonSet()
    try:
        raw = json.loads((assets_dir / "manifest.json").read_text(encoding="utf-8")).get("balloons") or {}
        names = list(raw.get("names", []))
        out.gap = int(raw.get("gap", 2))
        out.head_top = {str(k): (int(v[0]), int(v[1])) for k, v in (raw.get("head_top") or {}).items()}
    except (OSError, ValueError, TypeError, IndexError) as e:
        log.warning("balon bölümü okunamadı: %s", e)
        return out
    for name in names:
        try:
            out.defs[str(name).removeprefix("balloon_")] = _load_def(assets_dir, name)
        except Exception as e:  # noqa: BLE001
            log.warning("balon atlandı: %s (%s)", name, e)
    return out


class BalloonPlayer:
    """Tek balon: `show(tür, süre)` ile başlar; `current()` o anki kareyi verir, bitince kendiliğinden kalkar."""

    def __init__(self, bset: BalloonSet, clock=time.monotonic) -> None:
        self.set, self._clock = bset, clock
        self._def: BalloonDef | None = None
        self._kind: str | None = None
        self._t0 = 0.0
        self._hold = 0.0
        self._last_point: tuple[int, int] | None = None

    @property
    def kind(self) -> str | None:
        return self._kind if self._def is not None else None

    def available(self, kind: str) -> bool:
        return kind in self.set.defs

    def show(self, kind: str, hold_s: float) -> bool:
        d = self.set.defs.get(kind)
        if d is None:
            return False
        self._def, self._kind, self._t0, self._hold = d, kind, self._clock(), hold_s
        return True

    def clear(self) -> None:
        self._def = self._kind = None

    def _phase(self) -> tuple[str, list[int], int, float] | None:
        """(evre, kare listesi, ms, evrenin başlangıcından geçen süre ms) ya da bitti → None."""
        d = self._def
        if d is None:
            return None
        e = (self._clock() - self._t0) * 1000.0
        i_len, l_len = len(d.intro) * d.ms_intro, self._hold * 1000.0
        o_len = len(d.outro) * d.ms_outro
        if e < i_len:
            return "intro", d.intro, d.ms_intro, e
        if e < i_len + l_len:
            return "loop", d.loop, d.ms_loop, e - i_len
        if e < i_len + l_len + o_len:
            return "outro", d.outro, d.ms_outro, e - i_len - l_len
        self.clear()
        return None

    def current(self) -> Frame | None:
        ph = self._phase()
        if ph is None:
            return None
        _, seq, ms, e = ph
        return self._def.frames[seq[int(e // ms) % len(seq)]]

    def ms_to_next(self) -> int | None:
        """Bir sonraki kare değişimine ms (balon yoksa None). Evre sonu da kare değişimidir; üst sınır 1 sn."""
        ph = self._phase()
        if ph is None:
            return None
        name, _, ms, e = ph
        d = self._def
        left = ms - (e % ms)
        if name == "loop":
            left = min(left, self._hold * 1000.0 - e)
        return max(10, min(1000, int(left) + 1))

    def head_point(self, anim_name: str, facing_left: bool, view: str = "side") -> tuple[int, int, int]:
        """Çapanın zemin noktasına göre yeri (dx, dy): sola bakışta dx ters (önden görünüm aynalanmaz).
        Listede olmayan animasyonda son nokta; hiç yoksa varsayılan (oturan kedi)."""
        pt = self.set.head_top.get(anim_name)
        if pt is not None:
            self._last_point = pt
        pt = self._last_point or self.set.head_top.get("sit_idle") or (15, -67)
        dx = -pt[0] if (facing_left and view != "front") else pt[0]
        return dx, pt[1] - self.set.gap


class BalloonDirector:
    """Ne zaman balon çıkacağı: nadir ve sakin. Olaylar (tutma, tıklama, av) anında; ihtiyaç/uyku balonları olasılıklı."""

    def __init__(self, player: BalloonPlayer, rng: random.Random | None = None, clock=time.monotonic) -> None:
        self.player, self.rng, self._clock = player, rng or random.Random(), clock
        self._last_any = -1e9
        self._last_kind: dict[str, float] = {}
        self._stats: dict[str, int] | None = None
        self._last_anim = ""
        self.enabled = True

    def trigger(self, kind: str, user: bool = False) -> bool:
        """Balonu göstermeyi dener (bekleme süreleri uygunsa). `user`: kullanıcı etkileşimi, kısa genel bekleme."""
        now = self._clock()
        if not self.enabled or not self.player.available(kind):
            return False
        if now - self._last_any < (USER_GAP_S if user else GLOBAL_GAP_S):
            return False
        if now - self._last_kind.get(kind, -1e9) < KIND_COOLDOWN_S[kind]:
            return False
        lo, hi = HOLD_S[kind]
        if not self.player.show(kind, self.rng.uniform(lo, hi)):
            return False
        self._last_any = self._last_kind[kind] = now
        return True

    def on_action(self, anim: str, needs, stats: dict[str, int]) -> None:
        """Her yeni eylemde: av/kaçırma olayları (sayaç farkı) + ihtiyaç ve uyku balonları."""
        prev, self._stats = self._stats, dict(stats)
        if prev is not None:
            if stats.get("caught", 0) > prev.get("caught", 0):
                self.trigger("heart")
            elif stats.get("missed", 0) > prev.get("missed", 0):
                self.trigger("question")
        started_stalk = anim == "stalk" and self._last_anim != "stalk"   # imleci fark edip sinsice yaklaşmaya başladı
        self._last_anim = anim
        if started_stalk:
            self.trigger("exclaim", user=True)
        if self.player.kind is not None:
            return
        if anim.startswith("sleep"):
            if self.rng.random() < ZZZ_CHANCE:
                self.trigger("zzz")
        elif needs is not None and not anim.startswith(("eat", "drink", "litter", "stand_to_eat", "stand_to_drink")):
            if needs.thirst >= 0.60 and self.rng.random() < NEED_CHANCE:
                self.trigger("drop")
            elif needs.hunger >= 0.60 and self.rng.random() < NEED_CHANCE:
                self.trigger("food")

    def on_grabbed(self) -> None:
        self.trigger("angry", user=True)

    def on_clicked(self) -> None:
        self.trigger("heart", user=True)
