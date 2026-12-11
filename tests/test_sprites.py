import json
import shutil
from pathlib import Path

from PySide6.QtGui import QColor, QImage

from aphrodite.sprites import Animation, Frame, load_library, mask_from_frame, mirrored


def _manifest_names(assets: Path) -> list[str]:
    return json.loads((assets / "manifest.json").read_text())["animations"]


def test_load_library_reads_placeholders(assets_dir):
    lib = load_library(assets_dir)
    names = _manifest_names(assets_dir)
    assert set(lib) - {"litter_hooded_wait"} == set(names)   # litter_hooded_wait: yazılımla türetilir
    for name in names:
        meta = json.loads((assets_dir / f"{name}.json").read_text())
        anim = lib[name]
        assert len(anim.frames) == len(meta["frames"])
        assert anim.loop == meta["loop"]
        assert anim.view == meta["view"]
        assert anim.frames[0].fw == meta["frame_w"]
        assert anim.frames[0].fh == meta["frame_h"]


def test_load_library_skips_broken_sheet(assets_dir, tmp_path):
    work = tmp_path / "assets"
    shutil.copytree(assets_dir, work)
    # walk.png'yi daha dar bir resimle değiştir: genişlik kare sayısına uymaz
    img = QImage(50, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    assert img.save(str(work / "walk.png"))
    (work / "turn.json").write_text("{bozuk json")  # bozuk JSON da atlanır
    (work / "sleep.png").unlink()                    # eksik dosya da atlanır
    lib = load_library(work)
    assert "walk" not in lib and "turn" not in lib and "sleep" not in lib
    assert "sit_idle" in lib and "stand_idle" in lib


def test_load_library_missing_dir_returns_empty(tmp_path):
    assert load_library(tmp_path / "yok") == {}


def _anim(ax=10, dx=3, w=20):
    img = QImage(w, 8, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    img.setPixelColor(0, 0, QColor(255, 0, 0, 255))
    return Animation("t", "side", True, [Frame(img, 80, ax, 7, dx)])


def test_mirrored_flips_anchor_and_dx():
    a = _anim(ax=5, dx=3, w=20)
    m = mirrored(a)
    f = m.frames[0]
    assert f.ax == 20 - 1 - 5
    assert f.dx == -3
    assert f.ay == 7 and f.ms == 80
    # piksel de yatay aynalandı: sol üstteki kırmızı artık sağ üstte
    assert f.image.pixelColor(19, 0).alpha() == 255
    assert f.image.pixelColor(0, 0).alpha() == 0
    assert mirrored(a) is m  # önbellekli


def test_mask_from_frame_empty_frame_is_empty():
    img = QImage(112, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    assert mask_from_frame(img).isEmpty()


def test_mask_from_frame_counts_opaque_pixels():
    img = QImage(16, 16, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    opaque = [(1, 1), (2, 1), (3, 1), (5, 9), (15, 15), (0, 15)]
    for x, y in opaque:
        img.setPixelColor(x, y, QColor(10, 20, 30, 255))
    region = mask_from_frame(img)
    area = sum(r.width() * r.height() for r in region)
    assert area == len(opaque)
    for x, y in opaque:
        assert region.contains(__import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(x, y))


def test_frame_bbox_of_opaque_pixels():
    from aphrodite.sprites import frame_bbox
    img = QImage(112, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    for x, y in [(14, 65), (95, 100), (50, 80)]:
        img.setPixelColor(x, y, QColor(1, 2, 3, 255))
    r = frame_bbox(img)
    assert (r.x(), r.y(), r.right(), r.bottom()) == (14, 65, 95, 100)


def test_frame_bbox_empty_frame_is_empty():
    from aphrodite.sprites import frame_bbox
    img = QImage(112, 112, QImage.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    assert frame_bbox(img).isEmpty()


def _fake_assets(tmp_path, manifest, names):
    import json as _j
    for n in names:
        img = QImage(8, 8, QImage.Format_ARGB32)
        img.fill(QColor(1, 2, 3, 255))
        img.save(str(tmp_path / f"{n}.png"))
        (tmp_path / f"{n}.json").write_text(_j.dumps({"name": n, "view": "side", "frame_w": 8, "frame_h": 8,
            "loop": True, "frames": [{"ms": 100, "ax": 4, "ay": 7, "dx": 0}]}))
    (tmp_path / "manifest.json").write_text(_j.dumps(manifest))


def test_load_library_reads_variants(tmp_path):
    _fake_assets(tmp_path, {"version": 2, "animations": ["walk", "walk_sniff", "sit_idle", "sit_idle_b", "yok"],
                            "variants": {"walk": ["walk", "walk_sniff"], "sit_idle": ["sit_idle", "sit_idle_b", "yok"]}},
                 ["walk", "walk_sniff", "sit_idle", "sit_idle_b"])
    lib = load_library(tmp_path)
    assert set(lib) == {"walk", "walk_sniff", "sit_idle", "sit_idle_b"}   # eksik "yok" atlandı
    assert lib.variants == {"walk": ["walk", "walk_sniff"], "sit_idle": ["sit_idle", "sit_idle_b"]}


def test_load_library_real_assets_have_v2_variants_and_track(assets_dir):
    lib = load_library(assets_dir)
    assert lib.variants == {"walk": ["walk", "walk_sniff"], "run": ["run", "run_hop"]}
    assert lib["loaf_head_track"].track == {"levels": 5, "step": 7, "back": 5}
    assert lib["walk"].track is None
    from aphrodite.sprites import mirrored
    assert mirrored(lib["loaf_head_track"]).track == lib["loaf_head_track"].track


def test_variant_choice_weighted():
    import random
    from aphrodite.sprites import choose_variant
    rng = random.Random(1)
    v = {"walk": ["walk", "walk_sniff"]}
    picks = [choose_variant("walk", v, rng) for _ in range(4000)]
    share = picks.count("walk") / len(picks)
    assert 0.70 < share < 0.80          # 3 : 1 → %75
    assert choose_variant("sit_idle", v, rng) == "sit_idle"   # çeşidi olmayan adın kendisi
