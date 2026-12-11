"""İmleç avı: imleç izleyici (yakın + hareketsiz mi), yakalama ölçüsü, kafa takibi (loaf_head_track) hesapları.

Saf mantık; Qt'ye bağlı değil. İmleç konumu `QCursor.pos()`'tan gelir ve yalnızca XWayland pencereleri üstündeyken
günceldir (bilinen sınır): veri eski/değişmez kalabilirse kedi yalnızca BİR kez avlanır, sonra imlecin yeniden
hareket ettiğini görmeden (yeniden "silahlanma") tekrar avlanmaz.
"""
from __future__ import annotations

import math

NEAR_PX = 300.0          # av başlama uzaklığı (imleç – kedi gövdesi)
GIVEUP_PX = 430.0        # imleç bundan uzağa giderse vazgeç (histerezis: 300'den geniş)
STILL_S = 2.0            # imleç bu kadar süre kıpırdamazsa av/izleme tetiklenir
STILL_PX = 4.0           # "kıpırdamadı" toleransı
REARM_PX = 40.0          # yeni av için imlecin başlangıç noktasından en az bu kadar oynaması gerekir
HUNT_MIN_ENERGY = 0.40   # bunun altında kedi avlanmaz (yalnız izler)
BODY_HEIGHT_PX = 45      # kedi gövdesinin zeminden orta yüksekliği (uzaklık ölçüsü için)

# Pounce geometrisi (kare ölçümü, 2026-12-11): ax=48; atılış dx toplamı 36; konma karesinde pati ucu ileri ax'tan +62 px.
# Çömelme anında imleç ileride POUNCE_REACH px olmalı. Yakalama: konma sonrası imleç kedinin önünde
# [CATCH_NEAR, CATCH_FAR] px aralığında (pati altı) ve yeterince alçakta ise.
POUNCE_REACH = 80
CATCH_NEAR = 6           # pati/baş altı: imleç kedinin ön yarısındaysa da değmiş sayılır
CATCH_FAR = 76           # pati ucu (+62) + imleç/pati yarıçapı payı
CATCH_MAX_HEIGHT = 120   # imleç zeminden bu kadar yüksekteyse pati yetişmez


def dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class CursorTracker:
    """İmleç hareketsizliğini ve yeniden silahlanmayı izler."""

    def __init__(self) -> None:
        self.pos: tuple[int, int] | None = None
        self._anchor: tuple[int, int] | None = None   # hareketsizlik ölçüsünün başladığı nokta
        self._since = 0.0
        self._origin: tuple[int, int] | None = None   # silahlanma ölçüsünün başladığı nokta
        self.armed = False                            # başlangıçta kapalı: eski/değişmez veriyle av tetiklenmez

    def update(self, now_s: float, pos: tuple[int, int] | None) -> None:
        if pos is None:
            return
        self.pos = pos
        if self._anchor is None or dist(pos, self._anchor) > STILL_PX:
            self._anchor, self._since = pos, now_s
        if self._origin is None:
            self._origin = pos
        elif not self.armed and dist(pos, self._origin) >= REARM_PX:
            self.armed = True

    def still_for(self, now_s: float) -> float:
        return 0.0 if self._anchor is None else now_s - self._since

    def consume(self) -> None:
        """Bir av/izleme bitti: imleç yeniden oynayana kadar yeni av yok."""
        self.armed = False
        self._origin = self.pos

    def near(self, cat_x: float, floor_y: float, limit: float = NEAR_PX) -> bool:
        return self.pos is not None and dist(self.pos, (cat_x, floor_y - BODY_HEIGHT_PX)) <= limit

    def triggered(self, now_s: float, cat_x: float, floor_y: float) -> bool:
        """İmleç yakında, STILL_S saniyedir kıpırdamıyor ve silahlı mı."""
        return self.armed and self.still_for(now_s) >= STILL_S and self.near(cat_x, floor_y)


def is_caught(cursor: tuple[int, int] | None, cat_x: float, floor_y: float, facing_left: bool) -> bool:
    """Atılıştan sonra pati imlecin üstünde mi (kedi `cat_x`'te, imleç önünde CATCH aralığında)."""
    if cursor is None:
        return False
    ahead = (cat_x - cursor[0]) if facing_left else (cursor[0] - cat_x)
    return CATCH_NEAR <= ahead <= CATCH_FAR and (floor_y - cursor[1]) <= CATCH_MAX_HEIGHT


# --- loaf_head_track: yön çizelgesi ---
def track_index(cat_x: float, floor_y: float, cursor: tuple[int, int] | None, facing_left: bool,
                levels: int, step: int, back: int, head_h: int = 35) -> int:
    """Hedef kare: taraf × back + yükseklik (0 = önde/düz, 1 basamak = `step` derece). İmleç yoksa 0."""
    if cursor is None:
        return 0
    dx = cursor[0] - cat_x
    front = dx <= 0 if facing_left else dx >= 0
    up = max(0.0, (floor_y - head_h) - cursor[1])
    elev = math.degrees(math.atan2(up, max(1.0, abs(dx))))
    h = min(levels - 1, int(round(elev / step)))
    return (0 if front else back) + h


def track_step(i: int, target: int, back: int) -> int:
    """Bir sonraki kare: aynı tarafta komşuya, taraf değişecekse önce yüksekliği 0'a indirip 0 ↔ back geçişi."""
    si, hi = (0, i) if i < back else (1, i - back)
    st, ht = (0, target) if target < back else (1, target - back)
    if si == st:
        return i + (ht > hi) - (ht < hi)
    if hi > 0:
        return i - 1
    return st * back
