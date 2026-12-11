"""Ekran geometrisi: zemin ve sol/sağ sınırlar."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class World:
    floor_y: int   # zemin çizgisi (ekranın alt kenarı, piksel satırı numarası + 1)
    left: int      # sol sınır (dock'un sağı)
    right: int     # sağ sınır (ekranın sağ kenarı, dışlayıcı)

    def clamp_x(self, x: int, frame_w: int) -> int:
        """Karenin SOL kenarını [left, right - frame_w] aralığına sıkıştırır."""
        return max(self.left, min(x, self.right - frame_w))

    def clamp_anchor(self, x: int, frame_w: int) -> int:
        """Kedinin zemin noktasını (kare ortası varsayımıyla) tüm kare ekranda kalacak şekilde sıkıştırır."""
        half = frame_w // 2
        return self.clamp_x(x - half, frame_w) + half

    @classmethod
    def from_screen(cls, screen) -> "World":
        g = screen.geometry()
        return cls(floor_y=g.bottom() + 1, left=screen.availableGeometry().left(), right=g.right() + 1)
