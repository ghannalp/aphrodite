"""Durum grafı: kedi bir durumdan ötekine yalnızca geçiş animasyonlarıyla gider (ani atlama yok)."""
from __future__ import annotations

from collections import deque

SIDE_SLEEP = ("sleep", "sleep_curl", "sleep_side")   # yandan uyku pozları; aralarında uykuda poz değişir
SLEEP_STATES = SIDE_SLEEP + ("sleep_front",)          # hepsi "uyku" sayılır
FRONT_STATES = ("sit_corner", "loaf_front", "sleep_front", "kneading")   # önden görünüm (aynalanmaz)
# Av durumları: stalk (sinsi yürüyüş), crouch (çömelme), pounced (atılma bitti, konma bekliyor; döngüsü yok).
# `pounced` yalnızca av planında geçilir; BFS yolu ona uğramaz (çıkışı tek yönlü).
HUNT_STATES = ("stalk", "crouch")
STATES = ("walk", "stand", "sit", "loaf", "sit_corner", "loaf_front", "kneading", "run", "eat", "drink", "litter", "litter_up", "litter_hood", "pet") + SLEEP_STATES + HUNT_STATES

# GRAPH[kaynak][hedef] = geçiş animasyonunun adı. Boş ad "" = animasyon gerekmez
# (yürümeden ayakta durmaya geçiş: çizilmedi, yürüyüşün ilk karesi ayakta pozdan ayırt edilemez).
GRAPH: dict[str, dict[str, str]] = {
    "walk": {"stand": "", "run": "walk_to_run"},
    "run": {"walk": "run_to_walk"},
    "stand": {"walk": "stand_to_walk", "sit": "stand_to_sit", "stalk": "stand_to_stalk", "eat": "stand_to_eat",
              "drink": "stand_to_drink",
              "litter": "litter_in", "litter_hood": "litter_hooded_in"},
    "eat": {"stand": "eat_to_stand"},
    # kum kabı: açık tip stand → litter (çömelme) → litter_up (kumda ayakta) → stand; kapaklı tip kabın içinde (gizli)
    "litter": {"litter_up": "litter_cover"}, "litter_up": {"stand": "litter_out"},
    "litter_hood": {"stand": "litter_hooded_out"},
    "drink": {"stand": "drink_to_stand"},
    "stalk": {"stand": "stalk_to_stand", "crouch": "stalk_to_crouch"},
    "crouch": {"pounced": "pounce"},
    "pounced": {"sit": "pounce_missed"},   # yakalama için av planı `pounce_caught`'ı ayrıca seçer
    "sit": {"stand": "sit_to_stand", "loaf": "sit_to_loaf", "sit_corner": "sit_to_corner", "pet": "sit_to_pet"},
    "pet": {"sit": "pet_to_sit"},
    "sit_corner": {"sit": "corner_to_sit"},
    "loaf": {"sit": "loaf_to_sit", "sleep": "loaf_to_sleep", "loaf_front": "loaf_to_front"},
    "loaf_front": {"loaf": "front_to_loaf", "sleep_front": "front_to_sleep_front", "kneading": "front_to_knead"},
    "kneading": {"loaf_front": "knead_to_front"},
    "sleep_front": {"loaf_front": "sleep_front_to_front"},
    "sleep": {"loaf": "sleep_to_loaf", "sleep_curl": "sleep_to_curl", "sleep_side": "sleep_to_side"},
    "sleep_curl": {"sleep": "curl_to_sleep"},
    "sleep_side": {"sleep": "side_to_sleep"},
}

# Her durumun döngü animasyonu
IDLE_ANIM = {"walk": "walk", "stand": "stand_idle", "sit": "sit_idle", "loaf": "loaf_idle", "sleep": "sleep",
             "sleep_curl": "sleep_curl", "sleep_side": "sleep_side",
             "sit_corner": "sit_corner", "loaf_front": "loaf_front", "sleep_front": "sleep_front",
             "kneading": "knead_loop", "stalk": "stalk", "crouch": "crouch", "run": "run", "eat": "eat", "drink": "drink",
             "litter": "litter_squat", "litter_up": "litter_squat", "litter_hood": "litter_hooded_wait", "pet": "pet_purr"}

