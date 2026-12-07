"""İhtiyaçlar: 0..1 arası, 1 = ihtiyaç çok. Oranlar burada (ince ayar kullanıcıyla yapılır)."""
from __future__ import annotations

from dataclasses import dataclass, replace

# saniye başına değişim
ENERGY_TIRING = 1 / (3 * 3600)     # uyanıkken: 0'dan 1'e ~3 saat (1 = çok yorgun / uykusu var)
ENERGY_RESTING = 1 / (15 * 60)     # uyurken: 1'den 0'a ~15 dakika
HUNGER_RISE = 1 / (6 * 3600)
THIRST_RISE = 1 / (4 * 3600)
PLAY_RISE = 1 / (1.5 * 3600)
PLAY_FALL_WALKING = 1 / (10 * 60)  # yürürken oyun isteği azalır
ATTENTION_RISE = 1 / (3 * 3600)
EAT_FALL = 1 / 120                 # Adım 9'da bağlanır
DRINK_FALL = 1 / 60
ATTENTION_FALL_PET = 1 / 30        # Adım 10'da bağlanır


@dataclass
class Needs:
    energy: float = 0.3      # 1 = çok yorgun
    hunger: float = 0.2
    thirst: float = 0.2
    play: float = 0.2
    attention: float = 0.2


def _c(v: float) -> float:
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def tick(needs: Needs, dt_s: float, activity: str) -> Needs:
    """`activity`: o sırada yapılan şey (durum adı: sleep, walk, sit, loaf, stand; ileride eat/drink/pet)."""
    energy = needs.energy + (-ENERGY_RESTING if activity == "sleep" else ENERGY_TIRING) * dt_s
    hunger = needs.hunger + HUNGER_RISE * dt_s - (EAT_FALL * dt_s if activity == "eat" else 0)
    thirst = needs.thirst + THIRST_RISE * dt_s - (DRINK_FALL * dt_s if activity == "drink" else 0)
    play = needs.play + PLAY_RISE * dt_s - (PLAY_FALL_WALKING * dt_s if activity in ("walk", "play") else 0)
    attention = needs.attention + ATTENTION_RISE * dt_s - (ATTENTION_FALL_PET * dt_s if activity == "pet" else 0)
    return replace(needs, energy=_c(energy), hunger=_c(hunger), thirst=_c(thirst), play=_c(play),
                   attention=_c(attention))
