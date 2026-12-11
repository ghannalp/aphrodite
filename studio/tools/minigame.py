"""Mini oyun yakın plan çizimleri (Adım 9, mama/su/kum mini oyunları) — ÖNERİ aşaması.

Yakın plan ekranın ortasında, arka plan karartılmış, ~360×260 pencerede açılır (docs/fikirler/mini-oyunlar.md):
çizimler 120×86 doğal piksel, ekrana 3× büyütülür. Bakış açısı masaüstündeki kaplardan daha yukarıdan (3/4)
ki kabın içindeki seviye görünsün. Renkler props.py ile aynı (kap paleti, mama/su/kum tonları, sıcak dış çizgi).

Kullanım:
  python3 studio/tools/minigame.py preview   # studio/local/onizleme/mini-oyun-sahneler.png, mini-oyun-parcalar.png
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from props import (CLUMP, KIBBLE, LINE, LITTER_PALETTES, LOCAL, PALETTES, SAND, WATER, BAG, JUG, SBAG, LABEL, hash01,  # noqa: E402
                   outline_ring, rasterize, _rot)

PW, PH = 120, 86          # yakın plan paneli (doğal piksel); ekranda 3×
SCALE = 3
PAL = PALETTES["mercan"]
LPAL = LITTER_PALETTES["gri"]
BIN = ["#ECE7E3", "#D6CFCA", "#B9B1AB", "#958C86", "#6E6661"]
METAL = ["#F4F4F2", "#D9DBDC", "#B3B7BA", "#8A8F93"]
SCOOP = ["#BFE3D2", "#93CDB3", "#6AAE91", "#4D8A70"]
WALL = ["#F6EEE2", "#EBDFCD", "#DCCDB6"]
FLOOR = ["#D9B994", "#CDAA83", "#BE9A73", "#A7835E"]
HX = lambda h: (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


# --------------------------------------------------------------------------- çizim altyapısı
def render(canvas, fn, bbox, outline=True):
    """fn(x, y) -> '#rrggbb' | None (panel koordinatı). bbox içinde örnekler, dış çizgiyle canvas'a basar."""
    x0, y0, x1, y1 = (int(v) for v in bbox)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, canvas.shape[1]), min(y1, canvas.shape[0])
    lab = rasterize(x1 - x0, y1 - y0, lambda x, y: fn(x + x0, y + y0))
    ring = outline_ring(lab) if outline else None
    for y in range(y1 - y0):
        for x in range(x1 - x0):
            if lab[y, x] is not None:
                canvas[y + y0, x + x0] = (*HX(lab[y, x]), 255)
            elif outline and ring[y, x]:
                canvas[y + y0, x + x0] = (*LINE, 255)


def to_panel(cx, cy, ang, u, v):
    """_rot'un tersi: gövde koordinatından (u, v) panel koordinatına."""
    a = np.radians(ang); c, s_ = np.cos(a), np.sin(a)
    return cx + u * c - v * s_, cy + u * s_ + v * c


def gravity_cut(cx, cy, ang, inside, frac, box):
    """İçerik yerçekimiyle en alta toplanır: iç bölgenin (inside(u, v)) dünya y'sine göre en alttaki `frac`
    kısmının üst sınırı (panel y). box = (u0, v0, u1, v1) gövde koordinatında tarama alanı."""
    ys = []
    u0, v0, u1, v1 = box
    for u in np.arange(u0, u1, 0.5):
        for v in np.arange(v0, v1, 0.5):
            if inside(u, v):
                ys.append(to_panel(cx, cy, ang, u, v)[1])
    if not ys or frac <= 0:
        return 1e9
    ys.sort()
    return ys[max(0, int(len(ys) * (1 - min(frac, 1.0))) - 1)] if frac < 1 else -1e9


