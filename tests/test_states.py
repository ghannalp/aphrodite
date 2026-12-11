import itertools

from aphrodite import states

ONE_WAY = {("stalk", "crouch"), ("crouch", "pounced"), ("pounced", "sit"),   # av atılışı tek yönlü
           ("stand", "litter"), ("litter", "litter_up"), ("litter_up", "stand"),   # kum kabı zinciri tek yönlü
           ("stand", "litter_hood"), ("litter_hood", "stand")}


def test_every_state_reachable_from_every_state():
    for a, b in itertools.permutations(states.STATES, 2):
        assert states.path(a, b), f"{a} → {b} yolu yok"
    for a in states.STATES:
        assert states.path(a, a) == []


def test_path_sleep_to_walk_goes_through_loaf_and_sit():
    p = states.path("sleep", "walk")
    assert p[:2] == ["sleep_to_loaf", "loaf_to_sit"]
    assert "sit_to_stand" in p


def test_graph_edges_are_symmetric_and_named():
    for a, edges in states.GRAPH.items():
        for b, name in edges.items():
            if (a, b) not in ONE_WAY:
                assert a in states.GRAPH[b]
            if name:
                assert states.ANIM_STATES[name] == (a, b)


def test_every_state_has_idle_loop_and_micro_except_sleep_and_walk():
    for s in states.STATES:
        assert s in states.IDLE_ANIM
    for s in ("stand", "sit", "loaf"):
        assert any(name.endswith("_blink") for name, _ in states.MICRO[s])


def test_sit_to_loaf_edge_name():
    assert states.GRAPH["sit"]["loaf"] == "sit_to_loaf"


def test_sleep_poses_return_through_sleep():
    assert states.path("sleep_curl", "loaf") == ["curl_to_sleep", "sleep_to_loaf"]
    assert states.path("sleep_side", "sleep_curl") == ["side_to_sleep", "sleep_to_curl"]
    for p in states.SLEEP_STATES:
        assert p in states.IDLE_ANIM


def test_every_exported_animation_is_known_to_states(assets_dir):
    """Manifestteki her animasyon durum grafında, mikrolarda ya da özel eylemlerde yer almalı (ulaşılabilir)."""
    import json
    names = json.loads((assets_dir / "manifest.json").read_text())["animations"]
    used = set(states.IDLE_ANIM.values()) | {n for e in states.GRAPH.values() for n in e.values() if n}
    used |= {n for ms in states.MICRO.values() for n, _ in ms}
    used |= set(states.SPECIAL_MICROS) | set(states.HUNT_ACTIONS) | set(states.RUN_ACTIONS)
    used |= {"turn", "walk_sniff", "run_hop", "sit_wait_bowl",
             "drag_scruff", "scruff_land"}   # sürükleme/bırakma: Cat yönetir
    used |= {"litter_in", "litter_squat", "litter_cover", "litter_out", "litter_hooded_in", "litter_hooded_out"}   # kum kabı: beyin seçer   # sit_wait_bowl: beyin boş kabın başında seçer
    drawn_missing = {"sit_idle_b", "loaf_idle_b", "stand_watch", "sit_watch", "loaf_watch"}
    pending_step10 = {"sit_to_pet", "pet_purr", "pet_to_sit", "head_rub"}   # TODO(Step 10): drawn and exported, not wired yet; remove when petting is coded
    for n in names:
        if n in pending_step10:
            continue
        assert n in used, f"{n} hiçbir yerde kullanılmıyor"
        assert n in states.ANIM_STATES, f"{n} ANIM_STATES'te yok"
    assert not (drawn_missing & set(names))   # çizilmeyenler manifestte yok
