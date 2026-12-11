"""Animasyon oynatıcı: zamanı kareye çevirir, kare değiştiyse haber verir."""
from __future__ import annotations

from typing import Callable

from .sprites import Animation, Frame


TRACK_STEP_MS = 100   # kafa takibinde komşu kareye geçiş aralığı


class Animator:
    def __init__(self) -> None:
        self._anim: Animation | None = None
        self._i = 0
        self._elapsed = 0
        self._on_done: Callable[[], None] | None = None
        self._on_loop: Callable[[], None] | None = None
        self._done = False
        self._dx = 0
        self._sdx = 0.0
        self._changed = False
        self._track: dict | None = None   # kafa takibi modu: yön çizelgesi (kare = taraf×back + yükseklik)
        self._track_target = 0
        self._release = False
        self._track_elapsed = 0
        self._block: tuple[int, int] | None = None   # yatma bloğu (başlangıç, uzunluk): döngü yalnız bu karelerde döner

    @property
    def tracking(self) -> bool:
        return self._track is not None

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
        self._track = None
        self._block = None
        self._on_done, self._on_loop, self._done = on_done, on_loop, False
        self._changed = True

    def play_track(self, anim: Animation, on_done: Callable[[], None] | None = None) -> None:
        """Yön çizelgeli animasyon (loaf_head_track): kare 0'dan başlar, hedef kareye komşu adımlarla ilerler."""
        assert anim.track is not None
        self.play(anim, on_done=on_done)
        self._track, self._track_target, self._release, self._track_elapsed = anim.track, 0, False, 0

    def set_block(self, block: int) -> None:
        """Yatma düzeyi bloğuna geç (drag_scruff): aynı salınma anındaki (kare mod loop) karşılık kareye atlar."""
        anim = self._anim
        if anim is None or anim.lean is None:
            return
        n = anim.lean["loop"]
        self._i = block * n + (self._i % n)
        self._block = (block * n, n)
        self._changed = True

    @property
    def block(self) -> int | None:
        return None if self._block is None or self._anim is None else self._block[0] // self._anim.lean["loop"]

    def set_track_target(self, index: int) -> None:
        if self._track is not None and self._anim is not None:
            self._track_target = max(0, min(len(self._anim.frames) - 1, index))

    def release(self) -> None:
        """Takibi bırak: kare 0'a (önde/düz) dön, sonra bitti say."""
        if self._track is not None:
            self._release, self._track_target = True, 0

    def _tick_track(self, ms: int) -> bool:
        from .hunt import track_step
        assert self._track is not None
        self._track_elapsed += ms
        step_ms = TRACK_STEP_MS
        while self._track_elapsed >= step_ms:
            self._track_elapsed -= step_ms
            nxt = track_step(self._i, self._track_target, self._track["back"])
            if nxt != self._i:
                self._i, self._changed = nxt, True
        if self._release and self._i == 0:
            self._done, self._track = True, None
            cb, self._on_done = self._on_done, None
            if cb is not None:
                cb()
        return self._changed

    def _smooth(self, ms: int) -> float:
        frames, i, el, rem, out = self._anim.frames, self._i, self._elapsed, ms, 0.0
        while rem > 0:
            f = frames[i]
            take = min(rem, f.ms - el)
            out += f.dx * take / f.ms
            rem -= take
            el += take
            if el >= f.ms:
                el = 0
                if i + 1 < len(frames):
                    i += 1
                elif self._anim.loop:
                    i = 0
                else:
                    break
        return out

    def ms_to_next(self) -> int:
        """Bir sonraki kare değişimine kalan süre (ms)."""
        if self._anim is None or self._done:
            return 1000
        if self._track is not None:
            return max(1, TRACK_STEP_MS - self._track_elapsed)
        return max(1, self.current_frame.ms - self._elapsed)

    @property
    def moving(self) -> bool:
        """Geçerli kare kediyi kaydırıyor mu (zemin hareketi için hızlı tick gerekir)."""
        return self._anim is not None and not self._done and self._track is None and self.current_frame.dx != 0

    def smooth_dx(self) -> float:
        """Son tick'te kat edilmesi gereken yol (kesirli): her karenin dx'i o karenin süresine eşit yayılır.
        Toplam, kare kare `consumed_dx` ile aynıdır; fark: hareket kare sınırında sıçramaz, her tick'te akar."""
        return self._sdx

    def consumed_dx(self) -> int:
        """Son tick'te geçilen karelerin dx toplamı."""
        return self._dx

    def tick(self, ms: int) -> bool:
        """`ms` kadar ilerletir. Kare değiştiyse (ya da araya yeni animasyon girdiyse) True."""
        self._dx = 0
        self._sdx = 0.0
        if self._anim is None:
            return False
        self._changed = False
        if self._done:
            return False
        if self._track is not None:
            return self._tick_track(ms)
        self._sdx = self._smooth(ms)
        self._elapsed += ms
        frames = self._anim.frames
        while self._elapsed >= frames[self._i].ms:
            self._elapsed -= frames[self._i].ms
            self._dx += frames[self._i].dx
            if self._block is not None and self._i + 1 >= self._block[0] + self._block[1]:
                self._i = self._block[0]
                self._changed = True
            elif self._i + 1 < len(frames):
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
