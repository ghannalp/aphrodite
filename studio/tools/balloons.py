"""Adım 9 D — balonlar (eki-5): kedinin başının üstünde beliren küçük piksel simgeler.

  python3 studio/tools/balloons.py preview   # studio/local/onizleme/balonlar.png + balonlar.gif (Git'e girmez)
  python3 studio/tools/balloons.py export    # app/assets/balloon_<ad>.png/.json + manifest "balloons"

Balon = beyaz konuşma baloncuğu (kedinin dış çizgisiyle aynı renk) + içinde 9 px'lik simge; kuyruğu sol altta.
`zzz` baloncuksuz: beyaz, dış çizgili Z harfleri yukarı süzülür. Simgeler elle piksel piksel çizilir (bu boyda
vektör yuvarlaması bozuyor).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from props import ASSETS, LINE, LOCAL, hexc, outline_ring  # noqa: E402

W, H = 21, 20                    # kare
AX, AY = 4, 18                   # kuyruk ucu (dış çizginin uç pikseli) (çapa): uygulama bunu kedinin baş noktasına koyar
WHITE, SHADE = "#FFFFFF", "#E6E1E4"

# Simgeler: harf → renk. "." boş. Ortaya yerleştirilir.
COL = {
    "R": "#E0484E", "r": "#A8323A", "w": "#FFD6D8",                      # kırmızı (kalp, sinir), parıltı
    "B": "#5AA6E6", "b": "#3A78B8", "c": "#D4ECFF",                      # su damlası
    "O": "#F29A57", "o": "#C46E34", "e": "#3B3236",                      # balık (mama)
    "Q": "#6B5FB5", "q": "#4A3F8A",                                      # soru
    "X": "#F07A2E", "x": "#B85418",                                      # ünlem
}
ICONS = {
    "heart": [
        ".RR...RR.",
        "RwRR.RRRR",
        "RwRRRRRRR",
        "RRRRRRRRr",
        ".RRRRRRr.",
        "..RRRRr..",
        "...RRr...",
        "....r....",
    ],
    "angry": [
        ".RR...RR.",
        "..R...R..",
        "R.R...R.R",
        "RR.....RR",
        ".........",
        "RR.....RR",
        "R.R...R.R",
        "..R...R..",
        ".RR...RR.",
    ],
    "drop": [
        "...B...",
        "...B...",
        "..BBB..",
        "..BBB..",
        ".BcBBB.",
        "BcBBBBB",
        "BcBBBBb",
        ".BBBBb.",
        "..bbb..",
    ],
    "food": [
        "...OOO....",
        ".OOOOOOO.o",
        "OeOOOOOOoo",
        ".OoOOOOO.o",
        "...ooo....",
    ],
    "exclaim": [
        "XX",
        "XX",
        "XX",
        "XX",
        "Xx",
        "..",
        "XX",
        "xx",
    ],
    "question": [
        ".QQQQ.",
        "QQ..QQ",
        "....QQ",
        "...QQ.",
        "..QQ..",
        "..qq..",
        "......",
        "..QQ..",
        "..qq..",
    ],
}
# Baş tepesi (eki-5): döngü adı → [dx, dy], kare-0 zemin noktasına göre, kedi sağa bakarken (sola bakınca dx ters).
# Ölçüm: kafa ekleminin ±10 sütununda en üst opak piksel (kulak ucu), dy = döngü boyunca en yüksek. sit_wait_bowl
# ve mikrolar kendi döngüsünün noktasını kullanır. Uygulama balonun çapasını (kuyruk ucu) HEAD_GAP px yukarı koyar.
HEAD_TOP = {
    "stand_idle": [26, -68], "walk": [29, -66], "walk_sniff": [29, -66], "run": [28, -69], "run_hop": [28, -74],
    "sit_idle": [15, -67], "loaf_idle": [28, -46], "sleep": [33, -39], "sleep_curl": [21, -32],
    "sleep_side": [35, -34], "stalk": [34, -54], "crouch": [35, -43], "eat": [41, -39], "drink": [39, -36],
    "litter_squat": [26, -77], "loaf_front": [6, -43], "sleep_front": [6, -32], "knead_loop": [6, -43],
    "sit_corner": [-2, -81],
}
HEAD_GAP = 2
NAMES = ["angry", "heart", "drop", "food", "zzz", "exclaim", "question"]


def bubble_mask(w, h, x0, y0, tail=True):
    """Köşeleri yuvarlak dikdörtgen (w×h, sol üst x0,y0) + sol altta kuyruk. Dolu piksellerin kümesi."""
    m = set()
    for y in range(h):
        for x in range(w):
            cut = (x in (0, w - 1) and y in (0, 1, h - 2, h - 1)) or (y in (0, h - 1) and x in (0, 1, w - 2, w - 1))
            if not cut:
                m.add((x0 + x, y0 + y))
    if tail:                                       # kuyruk: alt kenardan sol alta 3 basamak
        bx, by = x0 + 3, y0 + h
        for k, xs in enumerate(((0, 1, 2), (0, 1), (0,))):
            for dx in xs:
                m.add((bx + dx - k // 2, by + k))
    return m


def paint(mask, shade_from=None):
    im = np.zeros((H, W, 4), np.uint8)
    lab = np.empty((H, W), dtype=object)
    for (x, y) in mask:
        if 0 <= x < W and 0 <= y < H:
            lab[y, x] = "b"
    ring = outline_ring(lab)
    for y in range(H):
        for x in range(W):
            if lab[y, x] is not None:
                c = SHADE if (shade_from is not None and y >= shade_from) else WHITE
                im[y, x] = (*hexc(c), 255)
            elif ring[y, x]:
                im[y, x] = (*LINE, 255)
    return im


def put_icon(im, rows, cx, cy):
    h, w = len(rows), len(rows[0])
    x0, y0 = cx - w // 2, cy - h // 2
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != ".":
                im[y0 + j, x0 + i] = (*hexc(COL[ch]), 255)


# Büyük baloncuk: iç 17×13, sol üst (2,2) → dış çizgiyle 19×15; kuyruk ucu (4,18) = çapa. Küçük de aynı uca iner.
BIG = dict(w=17, h=13, x0=2, y0=2)
SMALL = dict(w=9, h=7, x0=2, y0=8)            # beliriş karesi (simgesiz, küçük)


def balloon_frames(name):
    if name == "zzz":
        return zzz_frames()
    small = paint(bubble_mask(SMALL["w"], SMALL["h"], SMALL["x0"], SMALL["y0"]))
    out = [small]
    for bob in (0, -1):                       # 2 kare hafif yukarı-aşağı
        im = paint(bubble_mask(BIG["w"], BIG["h"], BIG["x0"], BIG["y0"]), shade_from=BIG["y0"] + BIG["h"] - 2)
        cx = BIG["x0"] + BIG["w"] // 2
        cy = BIG["y0"] + BIG["h"] // 2 + bob
        put_icon(im, ICONS[name], cx, cy)
        out.append(im)
    return out


Z = {4: ["ZZZZ", "..Z.", ".Z..", "ZZZZ"],
     5: ["ZZZZZ", "...Z.", "..Z..", ".Z...", "ZZZZZ"],
     6: ["ZZZZZZ", "....Z.", "...Z..", "..Z...", ".Z....", "ZZZZZZ"]}


def zzz_frames():
    """Baloncuksuz: üç Z (küçük→büyük) sırayla belirip yukarı-sağa süzülür; 4 kare döngü."""
    # her harf: (boy, başlangıç x, y) — kare k'de harf i yukarı kayar ve sırayla görünür
    out = []
    for k in range(4):
        lab = np.empty((H, W), dtype=object)
        for i, (s, x, y) in enumerate(((4, 2, 14), (5, 7, 9), (6, 13, 4))):
            vis = (k - i) % 4                       # 0..3: harfin yaşı; 3 = sönmüş
            if vis == 3:
                continue
            yy = y - vis
            for j, row in enumerate(Z[s]):
                for t, ch in enumerate(row):
                    if ch == "Z" and 0 <= yy + j < H:
                        lab[yy + j, x + t] = "z"
        ring = outline_ring(lab)
        im = np.zeros((H, W, 4), np.uint8)
        for y in range(H):
            for x in range(W):
                if lab[y, x] is not None:
                    im[y, x] = (*hexc(WHITE), 255)
                elif ring[y, x]:
                    im[y, x] = (*LINE, 255)
        out.append(im)
    return out


def meta(name, n):
    if name == "zzz":
        return dict(name="balloon_zzz", kind="balloon", frame_w=W, frame_h=H, ax=AX, ay=AY, frames=n,
                    intro=[], loop=[0, 1, 2, 3], outro=[], ms={"loop": 500})
    return dict(name=f"balloon_{name}", kind="balloon", frame_w=W, frame_h=H, ax=AX, ay=AY, frames=n,
                intro=[0], loop=[1, 2], outro=[0], ms={"intro": 90, "loop": 450, "outro": 90})


def strip(frames):
    im = np.zeros((H, W * len(frames), 4), np.uint8)
    for i, f in enumerate(frames):
        im[:, i * W:(i + 1) * W] = f
    return Image.fromarray(im, "RGBA")


def preview():
    out = LOCAL / "onizleme"
    out.mkdir(parents=True, exist_ok=True)
    S = 4
    bgs = [(0xF3, 0xF0, 0xEA), (0x3A, 0x3F, 0x4A)]     # açık ve koyu masaüstü
    cols = []
    for name in NAMES:
        fr = balloon_frames(name)
        cols.append(fr)
    cw = W * S + 12
    sheet = Image.new("RGB", (cw * len(NAMES), (H * S + 12) * 2 * 1), bgs[0])
    for r, bg in enumerate(bgs):
        for c, fr in enumerate(cols):
            tile = Image.new("RGBA", (W, H), (*bg, 255))
            tile.alpha_composite(Image.fromarray(fr[1 if len(fr) == 3 else 1], "RGBA"))
            sheet.paste(Image.new("RGB", (cw, H * S + 12), bg), (c * cw, r * (H * S + 12)))
            sheet.paste(tile.resize((W * S, H * S), Image.NEAREST).convert("RGB"), (c * cw + 6, r * (H * S + 12) + 6))
    sheet.save(out / "balonlar.png")
    # GIF: her balon intro → 4× loop → outro, yan yana
    gif = []
    T = 12
    for t in range(T):
        im = Image.new("RGBA", (cw * len(NAMES), H * S + 12), (*bgs[0], 255))
        for c, (name, fr) in enumerate(zip(NAMES, cols)):
            m = meta(name, len(fr))
            seq = m["intro"] + m["loop"] * 5 + m["outro"]
            f = fr[seq[t % len(seq)]]
            im.alpha_composite(Image.fromarray(f, "RGBA").resize((W * S, H * S), Image.NEAREST), (c * cw + 6, 6))
        gif.append(im.convert("RGB"))
    gif[0].save(out / "balonlar.gif", save_all=True, append_images=gif[1:], duration=300, loop=0)
    print("yazıldı", out / "balonlar.png", out / "balonlar.gif")


def preview_scene():
    """balon-sahne.gif: gerçek kedi kareleri (app/assets) + balon, açık masaüstü, 3×."""
    out = LOCAL / "onizleme"
    S, bg = 3, (0xF3, 0xF0, 0xEA)
    scenes = [("stand_idle", "exclaim", 1), ("sit_idle", "food", 1), ("sit_idle", "drop", -1), ("loaf_idle", "heart", 1),
              ("sleep", "zzz", 1), ("stand_idle", "angry", -1), ("crouch", "question", 1), ("loaf_front", "heart", 1)]
    cw, chh = 130, 120
    cats = {}
    for n in {s_[0] for s_ in scenes}:
        m = json.loads((ASSETS / f"{n}.json").read_text())
        im = Image.open(ASSETS / f"{n}.png").convert("RGBA")
        cats[n] = (m, im)
    gif = []
    for t in range(16):
        sheet = Image.new("RGBA", (cw * 4, chh * 2), (*bg, 255))
        for k, (n, b, d) in enumerate(scenes):
            m, im = cats[n]
            fw, fh = m["frame_w"], m["frame_h"]
            i = t % len(m["frames"])
            fr = m["frames"][i]
            cat = im.crop((i * fw, 0, (i + 1) * fw, fh))
            gx, gy = (k % 4) * cw + cw // 2 - 10 * d, (k // 4) * chh + chh - 4
            if d < 0:
                cat = cat.transpose(Image.FLIP_LEFT_RIGHT)
                sheet.alpha_composite(cat, (gx - (fw - 1 - fr["ax"]), gy - fr["ay"]))
            else:
                sheet.alpha_composite(cat, (gx - fr["ax"], gy - fr["ay"]))
            hx, hy = HEAD_TOP[n]
            bf = balloon_frames(b)
            bm = meta(b, len(bf))
            seq = bm["intro"] + bm["loop"] * 6 + bm["outro"]
            bal = Image.fromarray(bf[seq[t % len(seq)]], "RGBA")
            sheet.alpha_composite(bal, (gx + hx * d - AX, gy + hy - HEAD_GAP - AY))
        gif.append(sheet.resize((sheet.width * S, sheet.height * S), Image.NEAREST).convert("RGB"))
    gif[0].save(out / "balon-sahne.gif", save_all=True, append_images=gif[1:], duration=250, loop=0)
    print("yazıldı", out / "balon-sahne.gif")


def export():
    for name in NAMES:
        fr = balloon_frames(name)
        strip(fr).save(ASSETS / f"balloon_{name}.png", optimize=True)
        (ASSETS / f"balloon_{name}.json").write_text(json.dumps(meta(name, len(fr)), indent=1) + "\n")
    man_p = ASSETS / "manifest.json"
    man = json.loads(man_p.read_text())
    man["balloons"] = {"names": [f"balloon_{n}" for n in NAMES], "head_top": HEAD_TOP, "gap": HEAD_GAP}
    man_p.write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print("dışa aktarıldı:", len(NAMES), "balon")


if __name__ == "__main__":
    {"preview": preview, "scene": preview_scene, "export": export}[sys.argv[1] if len(sys.argv) > 1 else "preview"]()
