from pathlib import Path

from aphrodite import autostart


def test_autostart_enable_disable(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert not autostart.is_enabled()
    autostart.enable(Path("/x/run.sh"))
    f = tmp_path / "autostart" / "aphrodite.desktop"
    assert autostart.is_enabled() and f.exists()
    assert 'Exec="/x/run.sh"' in f.read_text()
    autostart.disable()
    assert not autostart.is_enabled()
    autostart.disable()  # ikinci kez hata vermez
