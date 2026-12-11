"""Oturum açılınca başlatma: ~/.config/autostart/aphrodite.desktop"""
from __future__ import annotations

import os
from pathlib import Path


def _file() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "autostart" / "aphrodite.desktop"


def enable(exec_path: Path) -> None:
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(
        "[Desktop Entry]\nType=Application\nName=Afrodit\nComment=A tiny pixel-art cat living on your desktop\n"
        f'Exec="{exec_path}"\nTerminal=false\nX-GNOME-Autostart-enabled=true\n',
        encoding="utf-8",
    )


def disable() -> None:
    try:
        _file().unlink()
    except FileNotFoundError:
        pass


def is_enabled() -> bool:
    return _file().exists()
