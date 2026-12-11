import random
from datetime import datetime

import pytest
from PySide6.QtWidgets import QApplication

from aphrodite.brain import Brain
from aphrodite.journal import Journal
from aphrodite.needs import Needs
from aphrodite.panel import StatusPanel, activity_text, face_image, mood_band
from aphrodite.props import palettes
from aphrodite.sprites import load_library
from aphrodite.tray import Tray

D1 = datetime(2026, 12, 11, 12).timestamp()


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_journal_days_counts_and_midnight_roll():
    j = Journal(None, None, now=D1)
    assert j.days_together(D1) == 1 and j.days_together(D1 + 2 * 86400) == 3
    j.on_anim("pounce_caught", D1); j.on_anim("pounce_missed", D1); j.on_anim("walk", D1)
    assert j.today_counts(D1) == (1, 1)
    assert j.today_counts(D1 + 86400) == (0, 0)             # gün değişti: sayaç sıfırlanır
    r = Journal(j.to_dict()["first_run"], {"date": "bozuk", "caught": -3, "missed": "x"}, now=D1)
    assert r.today_counts(D1) == (0, 0) and r.first_run == j.first_run
    assert Journal("saçma", None, now=D1).first_run == D1


def test_mood_band_and_texts():
    assert mood_band(Needs(mood=0.8, hunger=0.2, thirst=0.2)) == "happy"
    assert mood_band(Needs(mood=0.5, hunger=0.2, thirst=0.2)) == "calm"
    assert mood_band(Needs(mood=0.8, hunger=0.9)) == "dull"
    assert mood_band(Needs(mood=0.2)) == "dull"
    assert activity_text("sit_wait_bowl", "sit") == "waiting by the empty bowl"
    assert activity_text("eat", "eat") == "eating"


def test_panel_updates_only_while_visible_and_fills_bars(qapp):
    lib = load_library("app/assets")
    for band in ("happy", "calm", "dull"):
        img = face_image(lib, band)
        assert img is not None and img.width() > 20
    brain = Brain(random.Random(1), Needs(hunger=0.9, energy=0.4), bounds=(100, 900), available=set(lib))
    pan = StatusPanel(brain, Journal(None, None), lib)
    assert not pan._timer.isActive()
    pan.show()
    d = pan.view.data
    assert pan._timer.isActive() and d.hunger == pytest.approx(0.9) and d.days == 1 and d.face is not None
    for th in ("diary", "card", "retro"):          # her tema çizilebilir, veri korunur
        pan.set_theme(th)
        assert pan.theme == th and pan.view.data.hunger == pytest.approx(0.9)
        pan.grab()
    assert pan.btn_litter.isEnabled()
    got = []
    pan.feed_requested.connect(got.append)
    pan.btn_food.click(); pan.btn_water.click()
    assert got == ["food", "water"]
    pan.hide()
    assert not pan._timer.isActive()


def test_tray_palette_menu_and_signals(qapp):
    pals, default = palettes("app/assets")
    t = Tray(False, palettes=pals, palette="lila")
    assert [a.text() for a in t.palette_actions.values()][0] == "Coral" and len(t.palette_actions) == 7
    assert t.palette_actions["lila"].isChecked() and not t.palette_actions["mercan"].isChecked()
    got = []
    t.palette_changed.connect(got.append); t.feed_requested.connect(got.append); t.status_requested.connect(lambda: got.append("durum"))
    t.palette_actions["koyu"].trigger(); t.act_food.trigger(); t.act_water.trigger(); t.act_status.trigger()
    assert got == ["koyu", "food", "water", "durum"]


def test_diary_lines_and_badges_are_pure_data():
    from aphrodite.panelthemes import PanelData, card_badges, diary_lines
    d = PanelData(thirst=0.65, caught=3, meals=2, activity="sitting", days=4)
    s = " ".join(diary_lines(d))
    assert "hunted 3 times" in s and "ate 2 times" in s and "a little thirsty" in s and "Day 4 together" in s
    assert diary_lines(PanelData())[0] == "A quiet day so far."
    assert "Hunter ×3" in card_badges(d)


