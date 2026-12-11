import random

import pytest

from aphrodite.minigame import (BIN, REST, SAND_LOW, TRAY, Inventory, Scene, load_parts, minigame_info, nearest)
from aphrodite.props import litter_info, palettes


@pytest.fixture
def parts(assets_dir):
    pals, _ = palettes(assets_dir)
    li = litter_info(assets_dir)
    p = load_parts(assets_dir, [x["id"] for x in pals], [x["id"] for x in li["palettes"]])
    assert p is not None
    return p


def _scene(parts, kind, **kw):
    d = dict(level=0.0, sand=1.0, used=False, inv=Inventory(), bowl_pal="mercan", litter_pal="gri",
             rng=random.Random(1))
    d.update(kw)
    return Scene(parts, kind, **d)


def run(sc, secs, dt=0.05):
    for _ in range(int(secs / dt)):
        sc.tick(dt)


def test_nearest():
    assert nearest([0, -15, -30], -22) == 1 and nearest([0, -15, -30], -100) == 2


def test_all_parts_load_with_frame_counts(parts, assets_dir):
    assert minigame_info(assets_dir)["scale"] == 3
    assert len(parts["food_bag"].frames) == 77 and len(parts["litter_bag"].frames) == 66
    assert set(parts["bowl_food"].pal) >= {"mercan", "ahsap"} and len(parts["bowl_water"].pal["mercan"]) == 20
    assert set(parts["tray"].pal) == {"gri", "bej", "nane"}
    for n, pt in parts.items():
        frames = pt.frames or next(iter(pt.pal.values()))
        assert len(frames) == pt.meta["frames"] and not frames[0].isNull()


def test_inventory_roundtrip_and_garbage():
    assert Inventory.from_dict(Inventory(3, 2).to_dict()) == Inventory(3, 2)
    assert Inventory.from_dict({"food": "x", "litter": True}) == Inventory(0, 0)
    assert Inventory.from_dict(None) == Inventory()


def test_food_requires_empty_bowl(parts):
    sc = _scene(parts, "food", level=0.5)
    assert sc.phase == "wait" and sc.hint() == "wait"
    sc.press(*REST["food"])
    assert sc.held is None


def drag_to_pour(sc):
    """Eşyayı tut, döküm bölgesine sürükle."""
    rx, ry = REST[sc.kind]
    sc.press(rx, ry)
    sc.move(36 + 16, 38)


def test_food_full_flow(parts):
    inv = Inventory()
    sc = _scene(parts, "food", inv=inv)
    assert sc.hint() == "tear" and not sc.bag_open and sc.item_frame() == 0
    sc.press(*REST["food"])                    # yırtma başlar
    run(sc, 0.3)
    assert 1 <= sc.item_frame() <= 10
    run(sc, 1.0)
    assert sc.bag_open and sc.item_frame() >= 11
    drag_to_pour(sc)
    assert sc.held == "item"
    run(sc, 1.5)                               # eğilir ve dökülür
    assert sc.pouring and sc.ang <= -60 and 0.0 < sc.level < 1.0
    run(sc, 2.5)
    assert sc.phase == "finish" and sc.level == 1.0 and sc.hint() == "full" and not sc.completed
    run(sc, 1.5)                               # ~1 sn sonra kendiliğinden kapanır
    assert sc.completed
    sc.apply_inventory()
    assert inv.food == 4                       # 5 kullanımlık paketten 1


def test_cancel_before_pouring_changes_nothing(parts):
    inv = Inventory()
    sc = _scene(parts, "food", inv=inv)
    sc.press(*REST["food"]); run(sc, 1.5)
    sc.cancel(); sc.apply_inventory()
    assert sc.cancelled and sc.level == 0.0 and inv.food == 0


def test_cancel_keeps_partial_progress(parts):
    inv = Inventory(food=3)
    sc = _scene(parts, "food", inv=inv)
    drag_to_pour(sc)
    run(sc, 1.5)
    assert 0 < sc.level < 1
    lvl = sc.level
    sc.cancel(); sc.apply_inventory()
    assert sc.level == lvl and inv.food == 2   # dökülen sayılır


def test_open_bag_continues_and_runs_out(parts):
    inv = Inventory(food=1)
    sc = _scene(parts, "food", inv=inv)
    assert sc.bag_open and sc.hint() == "drag"
    drag_to_pour(sc)
    run(sc, 5)
    run(sc, 2); sc.apply_inventory()
    assert sc.completed and inv.food == 0       # bitti: sonraki oyunda yeni kapalı paket


def test_bag_frame_follows_remaining_and_angle(parts):
    sc = _scene(parts, "food", inv=Inventory(food=5))
    f0 = sc.item_frame()
    assert f0 == 11 + 0 * 11 + 0                # dolu paket, dik
    sc.ang = -90
    assert sc.item_frame() == 11 + 6
    sc2 = _scene(parts, "food", inv=Inventory(food=1))
    assert sc2.item_frame() == 11 + nearest(parts["food_bag"].meta["lefts"], 0.2) * 11


