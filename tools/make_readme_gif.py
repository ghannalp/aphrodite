"""README için tanıtım GIF'i üretir: app/assets şeritlerinden kısa bir sahne.

Dış kütüphane gerekmez: kareler PySide6 QImage ile okunur, GIF kodlayıcı (LZW) burada.
Çalıştırma:  .venv/bin/python tools/make_readme_gif.py  →  docs/afrodit.gif
"""
import json
import struct
import sys
from pathlib import Path

from PySide6.QtGui import QImage

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "app" / "assets"
OUT = ROOT / "docs" / "afrodit.gif"

SCALE = 2
CANVAS_W, CANVAS_H = 260, 112
BG = (0xF3, 0xEE, 0xE6)
FLOOR = (0xD9, 0xD0, 0xC3)

# (animasyon, tekrar, en fazla süre ms ya da None)
SCENE = [
    ("stand_to_walk", 1, None),
    ("walk", 4, None),
    ("stand_to_sit", 1, None),
    ("sit_idle", 1, 1200),
    ("sit_yawn", 1, None),
    ("sit_to_loaf", 1, None),
    ("loaf_blink", 1, None),
    ("loaf_to_sleep", 1, None),
    ("sleep", 1, 4000),
]


def load(name):
    meta = json.loads((ASSETS / f"{name}.json").read_text())
    img = QImage(str(ASSETS / f"{name}.png")).convertToFormat(QImage.Format_RGBA8888)
    return meta, img


def render_frames():
    frames = []  # (rgb bytes, ms)
    x = 8
    for name, reps, limit in SCENE:
        meta, img = load(name)
        fw, fh = meta["frame_w"], meta["frame_h"]
        used = 0
        for _ in range(reps):
            for i, fr in enumerate(meta["frames"]):
                if limit is not None and used >= limit:
                    break
                buf = bytearray()
                for _ in range(CANVAS_W * CANVAS_H):
                    buf += bytes(BG)
                for yy in range(CANVAS_H - 4, CANVAS_H):
                    for xx in range(CANVAS_W):
                        o = (yy * CANVAS_W + xx) * 3
                        buf[o:o + 3] = bytes(FLOOR)
                for py in range(fh):
                    for px in range(fw):
                        c = img.pixelColor(i * fw + px, py)
                        a = c.alpha()
                        if a == 0:
                            continue
                        cx, cy = x + px, py
                        if not (0 <= cx < CANVAS_W and 0 <= cy < CANVAS_H):
                            continue
                        o = (cy * CANVAS_W + cx) * 3
                        for k, v in enumerate((c.red(), c.green(), c.blue())):
                            buf[o + k] = (v * a + buf[o + k] * (255 - a)) // 255
                frames.append((bytes(buf), fr["ms"]))
                used += fr["ms"]
                x += fr.get("dx", 0)
    # ardışık aynı kareleri birleştir
    merged = []
    for buf, ms in frames:
        if merged and merged[-1][0] == buf:
            merged[-1][1] += ms
        else:
            merged.append([buf, ms])
    return merged


def build_palette(frames):
    colors = {}
    for buf, _ in frames:
        for i in range(0, len(buf), 3):
            colors.setdefault(buf[i:i + 3], len(colors))
    if len(colors) > 256:
        sys.exit(f"çok renk: {len(colors)} (>256)")
    return colors


def lzw(indices, min_size):
    clear, eoi = 1 << min_size, (1 << min_size) + 1
    out, bitbuf, nbits = bytearray(), 0, 0
    size = min_size + 1

    def emit(code):
        nonlocal bitbuf, nbits
        bitbuf |= code << nbits
        nbits += size
        while nbits >= 8:
            out.append(bitbuf & 0xFF)
            bitbuf >>= 8
            nbits -= 8

    table = {bytes([i]): i for i in range(clear)}
    nxt = eoi + 1
    emit(clear)
    w = b""
    for idx in indices:
        wc = w + bytes([idx])
        if wc in table:
            w = wc
            continue
        emit(table[w])
        if nxt < 4096:
            table[wc] = nxt
            nxt += 1
            if nxt > (1 << size) and size < 12:
                size += 1
        else:
            emit(clear)
            table = {bytes([i]): i for i in range(clear)}
            nxt, size = eoi + 1, min_size + 1
        w = bytes([idx])
    if w:
        emit(table[w])
    emit(eoi)
    if nbits:
        out.append(bitbuf & 0xFF)
    return bytes(out)


def write_gif(frames, palette):
    W, H = CANVAS_W * SCALE, CANVAS_H * SCALE
    bits = max(1, (len(palette) - 1).bit_length())
    pal = bytearray(3 * (1 << bits))
    for rgb, i in palette.items():
        pal[3 * i:3 * i + 3] = rgb
    out = bytearray(b"GIF89a")
    out += struct.pack("<HHBBB", W, H, 0x80 | (bits - 1), 0, 0) + pal
    out += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"  # sonsuz döngü
    min_size = max(2, bits)
    for buf, ms in frames:
        out += b"\x21\xF9\x04\x00" + struct.pack("<H", max(2, round(ms / 10))) + b"\x00\x00"
        out += b"\x2C" + struct.pack("<HHHHB", 0, 0, W, H, 0)
        idx = bytearray()
        for y in range(H):
            row = bytearray()
            sy = y // SCALE
            for x in range(CANVAS_W):
                o = (sy * CANVAS_W + x) * 3
                row += bytes([palette[buf[o:o + 3]]]) * SCALE
            idx += row
        data = lzw(idx, min_size)
        out.append(min_size)
        for i in range(0, len(data), 255):
            chunk = data[i:i + 255]
            out.append(len(chunk))
            out += chunk
        out.append(0)
    out.append(0x3B)
    OUT.write_bytes(out)


if __name__ == "__main__":
    frames = render_frames()
    palette = build_palette(frames)
    write_gif(frames, palette)
    total = sum(ms for _, ms in frames)
    print(f"{OUT.relative_to(ROOT)}: {len(frames)} kare, {total / 1000:.1f} s, "
          f"{len(palette)} renk, {OUT.stat().st_size // 1024} KB")