def test_journal_counts_meals_and_persists_them():
    j = Journal(None, None)
    for a in ("eat_to_stand", "eat_to_stand", "drink_to_stand", "litter_cover"):
        j.on_anim(a)
    assert (j.meals, j.drinks, j.litter) == (2, 1, 1)


def test_tray_panel_theme_menu(qapp):
    t = Tray(False)
    got = []
    t.panel_theme_changed.connect(got.append)
    t.theme_actions["card"].trigger()
    assert got == ["card"] and t.theme_actions["card"].isChecked()


def test_panel_stays_open_on_quick_fill_and_closes_only_by_hide(qapp):
    """Hızlı doldur düğmeleri paneli kapatmaz; programatik hide() (kullanıcının kapatması) kalıcıdır."""
    from PySide6.QtTest import QTest
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    p = StatusPanel(b, Journal(None, None), lib)
    got = []
    p.feed_requested.connect(got.append); p.litter_requested.connect(lambda: got.append("litter"))
    p.show()
    for btn in (p.btn_food, p.btn_water, p.btn_litter):
        btn.click()
        QTest.qWait(20)
        assert p.isVisible()
    assert got == ["food", "water", "litter"]
    p.hide()
    QTest.qWait(1300)
    assert not p.isVisible()


def test_panel_drag_clamps_and_remembers_position(qapp):
    from PySide6.QtCore import QPointF, Qt, QEvent
    from PySide6.QtGui import QMouseEvent, QGuiApplication
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    p = StatusPanel(b, Journal(None, None), lib)
    g = QGuiApplication.primaryScreen().availableGeometry()
    p.saved_pos = (10 ** 6, -10 ** 6)                     # ekran dışı kayıt: yüklenince ekrana sığar
    x, y = p.target_pos()
    assert g.left() <= x <= g.right() and g.top() <= y <= g.bottom()
    p.saved_pos = None
    assert p.target_pos()[0] == min(max(g.right() - p.width() - 24, g.left()), g.right())
    p.show_panel()
    got = []
    p.moved.connect(lambda: got.append(1))
    c = QPointF(p.width() / 2, 5)
    def ev(t, pos, btn, btns):
        return QMouseEvent(t, pos, p.mapToGlobal(pos.toPoint()) if False else pos + QPointF(p.pos()), btn, btns, Qt.NoModifier)
    p.mousePressEvent(ev(QEvent.MouseButtonPress, c, Qt.LeftButton, Qt.LeftButton))
    p.mouseMoveEvent(ev(QEvent.MouseMove, c + QPointF(-30, -20), Qt.NoButton, Qt.LeftButton))
    p.mouseReleaseEvent(ev(QEvent.MouseButtonRelease, c + QPointF(-30, -20), Qt.LeftButton, Qt.NoButton))
    assert got == [1] and p.saved_pos == (p.x(), p.y())


