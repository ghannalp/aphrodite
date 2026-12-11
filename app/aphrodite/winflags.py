"""Pencere bayrakları ve teşhis anahtarı (A/B): ortam değişkeni `APHRODITE_AB=anahtar,anahtar`.

Çalışma alanı (3 parmak kaydırma) sorununu bulmak için: her anahtar bir şüpheliyi kapatır. Varsayılan (değişken yok)
davranış aynıdır. Anahtarlar:
  nostay    Qt.WindowStaysOnTopHint yok (X: _NET_WM_STATE_ABOVE)
  notool    Qt.Tool yok (X: UTILITY tipi, SKIP_TASKBAR)
  nofocus   WindowDoesNotAcceptFocus / WA_X11DoNotAcceptFocus yok
  sticky    tüm pencereler "tüm çalışma alanlarında" (_NET_WM_DESKTOP = 0xFFFFFFFF)
  noshape   X input şekli (ShapeInput) ayarlanmaz
  nocursor  imleç konumu yoklanmaz (QCursor.pos)
  freeze    kedi penceresi ilk karede donar (hiç taşıma/boyutlama/şekil yok; yalnız ilk kare)
  noraise   raise_() çağrıları atlanır (kedi/kap katman sırası değişmez)
  count     her saniye çağrı sayaçları stderr'e yazılır (setGeometry/raise/mask/input_region)
  noprops   kaplar/kum kabı/dolum pencereleri açılmaz (yalnız kedi)
"""
from __future__ import annotations

import ctypes
import ctypes.util
import logging
import os

from PySide6.QtCore import Qt

log = logging.getLogger(__name__)


def ab() -> frozenset[str]:
    return frozenset(s.strip() for s in os.environ.get("APHRODITE_AB", "").split(",") if s.strip())


def overlay_flags(transparent_for_input: bool = False, *, tool: bool = True) -> Qt.WindowType:
    """Kedi/kap/balon pencerelerinin ortak bayrakları (A/B anahtarlarına göre)."""
    a = ab()
    f = Qt.FramelessWindowHint
    if "nostay" not in a:
        f |= Qt.WindowStaysOnTopHint
    if tool and "notool" not in a:
        f |= Qt.Tool
    if "nofocus" not in a:
        f |= Qt.WindowDoesNotAcceptFocus
    if transparent_for_input:
        f |= Qt.WindowTransparentForInput
    return f


def no_focus_attrs() -> bool:
    return "nofocus" not in ab()


def make_sticky(win_id: int) -> None:
    """EWMH: pencereyi tüm çalışma alanlarına koyar (yalnız `sticky` anahtarında). Hata sessizce günlüğe yazılır."""
    if "sticky" not in ab():
        return
    from PySide6.QtCore import QTimer   # pencere eşlenmeden (map) mesaj yok sayılır: biraz sonra
    QTimer.singleShot(300, lambda: _send_sticky(win_id))


def _send_sticky(win_id: int) -> None:
    try:
        x11 = ctypes.CDLL(ctypes.util.find_library("X11"))
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XInternAtom.restype = ctypes.c_ulong
        x11.XDefaultRootWindow.restype = ctypes.c_ulong
        d = x11.XOpenDisplay(None)
        if not d:
            return
        atom = x11.XInternAtom(ctypes.c_void_p(d), b"_NET_WM_DESKTOP", 0)

        class _Msg(ctypes.Structure):   # XClientMessageEvent (64 bit)
            _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                        ("display", ctypes.c_void_p), ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong),
                        ("format", ctypes.c_int), ("data", ctypes.c_long * 5), ("pad", ctypes.c_long * 5)]
        m = _Msg(type=33, send_event=1, display=d, window=win_id, message_type=atom, format=32)
        m.data[0], m.data[1] = 0xFFFFFFFF, 1
        root = x11.XDefaultRootWindow(ctypes.c_void_p(d))
        x11.XSendEvent(ctypes.c_void_p(d), ctypes.c_ulong(root), 0, ctypes.c_long(0x180000), ctypes.byref(m))
        x11.XFlush(ctypes.c_void_p(d))
        x11.XCloseDisplay(ctypes.c_void_p(d))
    except Exception as e:  # noqa: BLE001
        log.warning("sticky ayarlanamadı: %s", e)


_counts: dict[str, int] = {}
_last = [0.0]


def count(name: str) -> None:
    """`count` anahtarında: çağrıları sayar, saniyede bir `[count] a=3 b=1` yazar (teşhis)."""
    if "count" not in ab():
        return
    import sys
    import time
    _counts[name] = _counts.get(name, 0) + 1
    now = time.monotonic()
    if now - _last[0] >= 1.0:
        if _last[0]:
            print("[count] " + " ".join(f"{k}={v}" for k, v in sorted(_counts.items())), file=sys.stderr, flush=True)
        _counts.clear()
        _last[0] = now


def skip_raise() -> bool:
    return "noraise" in ab()
