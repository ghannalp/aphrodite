"""Packaged build only: put the single-file binary in ~/.local/bin and add an app-menu entry (--install / --uninstall)."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from . import autostart

ASSETS = Path(__file__).resolve().parent.parent / "assets"
NAME = "aphrodite"


def _data() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def _paths() -> tuple[Path, Path, Path]:
    home = Path.home()
    return (home / ".local" / "bin" / NAME, _data() / "applications" / "aphrodite.desktop",
            _data() / "icons" / "hicolor" / "256x256" / "apps" / "aphrodite.png")


def install() -> int:
    if not getattr(sys, "frozen", False):
        print("--install only makes sense for the packaged binary (from a source checkout use ./run.sh).", file=sys.stderr)
        return 1
    exe, desktop, icon = _paths()
    src = Path(sys.executable)
    exe.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() != exe.resolve():
        tmp = exe.with_suffix(".new")
        shutil.copy2(src, tmp)
        tmp.chmod(0o755)
        os.replace(tmp, exe)   # safe even if an old copy is running
    icon.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ASSETS / "app_icon.png", icon)
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(
        "[Desktop Entry]\nType=Application\nName=Afrodit\nGenericName=Desktop cat\nKeywords=Aphrodite;Afrodit;cat;pet;\n"
        "Comment=A tiny pixel-art cat living on your desktop\n"
        f'Exec="{exe}"\nIcon={icon}\nTerminal=false\nCategories=Game;Amusement;\nStartupNotify=false\n', encoding="utf-8")
    if autostart.is_enabled():   # keep "Start on login" pointing at the installed copy
        autostart.enable(exe)
    print(f"Installed: {exe}\nMenu entry: {desktop}\nSearch for \"Afrodit\" in the Activities overview to start her.")
    return 0


def uninstall(purge: bool = False) -> int:
    exe, desktop, icon = _paths()
    autostart.disable()
    for f in (exe, desktop, icon):
        f.unlink(missing_ok=True)
    if purge:
        shutil.rmtree(Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "aphrodite", ignore_errors=True)
    print("Afrodit removed." + ("" if purge else " Settings in ~/.config/aphrodite were kept (use --uninstall --purge to delete them)."))
    return 0