def test_minimal_mode_tab_open_hide_and_vertical_drag(qapp):
    from PySide6.QtCore import QPointF, Qt, QEvent
    from PySide6.QtGui import QGuiApplication, QMouseEvent
    from PySide6.QtTest import QTest
    import aphrodite.panel as pm
    from PySide6.QtCore import QPoint
    pm.HIDE_DELAY_MS = 30
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    for theme in ("retro", "diary", "card"):
        p = StatusPanel(b, Journal(None, None), lib, theme)
        g = p._screen()
        p.set_minimal(True)
        assert p._tab.isVisible() and not p.isVisible()
        assert p._tab.x() + pm.TAB_W - 1 == g.right() and p._tab.color.name() == pm.TAB_COLORS[theme]
        p._tab.entered.emit()                                  # imleç şeride değdi
        assert p.isVisible() and p.x() + p.width() - 1 == g.right()
        x0 = p.x()
        c = QPointF(p.width() / 2, 5)
        def ev(t, pos, btn, btns):
            return QMouseEvent(t, pos, pos + QPointF(p.pos()), btn, btns, Qt.NoModifier)
        p.mousePressEvent(ev(QEvent.MouseButtonPress, c, Qt.LeftButton, Qt.LeftButton))
        p.mouseMoveEvent(ev(QEvent.MouseMove, c + QPointF(-80, -20), Qt.NoButton, Qt.LeftButton))
        assert p.x() == x0                                     # kenarda yalnız dikey
        assert p._hide_timer.isActive()                        # yalnız açıkken çalışır
        p._cursor_pos = lambda: p.frameGeometry().center()    # imleç panelde
        p._poll(); p._poll()
        assert p._seen_inside and p._outside_since is None
        p.mouseReleaseEvent(ev(QEvent.MouseButtonRelease, c + QPointF(-80, -20), Qt.LeftButton, Qt.NoButton))
        assert p.saved_pos == (p.x(), p.y())
        p.move(g.right() - p.width() + 1, g.bottom() - p.height() + 1)
        p._cursor_pos = lambda: QPoint(g.left(), g.top())      # imleç uzaklaştı
        p._poll()                                              # sayaç başlar
        assert p.isVisible() and p._outside_since is not None
        p._outside_since -= 1.0                                # 600 ms geçti
        p._poll()
        assert not p.isVisible() and p._tab.isVisible() and not p._hide_timer.isActive()
        p.set_minimal(False)
        assert not p._tab.isVisible()
        p._tab.close()


def test_tray_fill_all_item_is_first_in_quick_menu(qapp):
    t = Tray(False)
    acts = t.quick_menu.actions()
    assert acts[0].text() == "Fill all" and [a.text() for a in acts[1:]] == ["Food", "Water", "Clean litter"]
    got = []
    t.fill_all_requested.connect(lambda: got.append(1))
    t.act_fill_all.trigger()
    assert got == [1]


def _minimal_open_panel(theme="retro"):
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    p = StatusPanel(b, Journal(None, None), lib, theme)
    p.set_minimal(True)
    p.show_panel()
    return p


def test_minimal_closes_on_window_leave_and_enter_cancels(qapp):
    from PySide6.QtCore import QEvent, QPoint
    p = _minimal_open_panel()
    assert p._filtered is not None
    c = p.frameGeometry().center()
    p._cursor_pos = lambda: c                                  # imleç panelde görünüyor (donmuş olabilir)
    p._poll()
    assert p._seen_inside
    p.eventFilter(p._filtered, QEvent(QEvent.Leave))
    p._poll()
    assert p.isVisible()                                       # 600 ms dolmadı
    p.eventFilter(p._filtered, QEvent(QEvent.Enter))           # geri girdi: sayaç iptal
    assert p._leave_since is None
    p.eventFilter(p._filtered, QEvent(QEvent.Leave))
    p._leave_since -= 1.0
    p._poll()
    assert not p.isVisible() and not p._hide_timer.isActive()
    p._tab.close()


def test_minimal_closes_when_cursor_frozen_but_not_while_dragging(qapp):
    from PySide6.QtCore import Qt
    p = _minimal_open_panel()
    g = p._screen()
    c = g.topLeft()                                            # imleç panelin dışında (XWayland dışında donmuş olabilir)
    p._cursor_pos = lambda: c
    p._opened_at -= 10.0                                       # tepsiden açılış ek süresi doldu
    p._poll()
    p._still_since -= 3.0                                      # imleç 3 sn kıpırdamadı
    p._drag = p.frameGeometry().topLeft()                      # sürükleme sürüyor
    p._poll()
    assert p.isVisible()
    p._drag = None
    p._still_since -= 3.0
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_minimal_stays_open_while_cursor_rests_over_panel(qapp):
    from PySide6.QtCore import QEvent
    p = _minimal_open_panel()
    c = p.frameGeometry().center()
    p._cursor_pos = lambda: c                                  # imleç panelin içinde, hiç kıpırdamıyor
    p.eventFilter(p._filtered, QEvent(QEvent.Enter))
    p._poll()
    p._still_since -= 10.0
    p._opened_at -= 10.0
    p._poll()
    assert p.isVisible()                                       # eskiden 2,5 sn sonra kapanıyordu
    p._still_since -= 10.0
    p.eventFilter(p._filtered, QEvent(QEvent.Leave))           # panelin üstünde değilken (içeride görünse de) kapanır
    p._leave_since -= 1.0
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_frozen_cursor_inside_panel_does_not_close_without_enter_event(qapp):
    p = _minimal_open_panel()
    c = p.frameGeometry().center()
    p._cursor_pos = lambda: c
    p._poll()
    p._opened_at -= 10.0
    p._still_since -= 10.0
    p._poll()
    assert p.isVisible()
    p._tab.close()