def kib(x, y, s=0):
    """Mama taneleri: 2×2 hücreli doku (tek tek tane görünsün)."""
    r = hash01(int(x) // 2, int(y) // 2, 5 + s)
    q = hash01(int(x), int(y), 11 + s)
    c = KIBBLE[1] if r < 0.5 else (KIBBLE[0] if r < 0.72 else KIBBLE[2])
    if (int(x) % 2 == 1 and int(y) % 2 == 1) and q < 0.6:
        c = KIBBLE[2] if c != KIBBLE[2] else KIBBLE[3]
    return c


def sand(x, y, s=0):
    r = hash01(int(x), int(y), 21 + s)
    return SAND[1] if r < 0.55 else (SAND[0] if r < 0.75 else SAND[2])


# --------------------------------------------------------------------------- yakın plan kap (3/4)
RA, RB = 28.0, 9.0        # ağız dış elipsi
IA, IB = 24.5, 7.0        # iç elips
DEPTH = 15.0              # gövde yüksekliği (ağızdan dibe)
FULL_WATER = 0.85         # su dolu çizgisi


def bowl_fn(cx, cy, kind, L, pal=PAL, frame=0):
    P = pal[kind]

    def surf(L):
        k = 0.74 + 0.26 * L
        return cy + 5.5 * (1 - L), IA * k, IB * k

    def f(x, y):
        dx, dy = x - cx, y - cy
        e_in = (dx / IA) ** 2 + (dy / IB) ** 2
        e_out = (dx / RA) ** 2 + (dy / RB) ** 2
        u = dx / RA
        if kind == "food" and L >= 0.999 and dy < 0:            # dolu mama tümseği (ağzın üstüne taşar)
            mb = 4.6 - (1.0 if hash01(int(x) // 3, 0, 9) < 0.4 else 0.0)
            if (dx / 22.5) ** 2 + (dy / mb) ** 2 <= 1 and e_in <= 1.9:
                return kib(x, y)
        if e_in <= 1:
            if dy < 0 and e_in > 0.82:
                return P[4] if u > 0.2 else P[3]               # iç kenar gölgesi
            sy, sa, sb = surf(L)
            in_surf = ((dx / sa) ** 2 + ((y - sy) / sb) ** 2) <= 1
            if L > 0.02 and (in_surf or y > sy):
                if kind == "food":
                    return kib(x, y)
                # su: yüzey + parıltı
                ey = (y - sy) / sb
                c = WATER[2] if ey < -0.35 else WATER[1]
                if u > 0.42:
                    c = WATER[3] if c == WATER[2] else WATER[2]
                gx = -0.3 + 0.08 * frame
                if abs(dx / sa - gx) < 0.12 and abs(ey + 0.05) < 0.2:
                    c = WATER[0]
                if abs(dx / sa - gx - 0.3) < 0.05 and abs(ey + 0.05) < 0.2:
                    c = WATER[0]
                return c
            # boş kısım: dip (alt) ve arka iç duvar
            if L <= 0.02:
                by, ba, bb = surf(0)
                if ((dx / ba) ** 2 + ((y - by) / bb) ** 2) <= 1 and y > by - bb * 0.2:
                    return P[2]
            if kind == "water":                                # dolu çizgisi (arka duvarda kısa açık çizgi)
                fy, fa, fb = surf(FULL_WATER)
                if abs(y - (fy - fb * np.sqrt(max(0.0, 1 - (dx / fa) ** 2))) ) < 0.55 and abs(dx) < 15:
                    return P[0]
            return P[3] if u < 0.35 else P[4]
        if e_out <= 1:                                         # ağız kenarı
            return P[0] if (dy < 0 and u < 0.5) or (dy >= 0 and u < -0.15) else P[1]
        if dy >= 0:                                            # gövde
            t = min(dy / DEPTH, 1.0)
            hw = RA - 4.5 * t ** 1.3
            if dy <= DEPTH and abs(dx) <= hw:
                if dy > DEPTH - 3.5 and abs(dx) > hw - (3.5 - (DEPTH - dy)) * 1.1:
                    return None
                band = dy < (RB * np.sqrt(max(0.0, 1 - u * u))) + 2.4
                if u < -0.62:
                    c = 1
                elif u < -0.25:
                    c = 0
                elif u < 0.45:
                    c = 1
                elif u < 0.78:
                    c = 2
                else:
                    c = 3
                c = c + (0 if band else 1)
                if -0.52 < u < -0.4 and not band and dy < DEPTH - 3:
                    c = 0                                       # parlama
                return P[min(c, 4)]
        return None
    return f, (cx - RA - 2, cy - RB - 7, cx + RA + 2, cy + DEPTH + 2)


# --------------------------------------------------------------------------- poşet / torba (dik, dönebilir)
def bag_fn(cx, cy, ang, left, opened, colors, hw=12.0, hh=19.0, kibble=True, sid=0, tear=None):
    """left: kalan (0..1, penceredeki seviye). opened: sağ üst köşe yırtık. ang: derece (saat tersi).
    tear: 0..1 yırtılma ilerlemesi (çentikten kesik çizgi boyunca; None = opened'a göre). Yırtılan şerit
    ayrı çizilir (flap_fn)."""
    B = colors
    if tear is not None and tear >= 1:
        opened = True
    win = lambda u, v: 3.5 <= u <= 7.5 and -5 <= v <= 12
    cut = gravity_cut(cx, cy, ang, win, left, (3.5, -5, 7.6, 12.1))

    def f(x, y):
        u, v = _rot(x - cx, y - cy, ang)
        if not (-hw <= u <= hw and -hh <= v <= hh):
            return None
        if v > hh - 3 and abs(u) > hw - 3 and (abs(u) - (hw - 3)) ** 2 + (v - (hh - 3)) ** 2 > 9:
            return None
        d = (hw - u) + (v + hh)                       # sağ üst köşeye uzaklık (çapraz)
        jag = 0.9 if (int((u - v) * 0.9) % 2) else 0.0
        if tear is not None and 0 < tear < 1 and d < 10.0 + jag and (hw - u) < TEAR_LEN * tear:
            if d < 8.5 + jag:
                return None                                # yırtılan kısım şeritle birlikte kalktı
            return "#5A4A3E"
        if opened:
            if d < 8.5 + jag:
                return None
            if d < 10.0 + jag:
                return "#5A4A3E"                          # yırtık ağız: içi koyu
        if v < -hh + 3.2 and not (opened and d < 12):    # kıvrık ağız
            if v < -hh + 1.0 and int((u + hw) * 1.1) % 2:
                return None
            return B[2] if int(u + hw) % 2 else B[1]
        if not opened:
            if abs(d - 9.2) < 0.5 and int(u - v) % 3 != 0 and v < -hh + 9:
                return B[3]                                # "buradan yırt" kesik çizgisi
            if u > hw - 1.6 and abs(v - (-hh + 8.0)) < 1.2:
                return None                                # yırtma çentiği
        if 2.5 <= u <= 8.5 and -6 <= v <= 13:              # kalan miktar penceresi
            if u < 3.5 or u > 7.5 or v < -5 or v > 12:
                return B[3]
            if y >= cut:
                return kib(u + 40, v + 40, sid) if kibble else sand(u + 40, v + 40, sid)
            return "#E9EEF0"
        if (u + 3.5) ** 2 / 25 + (v + 1) ** 2 / 36 <= 1:   # etiket
            if kibble:
                if (u + 3.5) ** 2 + (v + 1.5) ** 2 <= 4.2:
                    return KIBBLE[2]
                if abs(v - 3.2) < 0.6 and abs(u + 3.5) < 3:
                    return KIBBLE[2]
            else:
                for px, py, r in ((-3.5, 1.4, 1.9), (-5.6, -1.6, 0.9), (-4.3, -3.0, 0.9), (-2.7, -3.0, 0.9), (-1.4, -1.6, 0.9)):
                    if (u - px) ** 2 + (v - py) ** 2 <= r * r:
                        return SBAG[3]
            return LABEL[0]
        if u < -hw + 2.4:
            return B[0]
        if u > hw - 2.6:
            return B[3]
        return B[1]
    r = max(hw, hh) + 2
    return f, (cx - r, cy - r, cx + r, cy + r)


TEAR_LEN = 9.2            # kesik çizginin boyu (çentikten ağız kenarına)


def flap_fn(cx, cy, ang, tear, colors, hw=12.0, hh=19.0, fly=(0.0, 0.0), spin=0.0):
    """Yırtılan köşe şeridi: yırtılan kısım (çentikten tear kadarı) dışarı-yukarı kıvrılır; tear=1'de kopar.
    fly (gövde koordinatı) + spin (derece): kopan şeridin uçuşu."""
    B = colors
    k = 0.75
    n = (0.7071, -0.7071)                                   # dış normal (sağ üst)

    def g(u):
        return max(0.0, TEAR_LEN * tear - (hw - u))

    def f(x, y):
        u, v = _rot(x - cx, y - cy, ang)
        u, v = u - fly[0], v - fly[1]
        if spin:
            pu, pv = hw - 4, -hh + 4
            u, v = _rot(u - pu, v - pv, spin)
            u, v = u + pu, v + pv
        qu, qv = u, v
        for _ in range(5):
            gg = k * g(qu)
            qu, qv = u - n[0] * gg, v - n[1] * gg
        if not (-hw <= qu <= hw and -hh <= qv <= hh):
            return None
        d = (hw - qu) + (qv + hh)
        jag = 0.9 if (int((qu - qv) * 0.9) % 2) else 0.0
        if d >= 8.5 + jag or (hw - qu) >= TEAR_LEN * tear:
            return None
        if qv < -hh + 3.2:
            return B[2] if int(qu + hw) % 2 else B[1]
        return B[2] if d > 6.5 + jag else B[0]          # yırtık kenar biraz koyu
    r = max(hw, hh) + 12
    return f, (cx - r, cy - r, cx + r, cy + r)


# --------------------------------------------------------------------------- sürahi
def jug_fn(cx, cy, ang, level):
    inner = lambda u, v: -8 <= u <= 7 and -10 <= v <= 15
    cut = gravity_cut(cx, cy, ang, inner, level, (-8, -10, 7.1, 15.1))

    def f(x, y):
        u, v = _rot(x - cx, y - cy, ang)
        body = -10 <= u <= 10 and -12 <= v <= 17
        if body:
            if v > 14 and abs(u) > 7 and (abs(u) - 7) ** 2 + (v - 14) ** 2 > 9:
                return None
            if v < -9 and abs(u) > 7 and (abs(u) - 7) ** 2 + (v + 9) ** 2 > 9:
                return None
            # içindeki su (plastikten görünür; dünya y'sine göre değil, gövdeye göre basit)
            if inner(u, v) and y >= cut:
                if y < cut + 1:
                    return WATER[0]
                return WATER[2] if u > 3 else WATER[1]
            if u < -7:
                return JUG[0]
            if u > 7.5:
                return JUG[2]
            return JUG[1] if not (-6 < u < -4.5 and -6 < v < 10) else JUG[0]
        if -4 <= u <= 4 and -17 <= v < -12:              # boyun
            return "#7FB7CF" if v < -15.5 and u > -2 else JUG[1]
        if -9 <= u < -4 and -17 <= v <= -14 + (u + 4) * 0.6:   # döküm ağzı (sol üst)
            return JUG[1]
        if 10 < u <= 15 and -8 <= v <= 8:                # sap
            if 10 < u <= 12.5 and -5 <= v <= 5:
                return None
            return JUG[2]
        return None
    return f, (cx - 22, cy - 22, cx + 22, cy + 22)


def jug_spout(cx, cy, ang):
    """Döküm ağzının panel koordinatı (dökülme çizgisinin başı)."""
    return to_panel(cx, cy, ang, -9.0, -16.0)


# --------------------------------------------------------------------------- kum kabı (yakın, 3/4)
def tray_fn(cx, cy, level, clumps, pal=LPAL, lift=None):
    """pal: LITTER_PALETTES girdisi (seçili kum kabı rengi: gri/bej/nane)."""
    P = pal["box"]
    hwx, hwy, R = 44.0, 15.0, 9.0                    # üst kenar dikdörtgeni (yarı genişlik/yükseklik)

    def inrr(dx, dy, ax, ay, r):
        qx, qy = abs(dx) - (ax - r), abs(dy) - (ay - r)
        if qx <= 0 or qy <= 0:
            return abs(dx) <= ax and abs(dy) <= ay
        return qx * qx + qy * qy <= r * r

    def f(x, y):
        dx, dy = x - cx, y - cy
        if inrr(dx, dy, hwx - 4, hwy - 3.5, R - 3):        # içi
            top = -(hwy - 3.5) + 1 + (1 - level) * 5.0
            if dy < top:
                return P[3] if dy < top - 1.5 else P[4]   # arka iç duvar
            for i, (px, py, r) in enumerate(clumps):
                if lift is not None and i == lift:
                    continue
                e = ((dx - px) / r) ** 2 + ((dy - py) / (r * 0.7)) ** 2
                if e <= 1 + 0.25 * (hash01(int(x), int(y), i) - 0.5):
                    return CLUMP[0] if dy - py < -r * 0.25 else (CLUMP[1] if e < 0.7 else CLUMP[2])
                if e <= 1.6 and dy > py:
                    return SAND[3]                         # topağın gölgesi
            return sand(x, y)
        if inrr(dx, dy, hwx, hwy, R):                      # üst kenar
            return P[0] if dy < 0 or dx < -10 else P[1]
        if dy >= 0 and abs(dx) <= hwx - 0.5 * min(dy, 12) / 12 * 2:
            if dy <= hwy + 11:                             # ön duvar
                if dy > hwy + 8 and abs(dx) > hwx - 4:
                    return None
                u = dx / hwx
                return P[1] if u < -0.5 else (P[2] if u < 0.6 else P[3])
        return None
    return f, (cx - hwx - 2, cy - hwy - 2, cx + hwx + 2, cy + hwy + 14)


def scoop_fn(cx, cy, ang, clump=False):
    def f(x, y):
        u, v = _rot(x - cx, y - cy, ang)
        if -9 <= u <= 9 and -7 <= v <= 6:                 # kürek başı (üstten, ızgaralı)
            if abs(u) > 7.5 and abs(v) > 5.5:
                return None
            if clump and (u / 5.5) ** 2 + ((v + 0.5) / 3.6) ** 2 <= 1:
                return CLUMP[0] if v < -1 else CLUMP[1]
            if abs(u) <= 7.5 and -5.5 <= v <= 4.5 and int(u + 8) % 3 == 1 and abs(v + 0.5) < 3.8:
                return SCOOP[3]                            # yarıklar
            return SCOOP[1] if u < 4 else SCOOP[2]
        if 9 < u <= 26 and -1.6 + (u - 9) * 0.12 <= v <= 1.6 + (u - 9) * 0.12:   # sap
            return SCOOP[0] if v < (u - 9) * 0.12 - 0.2 else SCOOP[2]
        return None
    return f, (cx - 30, cy - 30, cx + 30, cy + 30)


def bin_fn(cx, cy, opened):
    def f(x, y):
        dx, dy = x - cx, y - cy
        hw = 9.0 + dy * 0.08
        if -8 <= dy <= 16 and abs(dx) <= hw:              # gövde
            if dy > 13 and abs(dx) > hw - 2.5 and (abs(dx) - (hw - 2.5)) ** 2 + (dy - 13) ** 2 > 6.25:
                return None
            u = dx / hw
            return BIN[0] if u < -0.6 else (BIN[1] if u < 0.4 else BIN[2])
        if 16 < dy <= 18 and -5 <= dx <= 3:                # pedal
            return METAL[2]
        if opened:
            if (dx / 9.5) ** 2 + ((dy + 8) / 2.6) ** 2 <= 1:   # açık ağız
                return "#4A4044"
            if -9.5 <= dx <= 9.5 and -19 <= dy <= -10 + 0 * dx and (dx / 9.5) ** 2 + ((dy + 15) / 5) ** 2 <= 1:
                return BIN[1] if dx < 2 else BIN[2]        # kalkık kapak (arkada)
        else:
            if (dx / 10) ** 2 + ((dy + 8.5) / 3.0) ** 2 <= 1:   # kapak
                return BIN[0] if dx < -2 else BIN[1]
        return None
    return f, (cx - 13, cy - 22, cx + 13, cy + 20)


def particles(canvas, pts, kind):
    for i, (x, y) in enumerate(pts):
        x, y = int(round(x)), int(round(y))
        if kind == "kib":
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                c = KIBBLE[1] if (ox, oy) != (1, 1) else KIBBLE[3]
                if (ox, oy) == (0, 0):
                    c = KIBBLE[0]
                if 0 <= x + ox < canvas.shape[1] and 0 <= y + oy < canvas.shape[0]:
                    canvas[y + oy, x + ox] = (*HX(c), 255)
        elif kind == "sand":
            if 0 <= x < canvas.shape[1] and 0 <= y < canvas.shape[0]:
                canvas[y, x] = (*HX(SAND[2 if i % 3 else 3]), 255)
        elif kind == "drop":
            for oy in (0, 1):
                if 0 <= x < canvas.shape[1] and 0 <= y + oy < canvas.shape[0]:
                    canvas[y + oy, x] = (*HX(WATER[0 if oy == 0 else 2]), 255)


def stream(canvas, x0, y0, x1, y1, w=2.2):
    """Su akışı: ağızdan yüzeye hafif kavisli şerit, ortası açık."""
    def f(x, y):
        if not (min(y0, y1) <= y <= max(y0, y1)):
            return None
        t = (y - y0) / max(y1 - y0, 1e-6)
        mx = x0 + (x1 - x0) * (t ** 0.6)
        ww = w * (1 - 0.35 * t)
        d = abs(x - mx)
        if d <= ww:
            return WATER[0] if d < ww * 0.35 else WATER[2]
        return None
    render(canvas, f, (min(x0, x1) - 4, y0, max(x0, x1) + 4, y1 + 1))


# --------------------------------------------------------------------------- panel (yakın plan çerçevesi)
def panel():
    c = np.zeros((PH, PW, 4), np.uint8)
    R = 6
    for y in range(PH):
        for x in range(PW):
            qx = max(R - x - 0.5, x + 0.5 - (PW - R), 0)
            qy = max(R - y - 0.5, y + 0.5 - (PH - R), 0)
            if qx * qx + qy * qy > R * R:
                continue
            if y < 30:
                col = WALL[0] if (x // 6) % 2 == 0 else WALL[1]
            elif y < 33:
                col = WALL[2] if y < 32 else FLOOR[3]          # süpürgelik
            else:
                plank = (y - 33) // 9
                off = (plank * 23) % 40
                col = FLOOR[plank % 2]
                if (y - 33) % 9 == 8 or (x + off) % 40 == 0:
                    col = FLOOR[3]
                elif hash01(x // 5, y, plank) < 0.08:
                    col = FLOOR[2]
            c[y, x] = (*HX(col), 255)
    # çerçeve: 1 px dış çizgi
    filled = c[..., 3] > 0
    for y in range(PH):
        for x in range(PW):
            if filled[y, x] and (x == 0 or y == 0 or x == PW - 1 or y == PH - 1 or
                                 not filled[max(y - 1, 0), x] or not filled[min(y + 1, PH - 1), x] or
                                 not filled[y, max(x - 1, 0)] or not filled[y, min(x + 1, PW - 1)]):
                c[y, x] = (*LINE, 255)
    for i in range(5):                                       # kapat (×) — sağ üst
        for x, y in ((PW - 10 + i, 4 + i), (PW - 6 - i, 4 + i)):
            c[y, x] = (*HX("#8E8287"), 255)
    return c


def shadow(canvas, cx, cy, a, b):
    for y in range(int(cy - b - 1), int(cy + b + 2)):
        for x in range(int(cx - a - 1), int(cx + a + 2)):
            if ((x + 0.5 - cx) / a) ** 2 + ((y + 0.5 - cy) / b) ** 2 <= 1 and 0 <= y < PH and 0 <= x < PW:
                canvas[y, x, :3] = (canvas[y, x, :3] * 0.82).astype(np.uint8)


# --------------------------------------------------------------------------- sahneler
def scene_food(bp="mercan"):
    c = panel()
    shadow(c, 58, 72, 28, 4)
    f, bb = bowl_fn(58, 58, "food", 0.55, pal=PALETTES[bp])
    render(c, f, bb)
    ang, bx, by = -140, 90, 22
    f, bb = bag_fn(bx, by, ang, 0.6, True, BAG)
    render(c, f, bb)
    ox, oy = to_panel(bx, by, ang, 12 - 4.5, -19 + 4.5)          # yırtık ağız
    rng = np.random.default_rng(3)
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((ox + (58 - ox) * t + rng.uniform(-2.5, 2.5) * t, oy + 2 + (54 - oy) * t ** 1.3 + rng.uniform(-1, 1)))
    particles(c, pts, "kib")
    return c


def scene_water(bp="mercan"):
    c = panel()
    shadow(c, 54, 72, 28, 4)
    f, bb = bowl_fn(54, 58, "water", 0.5, pal=PALETTES[bp], frame=1)
    render(c, f, bb)
    ang = -62
    jx, jy = 86, 26
    f, bb = jug_fn(jx, jy, ang, 0.55)
    render(c, f, bb)
    sx, sy = jug_spout(jx, jy, ang)
    stream(c, sx, sy + 1, sx - 6, 59)
    tx = sx - 6
    particles(c, [(tx - 5, 55), (tx + 5, 54), (tx - 8, 57), (tx + 8, 56)], "drop")
    return c


CLUMPS = [(-22, 2, 4.2), (-6, 5, 3.6), (14, -1, 4.0), (28, 6, 3.3)]


def scene_litter(lp="gri"):
    c = panel()
    shadow(c, 46, 81, 44, 4)
    f, bb = tray_fn(46, 56, 0.8, CLUMPS, pal=LITTER_PALETTES[lp], lift=2)
    render(c, f, bb)
    shadow(c, 106, 79, 10, 2.5)
    f, bb = bin_fn(106, 62, True)
    render(c, f, bb)
    f, bb = scoop_fn(66, 34, -25, clump=True)
    render(c, f, bb)
    particles(c, [(62, 42), (66, 44), (70, 43), (64, 47), (68, 49), (61, 52)], "sand")
    return c


# --------------------------------------------------------------------------- parçalar
def box(w, h):
    return np.zeros((h, w, 4), np.uint8)


def parts():
    rows = []
    r1 = []
    for L in (0, 0.2, 0.4, 0.6, 0.8, 1.0):
        b = box(62, 36); f, bb = bowl_fn(31, 12, "food", L); render(b, f, (0, 0, 62, 36)); r1.append((b, f"mama {int(L*100)}%"))
    rows.append(r1)
    r2 = []
    for L in (0, 0.3, 0.6, FULL_WATER):
        b = box(62, 36); f, bb = bowl_fn(31, 12, "water", L, frame=0); render(b, f, (0, 0, 62, 36)); r2.append((b, f"su {int(L*100)}%"))
    b = box(50, 48); f, _ = jug_fn(24, 25, 0, 0.8); render(b, f, (0, 0, 50, 48)); r2.append((b, "sürahi"))
    rows.append(r2)
    r3 = []
    for lab, op, left in (("paket kapalı", False, 1.0), ("açık 5/5", True, 1.0), ("açık 3/5", True, 0.6), ("açık 1/5", True, 0.2)):
        b = box(34, 46); f, _ = bag_fn(17, 23, 0, left, op, BAG); render(b, f, (0, 0, 34, 46)); r3.append((b, lab))
    for lab, op, left in (("kum torbası", False, 1.0), ("açık 2/4", True, 0.5)):
        b = box(40, 54); f, _ = bag_fn(20, 27, 0, left, op, SBAG, hw=14, hh=23, kibble=False, sid=1)
        render(b, f, (0, 0, 40, 54)); r3.append((b, lab))
    rows.append(r3)
    r4 = []
    b = box(96, 34); f, _ = tray_fn(48, 16, 1.0, []); render(b, f, (0, 0, 96, 34)); r4.append((b, "kum temiz"))
    b = box(96, 34); f, _ = tray_fn(48, 16, 0.3, CLUMPS); render(b, f, (0, 0, 96, 34)); r4.append((b, "4 topak, kum az"))
    rows.append(r4)
    r5 = []
    b = box(44, 26); f, _ = scoop_fn(14, 12, 0); render(b, f, (0, 0, 44, 26)); r5.append((b, "kürek"))
    b = box(44, 26); f, _ = scoop_fn(14, 12, 0, True); render(b, f, (0, 0, 44, 26)); r5.append((b, "topaklı"))
    b = box(30, 44); f, _ = bin_fn(15, 24, False); render(b, f, (0, 0, 30, 44)); r5.append((b, "kova"))
    b = box(30, 44); f, _ = bin_fn(15, 24, True); render(b, f, (0, 0, 30, 44)); r5.append((b, "kova açık"))
    b = box(30, 20)
    particles(b, [(3, 3), (9, 6), (15, 2), (21, 7)], "kib")
    particles(b, [(4, 13), (9, 15), (14, 12)], "drop")
    particles(b, [(18, 13), (21, 16), (24, 12), (26, 15)], "sand")
    r5.append((b, "tanecikler"))
    rows.append(r5)
    return rows


# --------------------------------------------------------------------------- önizleme
def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def desktop(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    img = np.zeros((h, w, 3), np.float32)
    img[..., 0] = 60 + 40 * xx / w
    img[..., 1] = 110 + 30 * yy / h
    img[..., 2] = 150 + 30 * xx / w
    img[40:200, 30:300] = (235, 236, 240)                   # sahte pencereler
    img[40:62, 30:300] = (200, 203, 210)
    img[120:330, 330:700] = (245, 245, 245)
    img[120:142, 330:700] = (205, 208, 214)
    return img


def preview():
    out = LOCAL / "onizleme"; out.mkdir(parents=True, exist_ok=True)
    tiles = [("Mama", scene_food()), ("Su", scene_water()), ("Kum", scene_litter())]
    TW, TH = PW * SCALE + 80, PH * SCALE + 90
    sheet = Image.new("RGB", (TW * 3, TH), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, (name, c) in enumerate(tiles):
        bg = desktop(TW, TH) * 0.45                          # karartılmış masaüstü
        tile = Image.fromarray(bg.astype(np.uint8))
        im = Image.fromarray(c, "RGBA").resize((PW * SCALE, PH * SCALE), Image.NEAREST)
        tile.paste(im, (40, 50), im)
        sheet.paste(tile, (i * TW, 0))
        d.text((i * TW + 40, 16), f"{name} — yakın plan (120×86, 3×)", fill=(240, 240, 240), font=font(16))
    sheet.save(out / "mini-oyun-sahneler.png")

    rows = parts()
    S = 4
    ft = font(13)
    rh = [max(b.shape[0] for b, _ in r) * S + 28 for r in rows]
    W = max(sum(b.shape[1] * S + 16 for b, _ in r) for r in rows) + 16
    img = Image.new("RGB", (W, sum(rh) + 16), (246, 242, 236))
    d = ImageDraw.Draw(img)
    y = 8
    for r, h in zip(rows, rh):
        x = 12
        for b, lab in r:
            im = Image.fromarray(b, "RGBA")
            im = im.resize((b.shape[1] * S, b.shape[0] * S), Image.NEAREST)
            img.paste(im, (x, y), im)
            d.text((x, y + h - 22), lab, fill=(60, 50, 54), font=ft)
            x += b.shape[1] * S + 16
        y += h
    img.save(out / "mini-oyun-parcalar.png")
    print("yazıldı:", out / "mini-oyun-sahneler.png", out / "mini-oyun-parcalar.png")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if cmd == "preview":
        preview()
    else:
        print(__doc__)
