"""Kapların yatay sürüklenmesi: sınırlar, çakışma, kayıt/yükleme, ekran dışı yedek, kedinin yeniden yönelmesi."""
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent

from aphrodite.props import (BOWL_DX, BOWL_GAP, LITTER_GAP, LITTER_MARGIN, WATER_GAP, Bowls, Litter, clamp_drag, snap_free,
                             layout_ok, positions)
from aphrodite.propwin import DRAG_PX, BowlViews, LitterView
from tests.test_bowls import _brain

LO, HI = 108, 1864


def _pos(food=1000, water=1048, litter=500):
    return {"food": food, "water": water, "litter": litter}


def test_clamp_to_usable_area():
    assert clamp_drag("food", -500, _pos(1000, 1100, 1700), LO, HI) == LO + BOWL_DX
    assert clamp_drag("water", 9999, _pos(1000, 1100, 200), LO, HI) == HI - BOWL_DX
    assert clamp_drag("litter", 0, _pos(1000, 1100, 900), LO, HI) == LO + LITTER_MARGIN
    assert clamp_drag("litter", 9999, _pos(300, 400, 900), LO, HI) == HI - LITTER_MARGIN


def test_drag_passes_over_other_items_freely():
    p = _pos(1000, 1100, 500)
    assert clamp_drag("food", 1090, p, LO, HI) == 1090     # su kabının üstünden geçebilir
    assert clamp_drag("food", 520, p, LO, HI) == 520       # kum kabının üstünden de
    assert clamp_drag("water", 400, p, LO, HI) == 400      # kum kabının soluna bile


def test_snap_free_keeps_a_free_spot_and_resolves_overlap_to_nearest_side():
    p = _pos(1000, 1100, 500)
    assert snap_free("food", 800, p, LO, HI) == 800
    # su kabına (1100) biraz solundan bırakıldı: sol yan yakın
    assert snap_free("food", 1090, p, LO, HI) == 1100 - BOWL_GAP
    # sağ yarısından bırakıldı: sağ yan
    assert snap_free("food", 1110, p, LO, HI) == 1100 + BOWL_GAP
    # kum kabı (500): sol ve sağ yan da erişilebilir
    assert snap_free("water", 480, p, LO, HI) == 500 - LITTER_GAP
    assert snap_free("water", 530, p, LO, HI) == 500 + LITTER_GAP


def test_snap_free_other_side_when_no_room_and_fallback():
    # kum kabının solunda yer yok (alan başı): sağ yana
    p = _pos(1000, 1100, LO + LITTER_MARGIN)
    r = snap_free("food", LO + LITTER_MARGIN - 10, p, LO, HI)
    assert r == LO + LITTER_MARGIN + LITTER_GAP
    # hiç boş yer yok: başlangıç x'ine döner
    assert snap_free("litter", 135, {"food": 135, "water": 135 + BOWL_GAP, "litter": 135}, 0, 270, fallback=222) == 222


def test_any_order_is_reachable():
    p = _pos(1000, 1048, 500)
    # mama + su kabı kum kabının soluna geçer
    f = snap_free("food", 300, p, LO, HI)
    p["food"] = f
    w = snap_free("water", 300, p, LO, HI)
    assert f == 300 and abs(w - f) >= BOWL_GAP
    assert max(f, w) <= 500 - LITTER_GAP


def test_bowls_separate_positions_and_stand_sides():
    b = Bowls(x=1000)
    assert (b.bowl_x("food"), b.bowl_x("water")) == (1000, 1000 + WATER_GAP)
    b.set_bowl_x("water", 1300)
    assert (b.x, b.bowl_x("water")) == (1000, 1300)
    b.set_bowl_x("food", 700)
    assert (b.bowl_x("food"), b.bowl_x("water")) == (700, 1300)
    assert b.stand_spot("food") == (700 - BOWL_DX, False) and b.stand_spot("water") == (1300 + BOWL_DX, True)
    b.water_dx = -100   # su kabı mama kabının soluna taşındı: duruş yanları da ters
    assert b.stand_spot("food") == (b.x + BOWL_DX, True) and b.stand_spot("water") == (b.bowl_x("water") - BOWL_DX, False)


def test_save_restore_and_old_state_without_water_dx():
    b = Bowls(x=900, food=0.3, water=0.8, palette="lila")
    b.set_bowl_x("water", 1400)
    r = Bowls.from_dict(b.to_dict(), 500, "mercan", {"lila", "mercan"})
    assert (r.bowl_x("food"), r.bowl_x("water")) == (900, 1400)
    old = Bowls.from_dict({"x": 800, "food": 0.5}, 500, "mercan", {"mercan"})   # eski kayıt: su kabı varsayılan aralıkta
    assert old.bowl_x("water") == 800 + WATER_GAP
    L = Litter.from_dict({"x": 640}, 300, {"types": [{"id": "open"}], "palettes": [{"id": "gri"}], "default_type": "open",
                                           "default_palette": "gri"})
    assert L.x == 640