def test_minimize_and_close_buttons(qapp):
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    for theme in ("retro", "diary", "card"):
        p = StatusPanel(b, Journal(None, None), lib, theme)
        got = []
        p.minimal_changed.connect(got.append)
        p.show_panel()                                         # tepsi tıklaması: yalnız tam panel
        assert p.isVisible() and not p.minimal and not p._tab.isVisible()
        assert p.btn_min.isVisible() and p.btn_close.isVisible()
        p.btn_min.click()                                      # küçült: panel gider, şerit gelir
        assert p.minimal and not p.isVisible() and p._tab.isVisible() and got == [True]
        p._tab.entered.emit()                                  # imleç şeride değdi: panel kayar
        assert p.isVisible() and p.btn_min.text() == "[]"
        p.btn_min.click()                                      # geri getir: şerit kalkar, panel açık kalır
        assert not p.minimal and p.isVisible() and not p._tab.isVisible() and got == [True, False]
        p.btn_close.click()                                    # kapat: ne panel ne şerit
        assert not p.isVisible() and not p._tab.isVisible() and not p.minimal
        p.show_panel(); p.set_minimal(True); p._tab.entered.emit()
        p.btn_close.click()                                    # şeritten açıkken kapatma: şerit de kalkar
        assert not p.minimal and not p._tab.isVisible() and not p.isVisible() and got[-1] is False
        p._tab.close()


def test_minimal_closes_when_enter_seen_but_leave_never_delivered(qapp):
    """Regresyon: Enter geldi, Leave hiç gelmedi (hover bayrağı takılı); imleç panelin dışında → ~0,6 sn sonra kapanmalı."""
    from PySide6.QtCore import QEvent, QPoint
    p = _minimal_open_panel()
    g = p.frameGeometry()
    p._cursor_pos = lambda: g.center()
    p.eventFilter(p._filtered, QEvent(QEvent.Enter))
    p._poll()
    assert p._hover and p.isVisible()                          # içindeyken açık kalır
    p._cursor_pos = lambda: QPoint(g.left() - 300, g.top())    # imleç uzaklaştı, Leave yok
    p._poll()
    assert not p._hover and p._leave_since is not None
    assert p.isVisible()                                       # 600 ms dolmadı
    p._leave_since -= 1.0
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_minimal_snappy_timings_and_child_leave_ignored(qapp):
    from PySide6.QtCore import QEvent
    from aphrodite import panel as pm
    assert pm.HIDE_DELAY_MS <= 150 and pm.FROZEN_S <= 0.8
    p = _minimal_open_panel()
    assert p._hide_timer.interval() <= 100
    c = p.frameGeometry().center()
    p._cursor_pos = lambda: c
    p._poll()
    p.eventFilter(p._filtered, QEvent(QEvent.Enter))
    # imleç düğmelere/bayraklara geçerken çocuk widget'lardan gelen Leave panel penceresinin Leave'i değildir: yok sayılır
    p.eventFilter(p.btn_food, QEvent(QEvent.Leave))
    p.eventFilter(p.flag_btns["tr"], QEvent(QEvent.Leave))
    assert p._hover and p._leave_since is None
    p._poll()
    assert p.isVisible()
    # pencere Leave'i (imleç konumu donmuş, panelin kenarında): ~150 ms sonra kapanır
    p.eventFilter(p._filtered, QEvent(QEvent.Leave))
    p._leave_since -= 0.2
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_minimal_leave_with_cursor_frozen_inside_panel_collapses(qapp):
    """Gerçek Wayland durumu: imleç yerli pencereye geçti, QCursor.pos panelin kenar pikselinde donuk; yalnız pencere Leave'i gelir."""
    from PySide6.QtCore import QEvent
    p = _minimal_open_panel()
    g = p.frameGeometry()
    edge = g.center()
    p._cursor_pos = lambda: edge                               # hiç değişmeyecek, panelin içinde
    p.eventFilter(p._filtered, QEvent(QEvent.Enter))
    p._poll()
    assert p.isVisible()
    p.eventFilter(p._filtered, QEvent(QEvent.Leave))
    p._poll()
    assert p.isVisible()                                       # 150 ms dolmadı
    p._leave_since -= 0.2
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_minimal_sticky_under_mouse_does_not_keep_panel_open(qapp):
    from PySide6.QtCore import QPoint
    p = _minimal_open_panel()
    g = p.frameGeometry()
    far = QPoint(g.left() - 300, g.top())
    p._cursor_pos = lambda: far
    p.underMouse = lambda: True                                # WA_UnderMouse takılı
    p._opened_at -= 10.0
    p._poll()                                                  # imleç dışarıda: sayaç başlar
    assert p.isVisible()
    p._outside_since -= 1.0
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_debug_log_off_by_default_and_writes_when_on(qapp, tmp_path, monkeypatch):
    from aphrodite import panel as pm
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    pm.dbg("x", a=1)
    assert not (tmp_path / "aphrodite" / "panel-debug.log").exists()
    monkeypatch.setattr(pm, "DEBUG_PANEL", True)
    pm.dbg("window-leave", a=1)
    assert "window-leave a=1" in (tmp_path / "aphrodite" / "panel-debug.log").read_text()


