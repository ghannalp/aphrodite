# Windows port notes (Step 15)

## What is Linux-specific today

| Area | File | What it does on Linux | Windows equivalent |
|---|---|---|---|
| Platform forcing | `__main__.py`, `run.sh` | `QT_QPA_PLATFORM=xcb` (XWayland) | Drop it; the default `windows` plugin is right |
| Click-through shape | `xshape.py` (ctypes → libXext XShape) | Input region = cat's opaque pixels | `WS_EX_TRANSPARENT` toggled per mouse position, or `SetWindowRgn` with the sprite mask; or `WS_EX_LAYERED` + per-pixel alpha (Qt translucent window already gives hit-testing by alpha only if layered) |
| Window flags | `winflags.py`, `window.py`, `propwin.py` | X11 properties: sticky, skip taskbar, no focus, keep above, workspace handling (`_NET_WM_*`) | `Qt.Tool`, `WindowStaysOnTopHint`, `WS_EX_NOACTIVATE`, `WS_EX_TOOLWINDOW` (hides from taskbar/Alt-Tab) |
| Idle detection | `idle.py` (QtDBus → `org.gnome.Mutter.IdleMonitor`) | User idle/active signal | `GetLastInputInfo` via ctypes (poll ~1 s) |
| Autostart | `autostart.py` | `~/.config/autostart/aphrodite.desktop` | `HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run` value, or a `.lnk` in `shell:startup` |
| Config/state dir | `persist.py`, `autostart.py` | `$XDG_CONFIG_HOME` / `~/.config/aphrodite` | `%APPDATA%\\aphrodite` (use `QStandardPaths.AppConfigLocation`) |
| Launcher for autostart | `app.py` `launcher()` | Installed binary when frozen | `sys.executable` of the `.exe` (already handled by the `frozen` check) |
| Install/uninstall | `install.py` | `~/.local/bin`, `.desktop`, icon | Installer (Inno Setup / MSI) or just a portable folder + Start-menu shortcut |
| Cursor position | `app.py` / world | Wayland limits cursor reads to XWayland windows | Not an issue: `QCursor.pos()` works globally |
| Work area | `world.py` | Screen geometry minus GNOME panel/dock (left dock) | `QScreen.availableGeometry()` already accounts for the taskbar |
| Lock file | `app.py` (`QLockFile`) | Portable | Works as is |
| Tray | `tray.py` | Needs AppIndicator extension | `QSystemTrayIcon` works natively |

Everything else (brain, needs, sprites, balloons, mini-games, persistence format, panel) is pure Qt/Python and portable.

## Suggested approach

1. Introduce a tiny platform layer (`platform_linux.py` / `platform_windows.py`) behind the four seams: click shape, window flags, idle, autostart.
   Select by `sys.platform`; keep the Linux code untouched.
2. Bundle with PyInstaller on Windows exactly like `tools/build_linux.sh` (`--onefile`, `--add-data "app/assets;assets"`; note the `;` separator on Windows).
   Build on a Windows machine (PyInstaller does not cross-compile). Python 3.10 + `PySide6-Essentials` wheels are available for Windows.
   Prefer `--onedir` zipped or an Inno Setup installer if onefile start-up (~2 s, plus antivirus scans of the temp extraction) feels slow; unsigned `.exe` files trigger SmartScreen warnings, so mention it in the README.
3. Use `--windowed` so no console opens; replace `print` in `install.py` use with the installer.
4. Test on the user's dual-boot Windows: transparency, click-through, taskbar position (bottom edge is now above the taskbar), multi-monitor, DPI scaling (Qt high-DPI; sprites are 1:1 pixel art, so set `Qt.HighDpiScaleFactorRoundingPolicy.PassThrough` or integer scaling).
