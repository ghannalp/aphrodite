"""Durum grafı: kedi bir durumdan ötekine yalnızca geçiş animasyonlarıyla gider (ani atlama yok)."""
from __future__ import annotations

from collections import deque

STATES = ("walk", "stand", "sit", "loaf", "sleep")

# GRAPH[kaynak][hedef] = geçiş animasyonunun adı. Boş ad "" = animasyon gerekmez
# (yürümeden ayakta durmaya geçiş; v1'de ayrı animasyon yok).
GRAPH: dict[str, dict[str, str]] = {
    "walk": {"stand": ""},
    "stand": {"walk": "", "sit": "stand_to_sit"},
    "sit": {"stand": "sit_to_stand", "loaf": "sit_to_loaf"},
    "loaf": {"sit": "loaf_to_sit", "sleep": "loaf_to_sleep"},
    "sleep": {"loaf": "sleep_to_loaf"},
}

# Her durumun döngü animasyonu
IDLE_ANIM = {"walk": "walk", "stand": "stand_idle", "sit": "sit_idle", "loaf": "loaf_idle", "sleep": "sleep"}

# Mikro hareketler: durum → (kısa animasyon, ağırlık). Uyku ve yürüme döngüsünde nefes/adım zaten sürer.
MICRO: dict[str, list[tuple[str, float]]] = {
    "walk": [],
    "stand": [("stand_blink", 6.0), ("stand_stretch", 0.4)],
    "sit": [("sit_blink", 6.0), ("sit_lick", 1.0), ("sit_yawn", 0.5)],
    "loaf": [("loaf_blink", 6.0), ("loaf_lick", 0.8)],
    "sleep": [],
}

# Her animasyonun başladığı ve bittiği durum (sınama ve beyin için)
ANIM_STATES: dict[str, tuple[str, str]] = {
    "walk": ("walk", "walk"), "turn": ("walk", "walk"),
    "stand_idle": ("stand", "stand"), "sit_idle": ("sit", "sit"),
    "loaf_idle": ("loaf", "loaf"), "sleep": ("sleep", "sleep"),
    "stand_blink": ("stand", "stand"), "sit_blink": ("sit", "sit"), "loaf_blink": ("loaf", "loaf"),
    "loaf_stretch": ("loaf", "loaf"), "sit_yawn": ("sit", "sit"), "stand_stretch": ("stand", "stand"),
    "sit_lick": ("sit", "sit"), "loaf_lick": ("loaf", "loaf"),
}
for _src, _edges in GRAPH.items():
    for _dst, _name in _edges.items():
        if _name:
            ANIM_STATES[_name] = (_src, _dst)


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