def _edge_panel(monkeypatch):
    from aphrodite import panel as pm
    monkeypatch.setattr(pm, "edge_heuristic_enabled", lambda: True)
    p = _minimal_open_panel()
    p._opened_at -= 10.0
    return p


def test_edge_freeze_near_left_edge_collapses(qapp, monkeypatch):
    from PySide6.QtCore import QEvent, QPoint
    p = _edge_panel(monkeypatch)
    g = p.frameGeometry()
    pos = QPoint(g.left() + 21, g.center().y())               # gerçek günlük: x=1641, geo.x=1620
    p._cursor_pos = lambda: pos
    p.eventFilter(p._filtered, QEvent(QEvent.Enter))           # hover=True, Leave hiç gelmiyor
    p._poll()
    assert p.isVisible()                                       # henüz 0,4 sn dolmadı
    p._still_since -= 0.5
    p._poll()
    assert not p.isVisible()
    p._tab.close()


def test_edge_freeze_center_stays_and_moving_stays(qapp, monkeypatch):
    from PySide6.QtCore import QPoint
    p = _edge_panel(monkeypatch)
    g = p.frameGeometry()
    c = g.center()
    p._cursor_pos = lambda: c
    p._poll()
    p._still_since -= 30.0                                     # panelin ortasında hiç kıpırdamıyor: okuyor
    p._poll()
    assert p.isVisible()
    edge = [QPoint(g.left() + 5, c.y())]
    p._cursor_pos = lambda: edge[0]
    p._poll()
    edge[0] = QPoint(g.left() + 6, c.y())                      # kenara yakın ama hareket ediyor
    p._poll()
    assert p.isVisible()
    p._tab.close()


def test_edge_freeze_disabled_off_xcb(qapp):
    from aphrodite import panel as pm
    assert pm.edge_heuristic_enabled() == (pm.QGuiApplication.platformName() == "xcb")


def test_tuck_button_only_in_minimal_and_tucks(qapp):
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    p = StatusPanel(b, Journal(None, None), lib)
    assert p.btn_tuck.isHidden() and p.btn_min.text() == "-"   # normal kipte `-` hâlâ küçültür
    p.btn_min.click()
    assert p.minimal and not p.btn_tuck.isHidden() and p.btn_min.text() == "[]"
    p.show()
    p.btn_tuck.click()
    assert not p.isVisible() and p.minimal and p._tab.isVisible()   # şerit kalır, kip açık
    p._tab.close()