def test_offscreen_or_overlapping_saved_layout_is_rejected():
    ok_b, ok_l = Bowls(x=1500), Litter(x=900)
    assert layout_ok(ok_b, ok_l, LO, HI)
    assert not layout_ok(Bowls(x=5000), ok_l, LO, HI)             # çözünürlük küçüldü: ekran dışı
    assert not layout_ok(ok_b, Litter(x=-50), LO, HI)
    assert not layout_ok(ok_b, Litter(x=1500 - 60), LO, HI)       # kum kabı mama kabının üstünde
    b = Bowls(x=1500); b.water_dx = 10
    assert not layout_ok(b, ok_l, LO, HI)                         # iki kap üst üste


def _meal_brain(kind="food"):
    b, _ = _brain(3, hunger=0.95, thirst=0.95)
    b.bowls.x, b.x = 1200, 300
    b.state = "stand"
    b._queue.clear()
    b.bowls.fill(kind)
    assert b._plan_meal(kind, 0.0)
    return b


def test_cat_walking_to_bowl_retargets_after_move():
    b = _meal_brain("food")
    old_spot = b.bowls.stand_spot("food")[0]
    assert b._meal["x"] == old_spot
    b.bowls.set_bowl_x("food", 700)
    b.on_prop_moved("food")
    assert b._meal is None and b._replan == "food"
    b.x = 300   # (kedi başladığı yerde; sırayı boşalt: yürüyüş dahil tüm eskiler atıldı)
    for _ in range(40):
        b.next_action(0.0)
        if b._meal is not None:
            break
    assert b._meal is not None and b._meal["x"] == b.bowls.stand_spot("food")[0] == 700 - BOWL_DX
    targets = [a.move_to_x for a in b._queue if a.move_to_x is not None]
    assert targets and 300 < targets[-1] <= 700 - BOWL_DX + 3     # eski konuma (1200) değil, yeni yere doğru yürür


def test_cat_eating_stands_up_then_walks_to_moved_bowl():
    b = _meal_brain("food")
    # yemeye başladı: kuyruk boşalana kadar eylemleri çek
    for _ in range(60):
        b.next_action(0.0)
        if b.state == "eat":
            break
    assert b.state == "eat" and b._meal is not None
    b.bowls.set_bowl_x("food", 800)
    b.on_prop_moved("food")
    first = b.next_action(0.0)
    assert first.anim == "eat_to_stand"             # havada yemeye devam etmez
    seen = [b.next_action(0.0) for _ in range(40)]
    assert b._meal is not None and b._meal["x"] == 800 - BOWL_DX
    assert any(a.anim in ("walk", "run") for a in seen)


def test_move_of_unrelated_bowl_does_nothing():
    b = _meal_brain("food")
    q = list(b._queue)
    b.on_prop_moved("water")
    b.on_prop_moved("litter")
    assert b._queue == q and b._meal is not None and b._replan is None


def _mouse(kind, x, widget):
    btn = Qt.LeftButton
    return QMouseEvent(kind, QPointF(5, 5), QPointF(x, 100), btn, btn if kind != QEvent.MouseButtonRelease else Qt.NoButton, Qt.NoModifier)


def test_short_click_is_not_a_drag_but_wide_move_is(qapp, assets_dir):
    bowls = Bowls(x=900, palette="mercan")
    v = BowlViews(assets_dir, bowls, 1000)
    got = []
    v.drag_hook = lambda ev, k, dx: got.append((ev, k, dx))
    w = v.back["food"]
    w.mousePressEvent(_mouse(QEvent.MouseButtonPress, 400, w))
    w.mouseMoveEvent(_mouse(QEvent.MouseMove, 400 + DRAG_PX - 1, w))
    w.mouseReleaseEvent(_mouse(QEvent.MouseButtonRelease, 400 + DRAG_PX - 1, w))
    assert got == []                                 # kısa tık: sürükleme yok
    w.mousePressEvent(_mouse(QEvent.MouseButtonPress, 400, w))
    w.mouseMoveEvent(_mouse(QEvent.MouseMove, 460, w))
    w.mouseMoveEvent(_mouse(QEvent.MouseMove, 480, w))
    w.mouseReleaseEvent(_mouse(QEvent.MouseButtonRelease, 480, w))
    assert [g[0] for g in got] == ["begin", "move", "move", "end"] and got[-2][2] == 80 and got[0][1] == "food"


def test_bowl_window_follows_model_and_litter_view_is_grabbable(qapp, assets_dir):
    bowls = Bowls(x=900, palette="mercan")
    v = BowlViews(assets_dir, bowls, 1000)
    v.refresh()
    x0 = v.back["food"].geometry().x()
    bowls.set_bowl_x("food", 700)
    v.refresh()
    assert v.back["food"].geometry().x() == x0 - 200 and v.back["food"].geometry().x() == v.front["food"].geometry().x()
    L = Litter(x=500, type="open", palette="gri")
    lv = LitterView(assets_dir, L, 1000)
    lv.refresh()
    assert lv.back.hover and not lv.back.region.isEmpty()
