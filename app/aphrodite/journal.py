"""Günlük sayaçlar ve "birlikte geçen gün" (kayıt dosyasındaki `first_run`, `daily`)."""
from __future__ import annotations

import time
from datetime import date, datetime


def today(now: float | None = None) -> str:
    return date.fromtimestamp(time.time() if now is None else now).isoformat()


EXTRA = ("meals", "drinks", "litter")   # günlük sayaçlar: mama, su, kum kabı
COUNT_ANIM = {"eat_to_stand": "meals", "drink_to_stand": "drinks", "litter_cover": "litter", "litter_hooded_out": "litter"}


class Journal:
    def __init__(self, first_run: object = None, daily: object = None, now: float | None = None) -> None:
        now = time.time() if now is None else now
        ok = isinstance(first_run, (int, float)) and not isinstance(first_run, bool) and 0 < first_run <= now + 86400
        self.first_run = float(first_run) if ok else now
        d = daily if isinstance(daily, dict) else {}
        self.date = d.get("date") if isinstance(d.get("date"), str) else today(now)
        self.caught = d["caught"] if isinstance(d.get("caught"), int) and d["caught"] >= 0 else 0
        self.missed = d["missed"] if isinstance(d.get("missed"), int) and d["missed"] >= 0 else 0
        for k in EXTRA:
            v = d.get(k)
            setattr(self, k, v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0)

    def _roll(self, now: float | None) -> None:
        t = today(now)
        if t != self.date:
            self.date, self.caught, self.missed = t, 0, 0
            for k in EXTRA:
                setattr(self, k, 0)

    def on_anim(self, anim: str, now: float | None = None) -> None:
        self._roll(now)
        if anim == "pounce_caught":
            self.caught += 1
        elif anim == "pounce_missed":
            self.missed += 1
        elif anim in COUNT_ANIM:
            k = COUNT_ANIM[anim]
            setattr(self, k, getattr(self, k) + 1)

    def today_counts(self, now: float | None = None) -> tuple[int, int]:
        self._roll(now)
        return self.caught, self.missed

    def days_together(self, now: float | None = None) -> int:
        """İlk çalıştırılan gün = 1. gün."""
        now = time.time() if now is None else now
        a = datetime.fromtimestamp(self.first_run).date()
        return max(1, (datetime.fromtimestamp(now).date() - a).days + 1)

    def to_dict(self) -> dict:
        return {"first_run": self.first_run, "daily": {"date": self.date, "caught": self.caught, "missed": self.missed,
                                                   **{k: getattr(self, k) for k in EXTRA}}}
