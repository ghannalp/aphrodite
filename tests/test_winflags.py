from PySide6.QtCore import QTimer

from aphrodite import winflags


def _calls(monkeypatch, ab):
    got = []
    monkeypatch.setenv("APHRODITE_AB", ab)
    monkeypatch.setattr(QTimer, "singleShot", staticmethod(lambda ms, fn: got.append(ms)))
    winflags.make_sticky(123)
    return got


def test_sticky_and_attention_clear_by_default(monkeypatch):
    assert _calls(monkeypatch, "") == [300, 800, 1500, 3000]


def test_sticky_off_switches(monkeypatch):
    assert _calls(monkeypatch, "nosticky") != []          # dikkat temizliği hâlâ çalışır
    assert _calls(monkeypatch, "nosticky,keepattn") == []


def test_panel_uses_make_sticky():
    import inspect
    from aphrodite import panel
    assert "make_sticky" in inspect.getsource(panel.StatusPanel.showEvent)