def test_water_unlimited_and_no_overflow(parts):
    inv = Inventory()
    sc = _scene(parts, "water", level=0.3, inv=inv)
    assert sc.bag_open and sc.phase == "play"
    drag_to_pour(sc)
    run(sc, 6)
    assert sc.level == 1.0 and sc.phase == "finish"
    run(sc, 1.5); sc.apply_inventory()
    assert sc.completed and inv == Inventory()


def test_pour_needs_mouth_over_bowl(parts):
    sc = _scene(parts, "water")
    sc.press(*REST["water"])
    sc.move(100, 30)                            # kabın uzağında
    run(sc, 3)
    assert not sc.pouring and sc.level == 0.0 and sc.ang == 0.0


def test_release_returns_item(parts):
    sc = _scene(parts, "water")
    drag_to_pour(sc)
    run(sc, 0.5)
    sc.release(0, 0)
    assert sc.item == list(REST["water"]) and sc.ang == 0.0


def test_litter_scoop_flow(parts):
    inv = Inventory()
    sc = _scene(parts, "litter", used=True, sand=1.0, inv=inv)
    n = len(sc.clumps)
    assert 2 <= n <= 3 and sc.phase == "play"
    for _ in range(n):
        c = sc.clumps[0]
        sx, sy = sc.scoop
        sc.press(sx, sy)
        sc.move(c["x"], c["y"])
        run(sc, 1.0)
        assert sc.loaded
        bx, by = BIN[0] + parts["bin"].meta["mouth"][0], BIN[1] + parts["bin"].meta["mouth"][1]
        sc.move(bx, by)
        run(sc, 0.5)
        assert not sc.loaded
        sc.release(bx, by)
    assert not sc.clumps
    assert sc.level == pytest.approx(1.0 - 0.1 * n)
    assert sc.level >= SAND_LOW or sc.phase == "play"
    if sc.phase == "finish":
        run(sc, 2)
        assert sc.completed and inv.litter == 0   # paket kullanılmadı


def test_litter_low_sand_needs_bag(parts):
    inv = Inventory()
    sc = _scene(parts, "litter", used=False, sand=0.4, inv=inv)
    assert sc.phase == "play" and not sc.bag_open and sc.hint() == "tear"
    sc.press(*REST["litter"])
    run(sc, 1.2)
    assert sc.bag_open
    drag_to_pour(sc)
    sc.move(TRAY[0] + 16, 40)
    run(sc, 6)
    assert sc.level == 1.0 and sc.phase == "finish"
    run(sc, 2)
    sc.apply_inventory()
    assert sc.completed and inv.litter == 3     # 4 kullanımlık paket


def test_litter_clean_and_full_closes_quickly(parts):
    sc = _scene(parts, "litter", used=False, sand=1.0)
    assert sc.phase == "finish" and sc.hint() == "full"
    run(sc, 2)
    assert sc.completed


def test_draw_list_valid_frames(parts):
    for kind in ("food", "water", "litter"):
        sc = _scene(parts, kind, used=True, inv=Inventory(food=3))
        for d in sc.draw_list(0):
            assert 0 <= d.frame < len(parts[d.part].frames or parts[d.part].pal[next(iter(parts[d.part].pal))])


def test_litter_sand_persists_and_clamps():
    from aphrodite.props import Litter
    info = {"types": [{"id": "open", "prop": "x"}], "palettes": [{"id": "gri"}], "default_type": "open", "default_palette": "gri"}
    assert Litter.from_dict({"sand": 0.5}, 0, info).sand == 0.5
    assert Litter.from_dict({"sand": 9}, 0, info).sand == 1.0 and Litter.from_dict({"sand": 0}, 0, info).sand == 0.2
    assert Litter.from_dict({"sand": "x"}, 0, info).sand == 1.0
    assert Litter.from_dict({}, 0, info).to_dict()["sand"] == 1.0


def test_window_paints_and_cancels(parts, qapp):
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QImage
    from aphrodite.minigamewin import MiniGameWindow
    for kind in ("food", "water", "litter"):
        sc = _scene(parts, kind, used=True, inv=Inventory(food=2))
        win = MiniGameWindow(parts, sc, QRect(0, 0, 800, 600))
        got = []
        win.finished.connect(got.append)
        win.start()
        img = QImage(800, 600, QImage.Format_ARGB32)
        win.render(img)
        # sahnenin ortası karartmadan farklı (panel çizildi)
        assert img.pixelColor(400, 300).alpha() == 255
        assert win._timer.isActive()
        win.scene.cancel(); win._finish()
        assert got and got[0].cancelled and not win._timer.isActive()


def test_tray_has_game_and_quick_actions(qapp):
    from aphrodite.tray import Tray
    t = Tray(False)
    got = []
    t.game_requested.connect(got.append); t.feed_requested.connect(got.append)
    t.act_game_food.trigger(); t.act_game_litter.trigger(); t.act_water.trigger()
    assert got == ["food", "litter", "water"]


def test_litter_cancel_keeps_removed_clumps(parts):
    sc = _scene(parts, "litter", used=True, sand=1.0)
    n = len(sc.clumps)
    c = sc.clumps[0]
    sc.press(*sc.scoop); sc.move(c["x"], c["y"]); run(sc, 1.0)
    assert sc.loaded and len(sc.clumps) == n - 1
    sc.cancel()
    assert len(sc.clumps) == n - 1 and sc.level == pytest.approx(0.9)
