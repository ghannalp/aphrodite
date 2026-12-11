"""Pencere bayrakları ve teşhis anahtarı (A/B): ortam değişkeni `APHRODITE_AB=anahtar,anahtar`.

Çalışma alanı (3 parmak kaydırma) sorununu bulmak için: her anahtar bir şüpheliyi kapatır. Varsayılan (değişken yok)
davranış aynıdır. Anahtarlar:
  nostay    Qt.WindowStaysOnTopHint yok (X: _NET_WM_STATE_ABOVE)
  notool    Qt.Tool yok (X: UTILITY tipi, SKIP_TASKBAR)
  nofocus   WindowDoesNotAcceptFocus / WA_X11DoNotAcceptFocus yok
  keepattn  DEMANDS_ATTENTION temizlenmez (varsayılan: temizlenir)
  nosticky  VARSAYILAN artık "tüm çalışma alanlarında" (_NET_WM_DESKTOP = 0xFFFFFFFF); bu anahtar kapatır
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
    """EWMH: pencereyi tüm çalışma alanlarına koyar (varsayılan; `nosticky` kapatır) ve DEMANDS_ATTENTION'ı
    temizler (`keepattn` bırakır). Pencere eşlenmeden (map) mesaj yok sayılır: biraz sonra, bir kez daha geç."""
    if "nosticky" in ab() and "keepattn" in ab():
        return
    from PySide6.QtCore import QTimer
    for ms in (300, 800, 1500, 3000):
        QTimer.singleShot(ms, lambda: _apply_x(win_id))


def _apply_x(win_id: int) -> None:
    try:
        x11 = ctypes.CDLL(ctypes.util.find_library("X11"))
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XInternAtom.restype = ctypes.c_ulong
        x11.XDefaultRootWindow.restype = ctypes.c_ulong
        d = x11.XOpenDisplay(None)
        if not d:
            return
        dp = ctypes.c_void_p(d)

        class _Msg(ctypes.Structure):   # XClientMessageEvent (64 bit)
            _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                        ("display", ctypes.c_void_p), ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong),
                        ("format", ctypes.c_int), ("data", ctypes.c_long * 5), ("pad", ctypes.c_long * 5)]
        root = x11.XDefaultRootWindow(dp)

        def send(name: bytes, *data: int) -> None:
            m = _Msg(type=33, send_event=1, display=d, window=win_id,
                     message_type=x11.XInternAtom(dp, name, 0), format=32)
            for k, v in enumerate(data):
                m.data[k] = v
            x11.XSendEvent(dp, ctypes.c_ulong(root), 0, ctypes.c_long(0x180000), ctypes.byref(m))

        if "nosticky" not in ab():
            send(b"_NET_WM_DESKTOP", 0xFFFFFFFF, 1)
        if "keepattn" not in ab():   # _NET_WM_STATE_REMOVE=0
            send(b"_NET_WM_STATE", 0, x11.XInternAtom(dp, b"_NET_WM_STATE_DEMANDS_ATTENTION", 0), 0, 1)
        x11.XFlush(dp)
        x11.XCloseDisplay(dp)
    except Exception as e:  # noqa: BLE001
        log.warning("X ayarı yapılamadı: %s", e)


_xd: list = []


def x_raise(win_id: int) -> None:
    """Pencereyi tüm pencerelerin üstüne alır (EWMH _NET_RESTACK_WINDOW, kaynak=pager). GNOME 42/XWayland, bu
    pencerelerde Qt'nin raise_() (ConfigureRequest/XRaiseWindow) isteğini yok sayıyor; bu mesaj kabul ediliyor
    (2026-12-11 xprop denemesi). Pencere odak almaz."""
    try:
        if not _xd:
            x11 = ctypes.CDLL(ctypes.util.find_library("X11"))
            x11.XOpenDisplay.restype = ctypes.c_void_p
            x11.XInternAtom.restype = ctypes.c_ulong
            x11.XDefaultRootWindow.restype = ctypes.c_ulong
            d = x11.XOpenDisplay(None)
            if not d:
                return
            _xd.extend([x11, ctypes.c_void_p(d), x11.XInternAtom(ctypes.c_void_p(d), b"_NET_RESTACK_WINDOW", 0),
                        x11.XDefaultRootWindow(ctypes.c_void_p(d))])
        x11, dp, atom, root = _xd

        class _Msg(ctypes.Structure):
            _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                        ("display", ctypes.c_void_p), ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong),
                        ("format", ctypes.c_int), ("data", ctypes.c_long * 5), ("pad", ctypes.c_long * 5)]
        m = _Msg(type=33, send_event=1, display=dp.value, window=win_id, message_type=atom, format=32)
        m.data[0], m.data[1], m.data[2] = 2, 0, 0   # kaynak=pager, kardeş yok, Above
        x11.XSendEvent(dp, ctypes.c_ulong(root), 0, ctypes.c_long(0x180000), ctypes.byref(m))
        x11.XFlush(dp)
    except Exception as e:  # noqa: BLE001
        log.warning("raise başarısız: %s", e)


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
