"""Animasyon oynatıcı: zamanı kareye çevirir, kare değiştiyse haber verir."""
from __future__ import annotations

from typing import Callable

from .sprites import Animation, Frame


class Animator:
    def __init__(self) -> None:
        self._anim: Animation | None = None
        self._i = 0
        self._elapsed = 0
        self._on_done: Callable[[], None] | None = None
        self._on_loop: Callable[[], None] | None = None
        self._done = False
        self._dx = 0
        self._changed = False

    @property
    def animation(self) -> Animation | None:
        return self._anim

    @property
    def current_frame(self) -> Frame:
        assert self._anim is not None, "önce play() çağrılmalı"
        return self._anim.frames[self._i]

    @property
    def done(self) -> bool:
        return self._done

    def play(self, anim: Animation, on_done: Callable[[], None] | None = None,
             on_loop: Callable[[], None] | None = None) -> None:
        self._anim, self._i, self._elapsed = anim, 0, 0
        self._on_done, self._on_loop, self._done = on_done, on_loop, False
        self._changed = True

    def ms_to_next(self) -> int:
        """Bir sonraki kare değişimine kalan süre (ms)."""
        if self._anim is None or self._done:
            return 1000
        return max(1, self.current_frame.ms - self._elapsed)

    def consumed_dx(self) -> int:
        """Son tick'te geçilen karelerin dx toplamı."""
        return self._dx

    def tick(self, ms: int) -> bool:
        """`ms` kadar ilerletir. Kare değiştiyse (ya da araya yeni animasyon girdiyse) True."""
        self._dx = 0
        if self._anim is None:
            return False
        self._changed = False
        if self._done:
            return False
        self._elapsed += ms
        frames = self._anim.frames
        while self._elapsed >= frames[self._i].ms:
            self._elapsed -= frames[self._i].ms
            self._dx += frames[self._i].dx
            if self._i + 1 < len(frames):
                self._i += 1
                self._changed = True
            elif self._anim.loop:
                self._i = 0
                self._changed = True
                if self._on_loop is not None:
                    self._on_loop()   # çeşit değiştirmek için play() çağırabilir
                    break
            else:
                self._done = True
                self._elapsed = 0
                cb, self._on_done = self._on_done, None
                if cb is not None:
                    cb()  # yeni animasyon başlatabilir (play → _changed = True)
                break
        return self._changed
