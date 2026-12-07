import itertools

from aphrodite import states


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
