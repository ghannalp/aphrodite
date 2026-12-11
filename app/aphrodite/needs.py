"""İhtiyaçlar (0..1). hunger/thirst/toilet: 1 = çok acil. energy: 1 = dinç. mood: 1 = keyifli.
Oranlar burada (ince ayar kullanıcıyla yapılır). Kedi asla hasta olmaz: ihtiyaçlar "acil" düzeyinde (NEED_CAP) takılı kalır.
Uygulama kapalıyken geçen süre açılışta `catch_up` ile işlenir.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

# saniye başına değişim
ENERGY_DRAIN = 1 / (3 * 3600)       # uyanıkken: dolu → boş ~3 saat
ENERGY_RESTING = 1 / (15 * 60)      # uyurken: boş → dolu ~15 dakika
HUNGER_RISE = 1 / (10 * 3600)       # 0 → orta ~6 sa, → acil ~8,5 sa
THIRST_RISE = 1 / (7 * 3600)        # 0 → orta ~4,2 sa, → acil ~6 sa
TOILET_RISE = 1 / (8 * 3600)
MOOD_FALL = 1 / (10 * 3600)         # ilgisiz kalınca yavaş düşer
MOOD_FLOOR = 0.25                   # keyif bundan aşağı düşmez
CLAWS_RISE = 0.60 / (6 * 3600)      # tırnak: ~6 saatte "orta"ya ulaşır → günde birkaç kez duvarda törpüler
EAT_FALL = 1 / 10                   # en kötü durumda (0,95 → tok 0,10) yeme ≈ 8,5 sn
DRINK_FALL = 1 / 8                  # içme ≈ 6,8 sn
TOILET_FALL = 1 / 40
MOOD_RISE_PET = 1 / 60              # sevilirken (Adım 10)
MOOD_RISE_PLAY = 1 / 300            # koşarken/avlanırken

NEED_CAP = 0.95                     # "acil" düzeyinde takılır (asla daha kötü olmaz)
MILD, MEDIUM, URGENT = 0.35, 0.60, 0.85
SLEEP_NOW_ENERGY = 0.10             # bunun altında kedi olduğu yerde uyur
CATCH_UP_MAX_S = 3 * 24 * 3600      # kapalı kalma süresi en çok bu kadar işlenir (zaten acilde takılır)

# Kaplar/kum kabı çizimleri gelene kadar bu davranışlar kapalı: ihtiyaç modeli işler, ama kedi özel bir şey yapmaz.
FEATURES = {"bowls": True, "litter": True, "claws": True}



@dataclass
class Needs:
    energy: float = 0.7
    hunger: float = 0.2
    thirst: float = 0.2
    toilet: float = 0.1
    mood: float = 0.6
    claws: float = 0.1       # 1 = çok uzun; wall_scratch sıfırlar


def _c(v: float, hi: float = 1.0) -> float:
    return 0.0 if v < 0.0 else hi if v > hi else v


def level(v: float) -> int:
    """Eksiklik düzeyi: 0 yok · 1 hafif · 2 orta · 3 acil."""
    return 3 if v >= URGENT else 2 if v >= MEDIUM else 1 if v >= MILD else 0


def tick(needs: Needs, dt_s: float, activity: str, claws_speed: float = 1.0) -> Needs:
    """`activity`: durum adı (sleep, walk, run, ...; ileride eat/drink/litter/pet)."""
    sleeping = activity.startswith("sleep")
    energy = needs.energy + (ENERGY_RESTING if sleeping else -ENERGY_DRAIN) * dt_s
    hunger = needs.hunger + HUNGER_RISE * dt_s - (EAT_FALL * dt_s if activity == "eat" else 0)
    thirst = needs.thirst + THIRST_RISE * dt_s - (DRINK_FALL * dt_s if activity == "drink" else 0)
    toilet = needs.toilet + TOILET_RISE * dt_s - (TOILET_FALL * dt_s if activity.startswith("litter") else 0)
    claws = needs.claws + CLAWS_RISE * claws_speed * dt_s
    mood = needs.mood - MOOD_FALL * dt_s
    if activity == "pet":
        mood += MOOD_RISE_PET * dt_s
    elif activity in ("run", "stalk", "crouch", "hunt"):
        mood += MOOD_RISE_PLAY * dt_s
    if mood < needs.mood:   # yalnızca düşerken tabana takılır (taban altındaysa yükselmez, düşmez)
        mood = max(mood, min(needs.mood, MOOD_FLOOR))
    return Needs(energy=_c(energy), hunger=_c(hunger, NEED_CAP), thirst=_c(thirst, NEED_CAP),
                 toilet=_c(toilet, NEED_CAP), mood=_c(mood), claws=_c(claws, NEED_CAP))


def catch_up(needs: Needs, elapsed_s: float) -> Needs:
    """Uygulama kapalıyken geçen süre: açlık/susuzluk/tuvalet artar (acilde takılır), kedi dinlenmiş sayılır, keyif yavaş düşer."""
    t = max(0.0, min(elapsed_s, CATCH_UP_MAX_S))
    mood = max(min(needs.mood, MOOD_FLOOR), needs.mood - MOOD_FALL * t)
    return Needs(energy=_c(needs.energy + t / (30 * 60)), hunger=_c(needs.hunger + HUNGER_RISE * t, NEED_CAP),
                 thirst=_c(needs.thirst + THIRST_RISE * t, NEED_CAP), toilet=_c(needs.toilet + TOILET_RISE * t, NEED_CAP),
                 mood=mood, claws=_c(needs.claws + CLAWS_RISE * t, NEED_CAP))


def bump_mood(needs: Needs, delta: float) -> Needs:
    return replace(needs, mood=_c(needs.mood + delta))


def reset_claws(needs: Needs) -> Needs:
    return replace(needs, claws=0.0)


def drain_energy(needs: Needs, amount: float) -> Needs:
    return replace(needs, energy=_c(needs.energy - amount))


def most_urgent(needs: Needs, features: dict[str, bool] | None = None) -> str | None:
    """Öncelik: tuvalet > su > yemek > uyku > tırnak. Yalnızca "orta" ya da "acil" olan ve özelliği açık olan döner.
    energy < %10 ise (kaplar kapalı olsa da) "sleep": olduğu yerde uyur."""
    f = FEATURES if features is None else features
    if needs.energy < SLEEP_NOW_ENERGY:
        return "sleep"
    if f.get("litter") and level(needs.toilet) >= 2:
        return "toilet"
    if f.get("bowls") and level(needs.thirst) >= 2:
        return "water"
    if f.get("bowls") and level(needs.hunger) >= 2:
        return "food"
    if f.get("claws") and level(needs.claws) >= 2:
        return "claws"
    return None
