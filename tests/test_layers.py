from aphrodite.app import layer_mode_for


def test_walking_and_sitting_cat_is_behind_props():
    for a in ("walk", "sit_idle", "sleep", "sit_wait_bowl", "litter_hooded_wait", ""):
        assert layer_mode_for(a) == ("behind", None)


def test_interaction_uses_sandwich():
    assert layer_mode_for("eat") == ("eat", "food")
    assert layer_mode_for("drink_to_stand") == ("eat", "water")
    assert layer_mode_for("litter_dig")[0] == "litter"


def test_same_mode_between_frames_is_stable():
    assert layer_mode_for("walk") == layer_mode_for("stretch")
