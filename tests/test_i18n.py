"""Dil değiştirme: anahtar eşitliği, tepsi metinleri, kalıcılık."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import pytest

from aphrodite import i18n, persist
from aphrodite.tray import Tray


@pytest.fixture(autouse=True)
def _reset():
    i18n.set_lang("en")
    yield
    i18n.set_lang("en")


def test_keys_match():
    en, tr_ = i18n.STRINGS["en"], i18n.STRINGS["tr"]
    assert set(en) == set(tr_)
    assert all(v for v in tr_.values())


def test_fallback_and_default():
    assert i18n.get_lang() == "en"
    assert i18n.set_lang("xx") == "en"
    assert i18n.tr("no.such.key") == "no.such.key"
    i18n.set_lang("tr")
    i18n.STRINGS["en"]["_only_en"] = "only"
    try:
        assert i18n.tr("_only_en") == "only"
    finally:
        del i18n.STRINGS["en"]["_only_en"]


def test_turkish_upper():
    i18n.set_lang("tr")
    assert i18n.upper("açlık") == "AÇLIK" and i18n.upper("mama") == "MAMA" and i18n.upper("tırnak") == "TIRNAK"
    assert i18n.upper("Afrodit".replace("A", "a")) == "AFRODİT"


def test_tray_switch(qapp):
    t = Tray(False)
    t._on_visible()   # gizli
    t.retranslate()
    assert t.act_visible.text() == "Show"
    i18n.set_lang("tr")
    t.retranslate()
    assert t.act_quit.text() == "Çık" and t.act_visible.text() == "Göster" and t.act_game_food.text() == "Mama ver…"
    assert t.act_showcase.text() == "Tüm hareketleri göster" and t.quick_menu.title() == "Hızlı doldur"
    t.set_showcase(True)
    assert t.act_showcase.text() == "Gösteriyi durdur"
    i18n.set_lang("en")
    t.retranslate()
    assert t.act_quit.text() == "Quit" and t.act_showcase.text() == "Stop showcase"


def test_language_persists(tmp_path):
    f = tmp_path / "state.json"
    persist.save_state(f, {"lang": "tr"})
    assert persist.load_state(f).get("lang") == "tr"


def test_panel_switch(qapp):
    import random
    from aphrodite.brain import Brain
    from aphrodite.journal import Journal
    from aphrodite.needs import Needs
    from aphrodite.panel import StatusPanel, activity_text
    from aphrodite.panelthemes import diary_lines
    from aphrodite.sprites import load_library
    lib = load_library("app/assets")
    b = Brain(random.Random(1), Needs(), bounds=(100, 900), available=set(lib))
    p = StatusPanel(b, Journal(None, None), lib)
    got = []
    p.language_requested.connect(got.append)
    assert p.btn_food.text() == "Give food" and p.flag_btns["en"].active and not p.flag_btns["tr"].active
    p.flag_btns["tr"].clicked.emit("tr")
    assert got == ["tr"]
    i18n.set_lang("tr")
    p.retranslate()
    assert p.btn_food.text() == "Mama ver" and p.btn_litter.text() == "Kumu temizle" and p.flag_btns["tr"].active
    assert p.btn_min.toolTip() == "Kenara küçült" and activity_text("", "pet") == "seviliyor"
    for th in ("retro", "diary", "card"):
        p.set_theme(th)
        p.show()
        p.grab()
    assert diary_lines(p.data())[-1] == "Birlikte 1. gün."
