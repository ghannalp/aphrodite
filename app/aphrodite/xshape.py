"""Pencerenin tıklama bölgesini (X Shape "input" şekli) ayarlar.

Qt'nin QWidget.setMask'i yalnızca görünüm şeklini (ShapeBounding) ayarlar. GNOME (Mutter) XWayland
pencerelerine tıklamayı dağıtırken tıklama şekline (ShapeInput) bakar; ayarlanmazsa pencerenin tamamı
tıklama alır ve alttaki pencerelere hiçbir şey geçmez (2026-12-07'de ölçüldü). Bu modül ShapeInput'u
libXext ile doğrudan ayarlar. X dışı platformlarda (offscreen testler vb.) sessizce hiçbir şey yapmaz.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import logging

from PySide6.QtGui import QGuiApplication, QRegion

log = logging.getLogger(__name__)

_SHAPE_INPUT = 2
_SHAPE_SET = 0
_UNSORTED = 0


class _XRect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_short), ("y", ctypes.c_short),
                ("width", ctypes.c_ushort), ("height", ctypes.c_ushort)]


_libs: tuple | None = None
_display = None


def _open():
    global _libs, _display
    if _libs is None:
        x11 = ctypes.cdll.LoadLibrary(ctypes.util.find_library("X11") or "libX11.so.6")
        xext = ctypes.cdll.LoadLibrary(ctypes.util.find_library("Xext") or "libXext.so.6")
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x11.XFlush.argtypes = [ctypes.c_void_p]
        xext.XShapeCombineRectangles.argtypes = [
            ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            ctypes.POINTER(_XRect), ctypes.c_int, ctypes.c_int, ctypes.c_int]
        _libs = (x11, xext)
        _display = x11.XOpenDisplay(None)
    return _libs, _display


_last: dict[int, tuple] = {}   # pencere → son uygulanan şekil


def set_input_region(window_id: int, region: QRegion, force: bool = False) -> bool:
    """Pencerenin tıklama alan bölgesini `region` yapar (pencere koordinatları). Boş bölge = hiç tıklama almaz.

    X üzerinde değilsek ya da kütüphaneler yoksa False döner.
    """
    from .winflags import ab
    if "noshape" in ab():
        return False
    if QGuiApplication.platformName() != "xcb":
        return False
    try:
        (x11, xext), dpy = _open()
    except OSError as e:  # kütüphane yok
        log.warning("X shape kütüphanesi yüklenemedi: %s", e)
        return False
    if not dpy:
        return False
    rects = [(r.x(), r.y(), r.width(), r.height()) for r in region]
    key = (window_id, tuple(rects))
    if not force and _last.get(window_id) == key:   # aynı şekil: X'e gitme
        return True
    _last[window_id] = key
    arr = (_XRect * max(1, len(rects)))()
    for i, r in enumerate(rects):
        arr[i] = _XRect(*r)
    xext.XShapeCombineRectangles(dpy, window_id, _SHAPE_INPUT, 0, 0, arr, len(rects), _SHAPE_SET, _UNSORTED)
    x11.XFlush(dpy)
    return True
