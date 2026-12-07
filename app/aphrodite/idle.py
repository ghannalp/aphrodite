"""Kullanıcı bilgisayarı kaç saniyedir kullanmıyor? GNOME'un IdleMonitor'una D-Bus ile sorar."""
from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QTimer, Signal

log = logging.getLogger(__name__)

SERVICE = "org.gnome.Mutter.IdleMonitor"
PATH = "/org/gnome/Mutter/IdleMonitor/Core"
POLL_MS = 5000


class IdleWatcher(QObject):
    idle_changed = Signal(float)   # boşta kalınan süre, saniye (her sorguda)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._iface = None
        try:
            from PySide6.QtDBus import QDBusConnection, QDBusInterface
            bus = QDBusConnection.sessionBus()
            if bus.isConnected():
                iface = QDBusInterface(SERVICE, PATH, SERVICE, bus)
                if iface.isValid():
                    iface.setTimeout(500)
                    self._iface = iface
        except Exception as e:  # noqa: BLE001 — D-Bus yoksa sessizce hiç sinyal vermeyiz
            log.info("IdleMonitor kullanılamıyor: %s", e)
        if self._iface is None:
            log.info("IdleMonitor bulunamadı; boşta kalma izlenmeyecek")
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.poll)

    @property
    def available(self) -> bool:
        return self._iface is not None

    def start(self) -> None:
        if self._iface is not None:
            self.poll()
            self._timer.start(POLL_MS)

    def poll(self) -> None:
        if self._iface is None:
            return
        try:
            reply = self._iface.call("GetIdletime")
            args = reply.arguments()
            if args:
                self.idle_changed.emit(float(args[0]) / 1000.0)
        except Exception as e:  # noqa: BLE001
            log.debug("GetIdletime başarısız: %s", e)
