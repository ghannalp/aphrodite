"""Durum grafı: kedi bir durumdan ötekine yalnızca geçiş animasyonlarıyla gider (ani atlama yok)."""
from __future__ import annotations

from collections import deque

SIDE_SLEEP = ("sleep", "sleep_curl", "sleep_side")   # yandan uyku pozları; aralarında uykuda poz değişir
SLEEP_STATES = SIDE_SLEEP + ("sleep_front",)          # hepsi "uyku" sayılır
FRONT_STATES = ("sit_corner", "loaf_front", "sleep_front")   # önden görünüm (aynalanmaz)
STATES = ("walk", "stand", "sit", "loaf", "sit_corner", "loaf_front") + SLEEP_STATES

# GRAPH[kaynak][hedef] = geçiş animasyonunun adı. Boş ad "" = animasyon gerekmez
# (yürümeden ayakta durmaya geçiş; v1'de ayrı animasyon yok).
GRAPH: dict[str, dict[str, str]] = {
    "walk": {"stand": ""},
    "stand": {"walk": "", "sit": "stand_to_sit"},
    "sit": {"stand": "sit_to_stand", "loaf": "sit_to_loaf", "sit_corner": "sit_to_corner"},
    "sit_corner": {"sit": "corner_to_sit"},
    "loaf": {"sit": "loaf_to_sit", "sleep": "loaf_to_sleep", "loaf_front": "loaf_to_front"},
    "loaf_front": {"loaf": "front_to_loaf", "sleep_front": "front_to_sleep_front"},
    "sleep_front": {"loaf_front": "sleep_front_to_front"},
    "sleep": {"loaf": "sleep_to_loaf", "sleep_curl": "sleep_to_curl", "sleep_side": "sleep_to_side"},
    "sleep_curl": {"sleep": "curl_to_sleep"},
    "sleep_side": {"sleep": "side_to_sleep"},
}

# Her durumun döngü animasyonu
IDLE_ANIM = {"walk": "walk", "stand": "stand_idle", "sit": "sit_idle", "loaf": "loaf_idle", "sleep": "sleep",
             "sleep_curl": "sleep_curl", "sleep_side": "sleep_side",
             "sit_corner": "sit_corner", "loaf_front": "loaf_front", "sleep_front": "sleep_front"}

# Mikro hareketler: durum → (kısa animasyon, ağırlık). Uyku ve yürüme döngüsünde nefes/adım zaten sürer.
MICRO: dict[str, list[tuple[str, float]]] = {
    "walk": [],
    "stand": [("stand_blink", 6.0), ("stand_look_around", 1.2), ("stand_stretch", 0.4), ("stand_watch", 0.3)],
    "sit": [("sit_blink", 6.0), ("sit_lick", 1.0), ("sit_yawn", 0.5), ("sit_look_around", 1.5),
            ("sit_ear_twitch", 1.0), ("sit_tail_swish", 1.0), ("sit_watch", 0.4)],
    "loaf": [("loaf_blink", 6.0), ("loaf_lick", 0.8), ("loaf_look_around", 1.2), ("loaf_watch", 0.3)],
    "sleep": [("sleep_twitch", 1.0), ("sleep_sigh", 1.0)],
    "sleep_curl": [],
    "sleep_side": [],
    "sit_corner": [("front_blink", 6.0), ("front_slow_blink", 1.0)],
    "loaf_front": [("front_blink", 6.0), ("front_slow_blink", 1.0), ("knead", 2.0)],
    "sleep_front": [],
}
# Birden çok durumda oynayabilen mikrolar: başladığı ve bittiği durum, o anki durumdur
SHARED_MICROS = {"front_blink", "front_slow_blink"}
# Bir dilim sonunda mikro oynama olasılığı (uykuda nadir)
MICRO_CHANCE = {"sleep": 0.2}
MICRO_CHANCE_DEFAULT = 0.85

# Her animasyonun başladığı ve bittiği durum (sınama ve beyin için)
ANIM_STATES: dict[str, tuple[str, str]] = {
    "walk": ("walk", "walk"), "turn": ("walk", "walk"),
    "stand_idle": ("stand", "stand"), "sit_idle": ("sit", "sit"),
    "loaf_idle": ("loaf", "loaf"), "sleep": ("sleep", "sleep"),
    "stand_blink": ("stand", "stand"), "sit_blink": ("sit", "sit"), "loaf_blink": ("loaf", "loaf"),
    "loaf_stretch": ("loaf", "loaf"), "sit_yawn": ("sit", "sit"), "stand_stretch": ("stand", "stand"),
    "sit_lick": ("sit", "sit"), "loaf_lick": ("loaf", "loaf"),
    "sleep_curl": ("sleep_curl", "sleep_curl"), "sleep_side": ("sleep_side", "sleep_side"),
    "stand_look_around": ("stand", "stand"), "stand_watch": ("stand", "stand"),
    "sit_look_around": ("sit", "sit"), "sit_watch": ("sit", "sit"),
    "sit_ear_twitch": ("sit", "sit"), "sit_tail_swish": ("sit", "sit"),
    "loaf_look_around": ("loaf", "loaf"), "loaf_watch": ("loaf", "loaf"),
    "sleep_twitch": ("sleep", "sleep"), "sleep_sigh": ("sleep", "sleep"),
    "knead": ("loaf_front", "loaf_front"),
    "walk_sniff": ("walk", "walk"), "sit_idle_b": ("sit", "sit"), "loaf_idle_b": ("loaf", "loaf"),
}
for _st in ("sit_corner", "loaf_front", "sleep_front"):
    ANIM_STATES[_st] = (_st, _st)
for _src, _edges in GRAPH.items():
    for _dst, _name in _edges.items():
        if _name:
            ANIM_STATES[_name] = (_src, _dst)


def transition_of(anim: str, current: str) -> tuple[str, str]:
    """Animasyonun başladığı/bittiği durum; ortak mikrolarda o anki durum."""
    if anim in SHARED_MICROS:
        return (current, current)
    return ANIM_STATES[anim]


def path(src: str, dst: str) -> list[str]:
    """src'den dst'ye en kısa geçiş animasyonları dizisi (BFS). Aynı durumsa boş. "" = animasyonsuz geçiş."""
    if src == dst:
        return []
    prev: dict[str, tuple[str, str]] = {}
    seen = {src}
    q = deque([src])
    while q:
        cur = q.popleft()
        for nxt, name in GRAPH[cur].items():
            if nxt in seen:
                continue
            seen.add(nxt)
            prev[nxt] = (cur, name)
            if nxt == dst:
                out: list[str] = []
                node = dst
                while node != src:
                    node, edge = prev[node][0], prev[node][1]
                    out.append(edge)
                return out[::-1]
            q.append(nxt)
    raise ValueError(f"{src} → {dst} yolu yok")
