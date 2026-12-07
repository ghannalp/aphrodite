import json

from aphrodite import persist


def test_load_state_missing_file_returns_defaults(tmp_path):
    assert persist.load_state(tmp_path / "yok" / "state.json") == persist.default_state()


def test_load_state_corrupt_file_returns_defaults(tmp_path):
    p = tmp_path / "state.json"
    p.write_text("{bozuk")
    assert persist.load_state(p) == persist.default_state()
    assert (tmp_path / "state.json.bak").read_text() == "{bozuk"
    assert not p.exists()


def test_load_state_wrong_types_returns_defaults_and_backs_up(tmp_path):
    p = tmp_path / "state.json"
    p.write_text(json.dumps({"needs": {"energy": "çok"}}))
    assert persist.load_state(p) == persist.default_state()
    assert (tmp_path / "state.json.bak").exists()


def test_save_then_load_roundtrip(tmp_path):
    p = tmp_path / "a" / "state.json"
    s = persist.default_state()
    s.update(x=640, facing="left")
    s["needs"]["energy"] = 0.77
    persist.save_state(p, s)
    assert persist.load_state(p) == s
    assert not list(p.parent.glob("*.tmp"))


def test_load_state_clamps_needs(tmp_path):
    p = tmp_path / "state.json"
    p.write_text(json.dumps({"needs": {"energy": 7}}))
    assert persist.load_state(p)["needs"]["energy"] == 1.0
