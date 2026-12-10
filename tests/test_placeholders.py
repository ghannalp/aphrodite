"""Kare sözleşmesi testi (docs/sprite-format.md). app/assets/ içindeki her animasyon sözleşmeye uymalı."""
import json
import re

from PySide6.QtGui import QImage

V1_NAMES = {
    "walk", "turn", "stand_idle", "sit_idle", "loaf_idle", "sleep",
    "stand_blink", "sit_blink", "loaf_blink",
    "stand_to_sit", "sit_to_stand", "sit_to_loaf", "loaf_to_sit",
    "loaf_to_sleep", "sleep_to_loaf", "loaf_stretch", "sit_yawn",
    "stand_stretch", "sit_lick", "loaf_lick",
}
LOOPING = {"walk", "stand_idle", "sit_idle", "loaf_idle", "sleep"}


def _manifest(assets_dir):
    return json.loads((assets_dir / "manifest.json").read_text())


def test_manifest_lists_all_v1_animations(assets_dir):
    m = _manifest(assets_dir)
    assert m["version"] in (1, 2)
    assert V1_NAMES <= set(m["animations"])


def test_manifest_v2_variants_are_listed_loops(assets_dir):
    m = _manifest(assets_dir)
    for base, opts in m.get("variants", {}).items():
        assert opts and opts[0] == base, base
        for name in opts:
            assert name in m["animations"], name
            assert json.loads((assets_dir / f"{name}.json").read_text())["loop"] is True, name


def test_every_manifest_entry_has_valid_sheet(assets_dir):
    for name in _manifest(assets_dir)["animations"]:
        meta = json.loads((assets_dir / f"{name}.json").read_text())
        assert meta["name"] == name and re.fullmatch(r"[a-z0-9_]+", name)
        assert meta["view"] in ("side", "front")
        assert isinstance(meta["loop"], bool)
        if name in LOOPING:
            assert meta["loop"] is True, name
        fw, fh, frames = meta["frame_w"], meta["frame_h"], meta["frames"]
        assert frames, name
        img = QImage(str(assets_dir / f"{name}.png"))
        assert not img.isNull(), name
        assert img.width() == fw * len(frames), name
        assert img.height() == fh, name
        img = img.convertToFormat(QImage.Format_RGBA8888)
        alphas = set(img.constBits().tobytes()[3::4])
        assert alphas <= {0, 255}, f"{name}: yarı saydam piksel var"
        assert 255 in alphas, f"{name}: tamamen boş"
        for f in frames:
            assert 20 <= f["ms"] <= 2000
            assert 0 <= f["ax"] < fw and 0 <= f["ay"] < fh
            assert isinstance(f["dx"], int)
        if name == "walk":
            assert sum(f["dx"] for f in frames) > 0
