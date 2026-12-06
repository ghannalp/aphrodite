"""Davranış beyni. (Adım 5'te yalnızca Action tanımı var; beyin Adım 6'da yazılır.)"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Action:
    anim: str                      # kütüphanedeki animasyon adı
    duration_s: float | None       # döngüler için süre; tek seferlik animasyonda None
    move_to_x: int | None = None   # yürüyüşte hedef (zemin noktası x'i)
    facing_left: bool = False      # bu eylem sırasında kedinin baktığı yön
