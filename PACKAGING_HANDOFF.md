# Packaging handoff (Step 14)

Branch `claude/paketleme-b4c7a6`. Status: Ubuntu single-file build done and measured; Windows not started (see `docs/windows-notes.md`).

- Format: PyInstaller `--onefile` (no AppImage: needs a downloaded appimagetool + FUSE2 at runtime; onefile is one self-contained file with no extra requirement).
- Build: `tools/build_linux.sh` → `dist/aphrodite` (~55 MB). Bundles `libxcb-cursor.so.0` from the build machine (Qt xcb needs it; not on stock Ubuntu).
- App hooks (small): `app.py` `launcher()` (autostart points to the frozen binary), `__main__.py` flags `--install/--uninstall/--purge`, new `install.py`, new `assets/app_icon.png` (256 px nearest-neighbour upscale of `tray_icon.png`).
- Measured: start ~1.6 s overhead (onefile extracts to /tmp), RSS ~154 MB vs ~147 MB from venv, idle CPU ~1.5 % vs ~0.8 % (noisy).
- Not done / ideas: tray menu entry "Install to app menu" (left out to avoid touching tray.py); AppImage; GitHub release (manager decides); first start does not self-install.