# Mikro hareketler: durum → (kısa animasyon, ağırlık). Uyku ve yürüme döngüsünde nefes/adım zaten sürer.
MICRO: dict[str, list[tuple[str, float]]] = {
    "walk": [],
    "stand": [("stand_blink", 6.0), ("stand_look_around", 1.2), ("stand_stretch", 0.5), ("stand_tail_swish", 0.8),
              ("stand_watch", 0.3)],
    "sit": [("sit_blink", 6.0), ("sit_lick", 1.0), ("sit_yawn", 0.6), ("sit_look_around", 1.5),
            ("sit_ear_twitch", 1.0), ("sit_tail_swish", 1.0), ("sit_watch", 0.4)],
    "loaf": [("loaf_blink", 6.0), ("loaf_lick", 0.8), ("loaf_look_around", 1.2), ("loaf_stretch", 0.5),
             ("loaf_tail_swish", 0.8), ("loaf_watch", 0.3)],
    "sleep": [("sleep_twitch", 1.0), ("sleep_sigh", 1.0)],
    "sleep_curl": [],
    "sleep_side": [],
    "sit_corner": [],   # döngünün içinde göz kırpma var; `front_blink` loaf_front pozunda çizildi, burada oynamaz
    "loaf_front": [("front_blink", 6.0), ("front_slow_blink", 1.0), ("knead", 2.0)],
    "kneading": [],
    "sleep_front": [],
    "stalk": [],
    "crouch": [("crouch_wiggle", 1.0)],
    "run": [],
    "eat": [],
    "drink": [],
    "litter": [], "litter_up": [], "litter_hood": [],
    "pet": [],   # mırlama döngüsü sürerken mikro yok
}
# Yalnız duvar kenarında, kenara dönükken oynar (brain `_plan_scratch`); MICRO'da değil.
SPECIAL_MICROS = ("wall_scratch", "loaf_head_track", "head_rub")   # head_rub: imleç yakında dururken oturan kedide (brain.on_cursor)
# Av ve koşu zincirlerinin parçaları (brain planlar; GRAPH'ta tek yönlü ya da koşullu olanlar)
HUNT_ACTIONS = ("stand_to_stalk", "stalk", "stalk_to_stand", "stalk_to_crouch", "crouch", "crouch_wiggle", "pounce",
                "pounce_caught", "pounce_missed")
RUN_ACTIONS = ("run", "run_hop", "walk_to_run", "run_to_walk", "walk_sniff", "walk")
# Birden çok durumda oynayabilen mikrolar: başladığı ve bittiği durum, o anki durumdur
SHARED_MICROS: set[str] = set()
# Bir dilim sonunda mikro oynama olasılığı (uykuda nadir)
MICRO_CHANCE = {"sleep": 0.2}
MICRO_CHANCE_DEFAULT = 0.85

# Her animasyonun başladığı ve bittiği durum (sınama ve beyin için)
ANIM_STATES: dict[str, tuple[str, str]] = {
    "walk": ("walk", "walk"),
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
    "walk_sniff": ("walk", "walk"), "sit_idle_b": ("sit", "sit"), "loaf_idle_b": ("loaf", "loaf"),
    # sürüm 2 eki-3
    "turn": ("stand", "stand"),   # ayaktan ayakta; son kare AYNALI stand_idle (yön değişir)
    "loaf_tail_swish": ("loaf", "loaf"), "stand_tail_swish": ("stand", "stand"),
    "wall_scratch": ("stand", "stand"), "loaf_head_track": ("loaf", "loaf"),
    "crouch_wiggle": ("crouch", "crouch"),
    "pounce_caught": ("pounced", "sit"),
    "knead": ("loaf_front", "loaf_front"), "knead_loop": ("kneading", "kneading"),
    "run_hop": ("run", "run"), "walk_sniff": ("walk", "walk"),
    "front_blink": ("loaf_front", "loaf_front"), "front_slow_blink": ("loaf_front", "loaf_front"),
    "sit_wait_bowl": ("sit", "sit"),
    "drag_scruff": ("stand", "stand"), "scruff_land": ("stand", "stand"),
    "litter_squat": ("litter", "litter"), "head_rub": ("sit", "sit"), "pet_purr": ("pet", "pet"),
    "litter_hooded_wait": ("litter_hood", "litter_hood"),
}
for _st in ("sit_corner", "loaf_front", "sleep_front", "stalk", "crouch", "run", "eat", "drink", "pet"):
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
