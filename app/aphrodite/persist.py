"""Kayıt dosyası (~/.config/aphrodite/state.json): ihtiyaçlar, konum, yön. Atomik yazma; bozuk dosya yedeklenir."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

log = logging.getLogger(__name__)

DEFAULT_NEEDS = {"energy": 0.3, "hunger": 0.2, "thirst": 0.2, "play": 0.2, "attention": 0.2}


def default_state() -> dict:
    return {"needs": dict(DEFAULT_NEEDS), "x": None, "facing": "right"}


def default_path() -> Path:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "aphrodite" / "state.json"


def _valid(raw: object) -> dict:
    """Bilinen alanları doğrular; geçersiz olanı varsayılanla değiştirir. Hiç geçerli değilse ValueError."""
    if not isinstance(raw, dict):
        raise ValueError("kök nesne değil")
    state = default_state()
    needs = raw.get("needs", {})
    if not isinstance(needs, dict):
        raise ValueError("needs nesne değil")
    for k in DEFAULT_NEEDS:
        v = needs.get(k, DEFAULT_NEEDS[k])
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"needs.{k} sayı değil")
        state["needs"][k] = min(1.0, max(0.0, float(v)))
    x = raw.get("x")
    if x is not None:
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise ValueError("x sayı değil")
        state["x"] = int(x)
    if raw.get("facing") in ("left", "right"):
        state["facing"] = raw["facing"]
    for k, v in raw.items():   # ileride eklenen alanlar (kaplar vb.) korunur
        state.setdefault(k, v)
    return state


def load_state(path: Path) -> dict:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return default_state()
    except OSError as e:
        log.warning("kayıt okunamadı: %s", e)
        return default_state()
    try:
        return _valid(json.loads(text))
    except ValueError as e:   # JSONDecodeError de ValueError'dır
        bak = path.with_name(path.name + ".bak")
        log.warning("bozuk kayıt (%s); %s olarak saklanıyor", e, bak.name)
        try:
            os.replace(path, bak)
        except OSError:
            pass
        return default_state()


def save_state(path: Path, state: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=1), encoding="utf-8")
    os.replace(tmp, path)
