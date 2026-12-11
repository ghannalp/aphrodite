"""Mini oyun aşama 2: hareketli kareler, ipucu simgeleri, palet sayfası, taslak dışa aktarım.

Kullanıcı geri bildirimi (2026-12-11): arka plan ve 3/4 açı onaylı; yakın plan mama/su kabı seçili kap paletini,
kum kabı seçili kum paletini (gri/bej/nane) kullanır; paket yalnız yırtılır (makas yok), yırtılma animasyonlu.

Parçalar uygulamada birleştirilir (sürükle/eğ fiziği uygulamanın): her parça kendi şeridi + JSON (pivot, ağız noktası,
yüzey yüksekliği). Dökülme akışları dikey döşenen döngülerdir (uygulama ağızdan yüzeye kadar kırpar).

Kullanım:
  python3 studio/tools/minigame_anim.py preview   # local/onizleme/mini-oyun-*.png/gif
  python3 studio/tools/minigame_anim.py export    # app/assets/minigame/ + manifest "minigame" (sözleşme eki-6)
  python3 studio/tools/minigame_anim.py draft     # aynısı local/minigame-taslak/'a (manifest değişmez)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import minigame as M  # noqa: E402
from props import (ASSETS, CLUMP, KIBBLE, LINE, LITTER_PALETTES, LOCAL, PALETTES, SAND, WATER, BAG, SBAG,  # noqa: E402
                   hash01, outline_ring, rasterize, _rot)

FPS = 10
HX = M.HX
WHITE, ACCENT, GREEN, GREY = "#FFFBF2", "#DE8C74", "#6AAE91", "#B9B1AB"


def put(canvas, x, y, col):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < canvas.shape[1] and 0 <= y < canvas.shape[0]:
        canvas[y, x] = (*HX(col), 255)


def paste(dst, src, x, y):
    """src'yi dst'ye (x, y sol üst) alfa ile yapıştırır (opak pikseller)."""
    h, w = src.shape[:2]
    for yy in range(h):
        for xx in range(w):
            if src[yy, xx, 3] and 0 <= y + yy < dst.shape[0] and 0 <= x + xx < dst.shape[1]:
                dst[y + yy, x + xx] = src[yy, xx]


def sprite(w, h, *fns):
    b = M.box(w, h)
    for f in fns:
        M.render(b, f, (0, 0, w, h))
    return b


# --------------------------------------------------------------------------- dökülme döngüleri (dikey döşenir)
LOOP_P = 48               # döngü yüksekliği: uygulama dikey döşer, ağızdan yüzeye kadar kırpar
LOOP_N = 6                # kare; her karede 8 px aşağı (48/6) → kesintisiz


def kibble_loop():
    W = 9
    rng = np.random.default_rng(7)
    ks = [(rng.uniform(1, W - 3), i * LOOP_P / 11 + rng.uniform(-1.5, 1.5), i % 3) for i in range(11)]
    frames = []
    for k in range(LOOP_N):
        c = M.box(W, LOOP_P)
        for x, y, v in ks:
            yy = int(round(y + k * LOOP_P / LOOP_N)) % LOOP_P
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                col = KIBBLE[0] if (ox, oy) == (0, 0) else (KIBBLE[3] if (ox, oy) == (1, 1) else KIBBLE[1 + (v == 2)])
                put(c, int(x) + ox, (yy + oy) % LOOP_P, col)
        frames.append(c)
    return frames


def sand_loop():
    W = 7
    rng = np.random.default_rng(9)
    gs = [(rng.uniform(1, W - 1), rng.uniform(0, LOOP_P), i) for i in range(34)]
    frames = []
    for k in range(LOOP_N):
        c = M.box(W, LOOP_P)
        for y in range(LOOP_P):                                   # ince sürekli akış (orta 3 sütun)
            for x in (2, 3, 4):
                if hash01(x, (y - k * 8) % LOOP_P, 4) < 0.55:
                    put(c, x, y, SAND[1] if x == 3 else SAND[2])
        for x, y, i in gs:
            put(c, x, (y + k * 8) % LOOP_P, SAND[2 if i % 3 else 3])
        frames.append(c)
    return frames


def water_loop():
    W = 5
    frames = []
    for k in range(LOOP_N):
        c = M.box(W, LOOP_P)
        for y in range(LOOP_P):
            ph = (y - k * 8) % 16
            put(c, 0, y, WATER[3]); put(c, 4, y, WATER[3])
            put(c, 1, y, WATER[0] if ph < 3 else WATER[2])
            put(c, 2, y, WATER[0] if ph < 7 else WATER[1])
            put(c, 3, y, WATER[2])
        frames.append(c)
    return frames


def splash(kind="water"):
    """Yüzeye çarpma döngüsü (4 kare, 19×10); pivot = alt orta (9, 8) = yüzey noktası."""
    W, H, cx, cy = 19, 10, 9, 8
    frames = []
    for k in range(4):
        c = M.box(W, H)
        rx = 3 + k * 1.2
        for x in range(W):                                        # halka (yüzeyde yayılan)
            t = (x + 0.5 - cx) / rx
            if abs(t) <= 1:
                yy = cy + 0.8 * np.sqrt(max(0, 1 - t * t))
                if kind == "water":
                    put(c, x, yy, WATER[0] if abs(t) > 0.5 else WATER[1])
                elif hash01(x, k, 3) < 0.6:
                    put(c, x, yy, SAND[3])
        for ph0, sgn, spread in ((0.0, -1, 1.0), (0.5, 1, 1.0), (0.25, 1, 1.8), (0.75, -1, 1.8)):
            t = (k / 4 + ph0) % 1.0
            x = cx + sgn * (1.5 + 4.5 * t * spread)
            y = cy - 1 - 7 * 4 * t * (1 - t) / spread
            if kind == "water":
                put(c, x, y, WATER[0]); put(c, x, y + 1, WATER[2])
            else:
                put(c, x, y, SAND[2 if spread < 1.5 else 3])
        frames.append(c)
    return frames


# --------------------------------------------------------------------------- kürek: eleme, boşaltma
SC_W, SC_H, SC_PX, SC_PY = 56, 52, 18, 30   # kürek karesi ve pivotu (kürek başının ortası)


def scoop_frames():
    out = {}
    out["empty"] = [sprite(SC_W, SC_H, M.scoop_fn(SC_PX, SC_PY, 0)[0])]
    out["clump"] = [sprite(SC_W, SC_H, M.scoop_fn(SC_PX, SC_PY, 0, True)[0])]
    sift = []
    slots = [u for u in range(-8, 9) if int(u + 8) % 3 == 1]
    for k in range(4):
        dx = (0, 1, 0, -1)[k]
        c = sprite(SC_W, SC_H, M.scoop_fn(SC_PX + dx, SC_PY, 0, True)[0])
        for i, u in enumerate(slots):                             # yarıklardan düşen kum
            for j in range(2):
                y = SC_PY + 6 + ((k * 3 + i * 5 + j * 7) % 13)
                put(c, SC_PX + u + dx * 0 + (j % 2), y, SAND[2 if (i + j) % 2 else 1])
        sift.append(c)
    out["sift"] = sift
    out["tip"] = [sprite(SC_W, SC_H, M.scoop_fn(SC_PX, SC_PY, a, a == -15)[0]) for a in (-15, -35, -55)]
    return out


def clump_sprite(r, seed, loose=False):
    w, h = int(2 * r + 4), int(1.4 * r + 5)
    cx, cy = w / 2, h / 2 - 0.5

    def f(x, y):
        dx, dy = x - cx, y - cy
        e = (dx / r) ** 2 + (dy / (r * 0.7)) ** 2
        if e <= 1 + 0.25 * (hash01(int(x), int(y), seed) - 0.5):
            return CLUMP[0] if dy < -r * 0.25 else (CLUMP[1] if e < 0.7 else CLUMP[2])
        if not loose and e <= 1.6 and dy > 0:
            return SAND[3]
        return None
    b = M.box(w, h)
    M.render(b, f, (0, 0, w, h), outline=loose)
    return b


# --------------------------------------------------------------------------- ipucu simgeleri (13×13)
def icon(fn):
    lab = rasterize(13, 13, lambda x, y: fn(x - 6.5, y - 6.5))
    ring = outline_ring(lab)
    c = M.box(13, 13)
    for y in range(13):
        for x in range(13):
            if lab[y, x] is not None:
                c[y, x] = (*HX(lab[y, x]), 255)
            elif ring[y, x]:
                c[y, x] = (*LINE, 255)
    return c


def tri(px, py, ax, ay, bx, by, cx, cy):
    d = lambda x1, y1, x2, y2, x3, y3: (x1 - x3) * (y2 - y3) - (x2 - x3) * (y1 - y3)
    d1, d2, d3 = d(px, py, ax, ay, bx, by), d(px, py, bx, by, cx, cy), d(px, py, cx, cy, ax, ay)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


def ic_drag(x, y):            # sürükle: dört yönlü ok
    if (abs(x) < 1.0 and abs(y) < 4) or (abs(y) < 1.0 and abs(x) < 4):
        return WHITE
    for s in (1, -1):
        if tri(x, y, 0, 5.4 * s, -2.6, 2.6 * s, 2.6, 2.6 * s) or tri(x, y, 5.4 * s, 0, 2.6 * s, -2.6, 2.6 * s, 2.6):
            return WHITE
    return None


def ic_tilt(x, y):            # eğ: kavisli ok (saat tersi — paket/sürahi ağzı aşağı)
    r, a = np.hypot(x, y + 1), np.degrees(np.arctan2(y + 1, x))
    if abs(r - 3.8) < 1.15 and (a < -20 or a > 150):
        return WHITE
    if tri(x, y, -6.0, 0.2, -1.4, 0.2, -3.7, 4.2):
        return WHITE
    return None


def ic_tear(x, y):            # yırt: paket köşesi, sağ üstü kesik çizgiyle ayrılıyor
    if not (-5.5 <= x <= 5.5 and -5.5 <= y <= 5.5):
        return None
    d = x - y
    if d > 5.6:
        return None                                           # kopan köşe
    if 3.4 < d <= 5.6:
        return ACCENT if int((x + y + 12) * 0.75) % 2 == 0 else None
    return WHITE


def ic_hold(x, y):            # basılı tut: halka + nokta
    r = np.hypot(x, y)
    if r < 2.0:
        return ACCENT
    if 3.6 < r < 5.2:
        return WHITE
    return None


def ic_wait(x, y):            # önce bitsin / bekle: kum saati
    if abs(y) > 5.2 or abs(x) > 4.6:
        return None
    if abs(y) > 4.0:
        return WHITE
    w = 0.6 + 3.2 * abs(y) / 4.0
    if abs(x) < w:
        inner = abs(x) < w - 1.1
        if inner and ((y > 1.2) or (-1.6 < y < -0.2 and abs(x) < 0.9) or abs(y) < 0.4 and abs(x) < 0.5):
            return KIBBLE[1]
        return None if inner else WHITE
    return None


def ic_full(x, y):            # tamam / dolu: yeşil daire içinde onay
    r = np.hypot(x, y)
    if r > 5.6:
        return None
    on = (abs((y - 1.6) - (x + 1.2)) < 1.3 and -3.4 < x < -1.2) or (abs((y - 1.6) + (x + 1.2) * 0.75) < 1.3 and -1.6 < x < 3.6)
    if on and r < 4.8:
        return WHITE
    return GREEN


def ic_bin(x, y):             # kovaya at: aşağı ok + kova
    if abs(x) < 1.0 and -6 < y < -1.5:
        return WHITE
    if tri(x, y, 0, 1.3, -2.7, -1.8, 2.7, -1.8):
        return WHITE
    if 2.6 < y < 6.2 and abs(x) < 4.2 - (y - 2.6) * 0.25:
        return GREY if y > 3.4 else "#958C86"
    return None


ICONS = {"drag": ic_drag, "tilt": ic_tilt, "tear": ic_tear, "hold": ic_hold, "wait": ic_wait,
         "full": ic_full, "bin": ic_bin}
ICON_TR = {"drag": "sürükle", "tilt": "eğ", "tear": "köşeden yırt", "hold": "basılı tut",
           "wait": "önce bitsin", "full": "doldu / tamam", "bin": "kovaya at"}


# --------------------------------------------------------------------------- paket karesi (pivot = merkez)
def bag_box(sand=False):
    return (70, 70) if sand else (62, 62)


def bag_sprite(ang, left, opened, sand=False, tear=None, fly=None):
    w, h = bag_box(sand)
    kw = dict(hw=14, hh=23, kibble=False, sid=1) if sand else {}
    col = SBAG if sand else BAG
    f, _ = M.bag_fn(w / 2, h / 2, ang, left, opened, col, tear=tear, **kw)
    fns = [f]
    if tear is not None and 0 < tear and (tear < 1 or fly is not None):
        fx, fy, sp = fly or (0, 0, 0)
        fk = dict(hw=14, hh=23) if sand else {}
        fns.append(M.flap_fn(w / 2, h / 2, ang, min(tear, 1.0), col, fly=(fx, fy), spin=sp, **fk)[0])
    return sprite(w, h, *fns)


TEAR_STEPS = [0.15, 0.3, 0.45, 0.6, 0.75, 0.9]
TEAR_FLY = [(1.5, -1.5, 0), (3.5, -2.5, -25), (6.0, -1.0, -55)]   # kopan şerit (gövde koordinatı, derece)


def tear_frames(sand=False):
    fr = [bag_sprite(0, 1.0, False, sand, tear=t) for t in TEAR_STEPS]
    fr += [bag_sprite(0, 1.0, False, sand, tear=1.0, fly=fl) for fl in TEAR_FLY]
    fr.append(bag_sprite(0, 1.0, True, sand))
    return fr


def mouth_off(ang, sand=False):
    hw, hh = (14, 23) if sand else (12, 19)
    x, y = M.to_panel(0, 0, ang, hw - 4.5, -hh + 4.5)
    return round(float(x), 1), round(float(y), 1)


# --------------------------------------------------------------------------- tanıtım GIF'leri
def backdrop():
    TW, TH = M.PW * M.SCALE + 80, M.PH * M.SCALE + 90
    return Image.fromarray((M.desktop(TW, TH) * 0.45).astype(np.uint8))


def frame_img(c, bg):
    t = bg.copy()
    im = Image.fromarray(c, "RGBA").resize((M.PW * M.SCALE, M.PH * M.SCALE), Image.NEAREST)
    t.paste(im, (40, 50), im)
    return t


def ice(c, name, x, y):
    paste(c, icon(ICONS[name]), int(x), int(y))


def stream_rows(c, loop, k, x, y0, y1):
    """Döngü karesini (x merkez) y0'dan y1'e döşeyerek basar."""
    fr = loop[k % len(loop)]
    w = fr.shape[1]
    for y in range(int(y0), int(y1)):
        row = fr[(y - int(y0)) % LOOP_P]
        for xx in range(w):
            if row[xx, 3] and 0 <= y < c.shape[0]:
                c[y, int(x) - w // 2 + xx] = row[xx]


def demo_food(bp):
    pal = PALETTES[bp]
    BX0, BY0 = 58, 58
    frames = []

    def scene(L, bag=None, extra=None):
        c = M.panel()
        M.shadow(c, BX0, 72, 28, 4)
        f, bb = M.bowl_fn(BX0, BY0, "food", L, pal=pal)
        M.render(c, f, bb)
        if bag is not None:
            spr, cx, cy = bag
            paste(c, spr, int(cx - spr.shape[1] / 2), int(cy - spr.shape[0] / 2))
        if extra:
            extra(c)
        return c

    rest = (94, 34)
    for i in range(6):
        frames.append(scene(0, (bag_sprite(0, 1, False), *rest), lambda c: ice(c, "tear", 104, 6)))
    for spr in tear_frames():
        frames.append(scene(0, (spr, *rest)))
    ANG = -135
    mx, my = mouth_off(ANG)
    target = (60 - mx, 34 - my)
    steps = list(range(0, ANG - 1, -15))
    for i, a in enumerate(steps):
        t = (i + 1) / len(steps)
        cx, cy = rest[0] + (target[0] - rest[0]) * t, rest[1] + (target[1] - rest[1]) * t
        frames.append(scene(0, (bag_sprite(a, 1.0, True), cx, cy),
                            (lambda c: ice(c, "tilt", 8, 6)) if i < 4 else None))
    kl = kibble_loop()
    N = 30
    for k in range(N):
        L = (k + 1) / N
        left = 1.0 - 0.2 * L
        surf = BY0 + 5.5 * (1 - L) - 1
        mxp, myp = target[0] + mx, target[1] + my

        def ex(c, k=k, surf=surf, mxp=mxp, myp=myp):
            stream_rows(c, kl, k, mxp, myp + 1, surf)
        frames.append(scene(L, (bag_sprite(ANG, left, True), *target), ex))
    for i, a in enumerate(reversed(steps)):
        t = (i + 1) / len(steps)
        cx, cy = target[0] + (rest[0] - target[0]) * t, target[1] + (rest[1] - target[1]) * t
        frames.append(scene(1, (bag_sprite(a, 0.8, True), cx, cy), lambda c: ice(c, "full", 52, 6)))
    for i in range(8):
        frames.append(scene(1, (bag_sprite(0, 0.8, True), *rest), lambda c: ice(c, "full", 52, 6)))
    return frames


def demo_water(bp):
    pal = PALETTES[bp]
    BX0, BY0 = 54, 58
    frames = []
    wl, sp = water_loop(), splash("water")

    def scene(L, ang, jx, jy, k, pour=False, icn=None):
        c = M.panel()
        M.shadow(c, BX0, 72, 28, 4)
        f, bb = M.bowl_fn(BX0, BY0, "water", L, pal=pal, frame=(k // 3) % 2)
        M.render(c, f, bb)
        f, bb = M.jug_fn(jx, jy, ang, 0.6)
        M.render(c, f, bb)
        if pour:
            sx, sy = M.jug_spout(jx, jy, ang)
            surf = BY0 + 5.5 * (1 - L) - 0.5
            stream_rows(c, wl, k, sx, sy + 1, surf)
            paste(c, sp[k % 4], int(sx) - 9, int(surf) - 8)
        if icn:
            ice(c, *icn)
        return c

    rest = (94, 36)
    ANG = -75
    so = M.to_panel(0, 0, ANG, -9.0, -16.0)
    target = (56 - so[0], 32 - so[1])
    for i in range(5):
        frames.append(scene(0, 0, *rest, i, icn=("drag", 104, 6)))
    steps = list(range(0, ANG - 1, -15))
    for i, a in enumerate(steps):
        t = (i + 1) / len(steps)
        frames.append(scene(0, a, rest[0] + (target[0] - rest[0]) * t, rest[1] + (target[1] - rest[1]) * t, i,
                            icn=("tilt", 8, 6)))
    N = 28
    for k in range(N):
        L = M.FULL_WATER * (k + 1) / N
        frames.append(scene(L, ANG, *target, k, pour=True, icn=("hold", 8, 6) if k < 8 else None))
    for i, a in enumerate(reversed(steps)):
        t = (i + 1) / len(steps)
        frames.append(scene(M.FULL_WATER, a, target[0] + (rest[0] - target[0]) * t,
                            target[1] + (rest[1] - target[1]) * t, i, icn=("full", 48, 6)))
    for i in range(8):
        frames.append(scene(M.FULL_WATER, 0, *rest, i, icn=("full", 48, 6)))
    return frames


def demo_litter(lp):
    pal = LITTER_PALETTES[lp]
    TX, TY = 46, 56
    sc = scoop_frames()
    clumps = [(-22, 2, 4.2), (14, -1, 4.0), (28, 6, 3.3)]
    loose = clump_sprite(4.0, 1, loose=True)
    frames = []

    def scene(lift, sc_spr, sx, sy, bin_open=False, extra=None, icn=None):
        c = M.panel()
        M.shadow(c, TX, 81, 44, 4)
        f, bb = M.tray_fn(TX, TY, 0.8, clumps, pal=pal, lift=1 if lift else None)
        M.render(c, f, bb)
        M.shadow(c, 106, 79, 10, 2.5)
        f, bb = M.bin_fn(106, 62, bin_open)
        M.render(c, f, bb)
        if extra:
            extra(c)
        if sc_spr is not None:
            paste(c, sc_spr, int(sx - SC_PX), int(sy - SC_PY))
        if icn:
            ice(c, *icn)
        return c

    cl = (TX + 14, TY - 1)
    path_in = [(70, 30), (66, 40), (62, 48), cl]
    for i in range(4):
        frames.append(scene(False, sc["empty"][0], 70, 30, icn=("drag", 4, 6)))
    for p in path_in:
        frames.append(scene(False, sc["empty"][0], *p))
    frames.append(scene(True, sc["clump"][0], *cl))
    up = (cl[0], 34)
    for t in (0.5, 1.0):
        frames.append(scene(True, sc["clump"][0], cl[0], cl[1] + (up[1] - cl[1]) * t))
    for k in range(8):
        frames.append(scene(True, sc["sift"][k % 4], *up, icn=("hold", 4, 6)))
    over = (98, 40)
    for t in (0.33, 0.66, 1.0):
        frames.append(scene(True, sc["clump"][0], up[0] + (over[0] - up[0]) * t, up[1] + (over[1] - up[1]) * t,
                            bin_open=t > 0.6, icn=("bin", 4, 6)))
    for i, spr in enumerate(sc["tip"]):
        def ex(c, i=i):
            if i >= 1:
                paste(c, loose, 100 - 5, int(44 + i * 3))
        frames.append(scene(True, spr, *over, bin_open=True, extra=ex))
    frames.append(scene(True, sc["tip"][2], *over, bin_open=True))
    for i in range(3):
        frames.append(scene(True, sc["empty"][0], over[0] - 10 * i, over[1] - 4 * i, bin_open=i == 0))
    for i in range(8):
        frames.append(scene(True, sc["empty"][0], 78, 32, icn=("full", 54, 6)))
    return frames


def save_gif(frames, path):
    bg = backdrop()
    ims = [frame_img(c, bg) for c in frames]
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=1000 // FPS, loop=0, disposal=2)
    print("yazıldı", path, len(ims), "kare")


# --------------------------------------------------------------------------- sayfalar
def label(d, xy, s, col=(60, 50, 54), sz=13):
    d.text(xy, s, fill=col, font=M.font(sz))


def sheet_palettes(path):
    """Her kap paletinde yakın plan mama + su kabı (yarım), her kum paletinde kum kabı. 3×."""
    S = 3
    cells = []
    for pk, pv in PALETTES.items():
        b = M.box(62, 34)
        paste(b, sprite(62, 34, M.bowl_fn(31, 12, "food", 0.55, pal=pv)[0]), 0, 0)
        w = sprite(62, 34, M.bowl_fn(31, 12, "water", 0.55, pal=pv)[0])
        cells.append((f"{pv['name']}", [b, w]))
    trays = [(LITTER_PALETTES[lp]["name"], sprite(96, 34, M.tray_fn(48, 16, 0.8, M.CLUMPS[:3], pal=LITTER_PALETTES[lp])[0]))
             for lp in LITTER_PALETTES]
    cw = 62 * S + 16
    W = cw * len(cells) + 16
    H = 2 * 34 * S + 40 + 34 * S + 40 + 16
    img = Image.new("RGB", (W, H), tuple(HX(M.FLOOR[0])))
    d = ImageDraw.Draw(img)
    for i, (name, ims) in enumerate(cells):
        x = 12 + i * cw
        label(d, (x, 6), name)
        for j, b in enumerate(ims):
            im = Image.fromarray(b, "RGBA").resize((62 * S, 34 * S), Image.NEAREST)
            img.paste(im, (x, 26 + j * 34 * S), im)
    y = 26 + 2 * 34 * S + 14
    for i, (name, b) in enumerate(trays):
        x = 12 + i * (96 * S + 24)
        label(d, (x, y), "kum kabı · " + name)
        im = Image.fromarray(b, "RGBA").resize((96 * S, 34 * S), Image.NEAREST)
        img.paste(im, (x, y + 20), im)
    img.save(path)
    print("yazıldı", path, img.size)


def sheet_parts(path):
    """Yırtılma kareleri, döngüler, sıçrama, kürek kareleri, topaklar, ipuçları. 3×."""
    S = 3
    rows = [("yırtılma (mama paketi)", tear_frames()),
            ("yırtılma (kum torbası)", tear_frames(sand=True)),
            ("mama akışı (döngü 6)", kibble_loop()), ("kum akışı (döngü 6)", sand_loop()),
            ("su akışı (döngü 6)", water_loop()), ("su sıçrama (4)", splash("water")),
            ("kum serpinti (4)", splash("sand"))]
    sc = scoop_frames()
    rows.append(("kürek: boş, topaklı, eleme ×4, boşaltma ×3",
                 sc["empty"] + sc["clump"] + sc["sift"] + sc["tip"]))
    rows.append(("topaklar (kumda / gevşek)",
                 [clump_sprite(r, i, lo) for i, r in enumerate((4.2, 3.6, 3.3)) for lo in (False, True)]))
    rows.append(("ipuçları: " + ", ".join(ICON_TR.values()), [icon(f) for f in ICONS.values()]))
    # akış döngülerini tek satırda topla
    merged = [rows[0], rows[1], ("akışlar: mama, kum, su (her biri 6 kare)", rows[2][1] + rows[3][1] + rows[4][1]),
              ("sıçrama: su ×4, kum ×4", rows[5][1] + rows[6][1]), rows[7], rows[8]]
    icons = rows[9]
    rh = [max(b.shape[0] for b in r) * S + 30 for _, r in merged] + [13 * 5 + 30]
    W = max(sum(b.shape[1] * S + 8 for b in r) for _, r in merged) + 24
    img = Image.new("RGB", (W, sum(rh) + 8), (246, 242, 236))
    d = ImageDraw.Draw(img)
    y = 6
    for (name, r), h in zip(merged, rh):
        label(d, (12, y), name)
        x = 12
        for b in r:
            im = Image.fromarray(b, "RGBA").resize((b.shape[1] * S, b.shape[0] * S), Image.NEAREST)
            img.paste(im, (x, y + 20), im)
            x += b.shape[1] * S + 8
        y += h
    # ipuçları koyu zeminde (sahnede karartılmış masaüstü üstünde değil, panel içinde görünür; ikisinde de okunsun)
    label(d, (12, y), icons[0])
    x = 12
    for b in icons[1]:
        bgim = Image.new("RGB", (13 * 5, 13 * 5), tuple(HX(M.WALL[0])))
        im = Image.fromarray(b, "RGBA").resize((13 * 5, 13 * 5), Image.NEAREST)
        bgim.paste(im, (0, 0), im)
        img.paste(bgim, (x, y + 20))
        x += 13 * 5 + 10
    img.save(path)
    print("yazıldı", path, img.size)


def preview():
    out = LOCAL / "onizleme"
    out.mkdir(parents=True, exist_ok=True)
    sheet_palettes(out / "mini-oyun-paletler.png")
    sheet_parts(out / "mini-oyun-kareler.png")
    save_gif(demo_food("pastel"), out / "mini-oyun-mama.gif")
    save_gif(demo_water("mercan"), out / "mini-oyun-su.gif")
    save_gif(demo_litter("bej"), out / "mini-oyun-kum.gif")


# --------------------------------------------------------------------------- taslak dışa aktarım (öneri biçimi)
def strip(frames):
    h = max(f.shape[0] for f in frames)
    w = max(f.shape[1] for f in frames)
    s = np.zeros((h, w * len(frames), 4), np.uint8)
    for i, f in enumerate(frames):                      # küçük kareler hücrenin ortasına
        oy, ox = (h - f.shape[0]) // 2, (w - f.shape[1]) // 2
        s[oy:oy + f.shape[0], i * w + ox:i * w + ox + f.shape[1]] = f
    return Image.fromarray(s, "RGBA"), w, h


def export(out=None):
    """Onaylı biçim (sözleşme eki-6): her parça mg_<ad>[_<palet>].png yatay şerit + mg_<ad>.json (kare boyu, pivot,
    kare anahtarları, çapa noktaları) → app/assets/minigame/ + manifest "minigame" bloğu. out verilirse yalnız oraya."""
    to_app = out is None
    out = Path(out) if out else ASSETS / "minigame"
    out.mkdir(parents=True, exist_ok=True)
    metas = {}

    def save(name, frames, meta, suffix=""):
        im, w, h = strip(frames)
        im.save(out / f"mg_{name}{suffix}.png", optimize=True)
        meta = {"name": f"mg_{name}", "kind": "minigame", "frame_w": w, "frame_h": h, "frames": len(frames), **meta}
        if meta.get("pivot") == "frame center":
            meta["pivot"] = [w // 2, h // 2]
        if name not in metas:
            metas[name] = meta
            (out / f"mg_{name}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")

    p = M.panel()
    save("panel", [p], {"pivot": [0, 0], "scale": M.SCALE, "close_box": [M.PW - 11, 3, 7, 7]})
    FL = [round(i / 10, 2) for i in range(11)]
    WL = [round(M.FULL_WATER * i / 9, 3) for i in range(10)]
    for pk, pv in PALETTES.items():
        save("bowl_food", [sprite(62, 36, M.bowl_fn(31, 12, "food", L, pal=pv)[0]) for L in FL],
             {"pivot": [31, 12], "palettes": list(PALETTES), "levels": FL,
              "surface_y": [round(12 + 5.5 * (1 - L), 1) for L in FL], "note": "pivot = ağız elipsinin merkezi"}, f"_{pk}")
        save("bowl_water", [sprite(62, 36, M.bowl_fn(31, 12, "water", L, pal=pv, frame=fr)[0]) for L in WL for fr in (0, 1)],
             {"pivot": [31, 12], "palettes": list(PALETTES), "levels": WL, "shimmer_frames": 2,
              "order": "level-major (L0f0, L0f1, L1f0, ...)", "full_level": M.FULL_WATER,
              "surface_y": [round(12 + 5.5 * (1 - L), 1) for L in WL]}, f"_{pk}")
    TL = [0.2, 0.4, 0.6, 0.8, 1.0]
    for lp, lv in LITTER_PALETTES.items():
        save("tray", [sprite(96, 34, M.tray_fn(48, 16, L, [], pal=lv)[0]) for L in TL],
             {"pivot": [48, 16], "palettes": list(LITTER_PALETTES), "levels": TL,
              "clump_area": {"x": [-36, 36], "y": [-6, 8], "note": "topak merkezleri pivot'a göre"}}, f"_{lp}")
    save("clump", [clump_sprite(r, i, lo) for i, r in enumerate((4.2, 3.6, 3.3)) for lo in (False, True)],
         {"pivot": "frame center", "order": "variant-major (v0 in_sand, v0 loose, v1 ...)", "variants": 3})
    ANG = list(range(0, -151, -15))
    for kind, sand, lefts in (("food_bag", False, [1.0, 0.8, 0.6, 0.4, 0.2, 0.0]),
                              ("litter_bag", True, [1.0, 0.75, 0.5, 0.25, 0.0])):
        w, h = bag_box(sand)
        fr = [bag_sprite(0, 1.0, False, sand)] + tear_frames(sand)
        fr += [bag_sprite(a, l, True, sand) for l in lefts for a in ANG]
        save(kind, fr, {"pivot": [w // 2, h // 2], "closed": 0, "tear": [1, len(TEAR_STEPS) + len(TEAR_FLY) + 1],
                        "tear_fps": 12, "opened_start": len(TEAR_STEPS) + len(TEAR_FLY) + 2,
                        "angles": ANG, "lefts": lefts, "order": "left-major, angle-minor",
                        "mouth": [mouth_off(a, sand) for a in ANG],
                        "uses_per_bag": 5 if not sand else 4})
    JA = list(range(0, -91, -15))
    save("jug", [sprite(44, 44, M.jug_fn(22, 22, a, 0.6)[0]) for a in JA],
         {"pivot": [22, 22], "angles": JA,
          "spout": [[round(float(v), 1) for v in M.to_panel(0, 0, a, -9.0, -16.0)] for a in JA]})
    for nm, fr in (("pour_kibble", kibble_loop()), ("pour_sand", sand_loop()), ("pour_water", water_loop())):
        save(nm, fr, {"tile_y": LOOP_P, "fps": FPS, "note": "dikey döşe, ağızdan yüzeye kırp; x ortası = ağız"})
    for nm, fr in (("splash_water", splash("water")), ("splash_sand", splash("sand"))):
        save(nm, fr, {"pivot": [9, 8], "fps": FPS, "loop": True})
    sc = scoop_frames()
    save("scoop", sc["empty"] + sc["clump"] + sc["sift"] + sc["tip"],
         {"pivot": [SC_PX, SC_PY], "empty": 0, "clump": 1, "sift": [2, 5], "tip": [6, 8], "tip_angles": [-15, -35, -55]})
    save("bin", [sprite(30, 44, M.bin_fn(15, 24, o)[0]) for o in (False, True)],
         {"pivot": [15, 24], "closed": 0, "open": 1, "mouth": [0, -8]})
    save("hint", [icon(f) for f in ICONS.values()], {"names": list(ICONS), "size": 13})
    print("dışa aktarıldı:", out, len(list(out.glob("*.png"))), "png")
    if to_app:
        man_p = ASSETS / "manifest.json"
        man = json.loads(man_p.read_text())
        man["minigame"] = {"dir": "minigame", "panel": [M.PW, M.PH], "scale": M.SCALE, "fps": FPS,
                           "names": sorted(metas),
                           "palette_parts": {"bowl_food": "props.palettes", "bowl_water": "props.palettes",
                                             "tray": "props.litter.palettes"},
                           "hooded_uses": "tray"}
        man_p.write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "draft":
        export(LOCAL / "minigame-taslak")
    elif cmd == "export":
        export()
    else:
        preview()
