"""Tepsi simgeleri: Afrodit'in kafası.

- 64×64: stüdyonun 1:1 çizdiği kafa (studio/local/snaps/icon-head.png, 32×32) 2× en-yakın büyütülür
  (piksel sanatı bozulmasın diye ara renk yok).
- 22×22: bu boyutta yüz okunsun diye elle tasarlanmış piksel haritası (aşağıda), renkler stüdyo paletinden.

Kullanım:  python3 studio/tools/tray_icon.py <çıktı klasörü>
Yalnızca PIL gerekir (sistem Python'unda var); uygulama bağımlılığı değildir.
"""
import re
import sys
from pathlib import Path

from PIL import Image

STUDIO = Path(__file__).resolve().parent.parent
PALETTE_JS = (STUDIO / "js" / "palette.js").read_text()
C = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in re.findall(r'(\w+): "(#[0-9A-Fa-f]{6})"', PALETTE_JS)}

# 22×22 elle çizim. Harfler:
#  k dış çizgi · c krem · C koyu krem · m geçiş · b maske kenarı · B maske · D maske koyu · K kulak koyu
#  L kulak açık kenar · a göz (buz mavisi) · A göz kenarı · p göz bebeği · n burun · w bıyık (beyaz)
ICON22 = [
    "......................",
    "...kkkk.......kkkk....",
    "..kKLLKkkkkkkkKLLKk...",
    "..kKKKcccccccccKKKk...",
    "..kKKcccmmmmmcccKKk...",
    ".kccccmmbbbbbmmccccck.",
    ".kcccmbbBBBBBbbmcccck.",
    "kccccbBBBBBBBBBbccccck",
    "kcccbBBBBBBBBBBBbcccck",
    "kcccbaaaBBBBBaaabcccck",
    "kcccbapaBBBBBapabcccck",
    "kcccbaaaBBBBBaaabcccck",
    "kcccbBBBBnnnBBBBbcccck",
    "wwccbBBBBDnDBBBBbccwwk",
    "kccccbBBDBBBDBBbccccck",
    "kwwccbBBBBBBBBBbccwwck",
    ".kcccmbBBBBBBBbmcccck.",
    ".kCcccmbbBBBbbmccccCk.",
    "..kCccccmmbbbmmcccCk..",
    "...kkCCccccccccCCkk...",
    ".....kkkkkkkkkkkk.....",
    "......................",
]
MAP = {
    "k": C["lineCool"], "c": C["cream1"], "C": C["cream2"], "m": C["mist1"], "b": C["blue2"], "B": C["blue3"],
    "D": C["blue5"], "K": C["blue4"], "L": C["blue2"], "a": C["eye0"], "A": C["eye1"], "p": C["pupil"],
    "n": C["noseD"], "w": C["shine"],
}


def icon22() -> Image.Image:
    assert len(ICON22) == 22 and all(len(r) == 22 for r in ICON22), [len(r) for r in ICON22]
    im = Image.new("RGBA", (22, 22), (0, 0, 0, 0))
    for y, row in enumerate(ICON22):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), MAP[ch] + (255,))
    return im


def icon64() -> Image.Image:
    head = Image.open(STUDIO / "local" / "snaps" / "icon-head.png").convert("RGBA")
    assert head.size == (32, 32), head.size
    # alfa yalnızca 0/255
    px = head.load()
    for y in range(32):
        for x in range(32):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255 if a >= 128 else 0)
    return head.resize((64, 64), Image.NEAREST)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else STUDIO / "local" / "onizleme")
    out.mkdir(parents=True, exist_ok=True)
    icon64().save(out / "tray_icon.png")
    icon22().save(out / "tray_icon_22.png")
    print("yazıldı:", out / "tray_icon.png", out / "tray_icon_22.png")
