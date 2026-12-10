"""Adım 9 eşyaları (props): mama kabı, su kabı, kum kabı — piksel sanat, kediyle aynı ölçek (1:1).

Kediye göre ölçü: ayakta omuz yüksekliği ~49 px (≈ 25 cm) → ~2 px/cm.
  kap: ağız 26 px (13 cm), yükseklik 11 px; kum kabı: 80 px uzun, ön duvar 14 px (kedi rahat adım atar).

Her eşya iki katman çizer (docs/sprite-format.md eki-4):
  back  = kedinin ARKASINDA kalan kısım (kabın içi, mama/su yüzeyi, kum yüzeyi, arka kenar)
  front = kedinin ÖNÜNDE kalan kısım (kabın ön duvarı) → kedinin ağzı/patisi kabın içine girmiş görünür.

Kullanım:
  python3 studio/tools/props.py ascii [palet]   # metin dökümü (resim açmadan bakmak için)
  python3 studio/tools/props.py preview         # studio/local/onizleme/props-*.png (Git'e girmez)
  python3 studio/tools/props.py export          # app/assets/prop_<ad>_<palet>.png + prop_<ad>.json + manifest "props"
Paletler: PALETTES (ilk = varsayılan).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "app" / "assets"
LOCAL = ROOT / "studio" / "local"

hexc = lambda h: (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))
LINE = hexc("#3B3236")  # kediyle aynı sıcak dış çizgi (palette.js lineWarm)

# Eşya paletleri (kullanıcı özelleştirmesi, 2026-12-11): her palet üç eşyanın 5 tonunu verir (0 en açık → 4 en koyu).
# Kimlik a-z0-9 (dosya adına girer), ad Türkçe (uygulamanın menüsünde görünür). Sıra = menü sırası; ilki varsayılan.
PALETTES = {
    "mercan": {"name": "Mercan",  # (eski a) mercan seramik mama kabı, deniz yeşili su kabı, adaçayı kum kabı
               "food": ["#F0B5A2", "#DE8C74", "#C46A54", "#9C4E3E", "#6E3830"],
               "water": ["#A8DCD3", "#79C0B5", "#55A096", "#3D7E76", "#2C5B56"],
               "box": ["#DCE5D4", "#C1CFB8", "#A3B39A", "#84957C", "#5F6E5A"]},
    "hardal": {"name": "Hardal ve kobalt",  # (eski b)
               "food": ["#F5DB8E", "#E6BE58", "#C99A35", "#9C7426", "#6B4F1C"],
               "water": ["#A9C3F0", "#7898DE", "#5272C2", "#3B549A", "#2A3B6B"],
               "box": ["#F2EADB", "#E0D4BE", "#C8B99E", "#A8987D", "#7B6E59"]},
    "pastel": {"name": "Pastel",
               "food": ["#FBE0E4", "#F4C3CB", "#E3A2AE", "#C3808E", "#93606B"],
               "water": ["#DDEBFA", "#BFD7F2", "#9BBCE2", "#7898C2", "#58718F"],
               "box": ["#E4F4EA", "#C9E8D4", "#A8D4B8", "#86B396", "#63866F"]},
    "klasik": {"name": "Klasik beyaz-gri",
               "food": ["#FFFFFF", "#ECEBEA", "#D2D0CE", "#AAA7A5", "#7C7977"],
               "water": ["#FFFFFF", "#ECEBEA", "#D2D0CE", "#AAA7A5", "#7C7977"],
               "box": ["#E6E7E9", "#CDCFD3", "#B0B3B9", "#8D9097", "#666970"]},
    "koyu": {"name": "Koyu",
             "food": ["#6E7078", "#55575F", "#43454C", "#33343A", "#24252A"],
             "water": ["#5F6E7C", "#4A5866", "#3A4652", "#2C3640", "#20272F"],
             "box": ["#6A6D72", "#55585D", "#44474B", "#35373B", "#26282B"]},
    "lila": {"name": "Pembe-lila",
             "food": ["#F9C9DA", "#EFA3BF", "#DB7EA0", "#B45E7E", "#83445C"],
             "water": ["#DCCBF2", "#C1A8E6", "#A285D0", "#8066AD", "#5C4980"],
             "box": ["#ECE0F3", "#D9C6E6", "#C0A7D3", "#9C85B1", "#715F82"]},
    "ahsap": {"name": "Doğal ahşap",
              "food": ["#E8C9A0", "#D4A877", "#B98856", "#94683F", "#6A4A2D"],
              "water": ["#DDC6A6", "#C6A57E", "#A9865E", "#866746", "#5F4932"],
              "box": ["#E9DCC4", "#D6C3A2", "#BCA47F", "#998260", "#6E5D45"]},
}
DEFAULT_PALETTE = "mercan"
KIBBLE = ["#D39A62", "#B27542", "#8A552E", "#64391D"]
WATER = ["#EEF9FC", "#BFE6F2", "#8DCDE4", "#63AFCD", "#4A8FAE"]
SAND = ["#F1E6CC", "#E2D2AE", "#CBB88F", "#AF9A72", "#8B7656"]
CLUMP = ["#B59B72", "#947A55", "#735C3D"]
POO = ["#7A5638", "#5C3E27", "#432C1C"]

SS = 4  # alt örnekleme (her pikselde 4×4 nokta; çoğunluk etiketi)


def rasterize(w, h, label_fn):
    """label_fn(x, y) -> etiket (str|None), sürekli koordinatlar. Her pikselde çoğunluk etiketi (None = boş)."""
    out = np.empty((h, w), dtype=object)
    offs = [(i + 0.5) / SS for i in range(SS)]
    for py in range(h):
        for px in range(w):
            cnt = {}
            for oy in offs:
                for ox in offs:
                    lab = label_fn(px + ox, py + oy)
                    cnt[lab] = cnt.get(lab, 0) + 1
            # yarıdan azı doluysa boş (alfa eşiği 0,5 — kedideki pixelize ile aynı); doluysa en sık etiket
            filled = SS * SS - cnt.get(None, 0)
            out[py, px] = (max(((k, v) for k, v in cnt.items() if k is not None), key=lambda kv: kv[1])[0]
                           if filled * 2 > SS * SS else None)
    return out


def outline_ring(lab):
    """Dolu bölgenin dışındaki 1 piksellik halka (4-komşu) — kedideki dış çizgiyle aynı."""
    h, w = lab.shape
    filled = np.array([[v is not None for v in row] for row in lab])
    ring = np.zeros_like(filled)
    for y in range(h):
        for x in range(w):
            if filled[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and filled[yy, xx]:
                    ring[y, x] = True
                    break
    return ring


def hash01(x, y, s=0):
    v = (x * 73856093) ^ (y * 19349663) ^ (s * 83492791)
    return ((v * 2654435761) & 0xFFFFFFFF) / 2**32


# --------------------------------------------------------------------------- kaplar
BW, BH = 32, 16          # kare
BCX, BRY = 16.0, 5.0     # ağız elipsi merkezi
RIM_A, RIM_B = 13.0, 2.6  # ağız elipsi (dış)
IN_A, IN_B = 10.8, 1.45   # iç elips
BASE_Y = 13.6            # gövdenin dibi
FOOT_HW = 8.4


def bowl_half_width(y):
    t = min(max((y - BRY) / (BASE_Y - BRY), 0.0), 1.0)
    return RIM_A - 2.6 * t ** 1.4 - 0.6 * t ** 6


def bowl_labels(kind, level, frame=0):
    """kind: food|water; level: empty|half|full. Etiket: (katman, renk) çiftleri."""
    pal_key = kind

    def lab(x, y):
        dx = x - BCX
        # mama tümseği (dolu): ağız elipsinin üstünde yarım elips
        if kind == "food" and level == "full":
            # tümseğin üst kenarı tırtıklı (tek tek mama taneleri): bazı sütunlar 1 px alçak
            mb = 3.9 - (0.9 if hash01(int(x) // 3, 0, 9) < 0.45 else 0.0)
            e = (dx / 10.2) ** 2 + ((y - BRY) / mb) ** 2
            if y <= BRY and e <= 1:
                return ("back", "kib")
        e_out = (dx / RIM_A) ** 2 + ((y - BRY) / RIM_B) ** 2
        e_in = (dx / IN_A) ** 2 + ((y - BRY) / IN_B) ** 2
        if e_in <= 1:
            return ("back", "in")
        if e_out <= 1:
            return ("back" if y < BRY else "front", "rim")
        # gövde
        if BRY <= y <= BASE_Y and abs(dx) <= bowl_half_width(y):
            # alt köşeler yuvarlak
            hw = bowl_half_width(y)
            if y > BASE_Y - 1.4 and abs(dx) > hw - (1.4 - (BASE_Y - y)) * 1.2:
                return None
            return ("front", "body")
        if BASE_Y < y <= BH - 0.0 and abs(dx) <= FOOT_HW and y <= 15.0:
            return ("front", "foot")
        return None

    raw = rasterize(BW, BH, lab)
    ring = outline_ring(raw)
    return raw, ring


def color_bowl(kind, level, pal, frame=0):
    raw, ring = bowl_labels(kind, level)
    P = [hexc(c) for c in pal[kind]]
    K = [hexc(c) for c in KIBBLE]
    W = [hexc(c) for c in WATER]
    h, w = raw.shape
    back = np.zeros((h, w, 4), np.uint8)
    front = np.zeros((h, w, 4), np.uint8)
    rows_in = {}
    for y in range(h):
        xs = [x for x in range(w) if raw[y, x] is not None and raw[y, x][1] == "in"]
        if xs:
            rows_in[y] = (min(xs), max(xs))
    in_rows = sorted(rows_in)
    for y in range(h):
        for x in range(w):
            v = raw[y, x]
            if v is None:
                if ring[y, x]:
                    # çizgi hangi katmana: komşu dolu pikselin katmanı (önce ön)
                    layers = set()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < w and 0 <= yy < h and raw[yy, xx] is not None:
                            layers.add(raw[yy, xx][0])
                    tgt = front if "front" in layers else back
                    tgt[y, x] = (*LINE, 255)
                continue
            layer, part = v
            tgt = front if layer == "front" else back
            dx = x + 0.5 - BCX
            u = dx / RIM_A  # -1 sol .. +1 sağ
            if part == "rim":
                c = P[0] if (y < BRY and u < 0.55) else (P[1] if y < BRY else (P[0] if u < -0.2 else P[1]))
            elif part == "body":
                band = y < BRY + 2.2  # ağız altındaki dudak bandı (açık)
                if u < -0.62:
                    c = P[2] if not band else P[1]
                elif u < -0.25:
                    c = P[1] if not band else P[0]
                elif u < 0.45:
                    c = P[2] if not band else P[1]
                elif u < 0.78:
                    c = P[3] if not band else P[2]
                else:
                    c = P[4] if not band else P[3]
                if -0.55 < u < -0.38 and BRY + 2.5 < y < BASE_Y - 1.5:
                    c = P[0]  # parlama çizgisi
            elif part == "foot":
                c = P[3] if u < 0.4 else P[4]
            elif part == "kib":
                r = hash01(x, y, 7)
                c = K[0] if r < 0.28 else (K[1] if r < 0.66 else K[2])
                if y >= BRY - 0.5 and r > 0.5:
                    c = K[2]
                if (x + y * 2) % 5 == 0 and y < BRY - 1:
                    c = K[0]
            elif part == "in":
                top = in_rows[0]
                depth = y - top  # 0 = iç elipsin en üst satırı (arka iç duvar)
                n_rows = len(in_rows)
                if kind == "food":
                    if level == "empty":
                        c = P[3] if depth == 0 else P[2]
                        if depth == 0 and u > 0.3:
                            c = P[4]
                    else:  # half / full: kabın içi mama dolu (full'da tümsek de var)
                        if level == "half" and depth == 0:
                            c = P[3]
                        else:
                            r = hash01(x, y, 3)
                            c = K[1] if r < 0.45 else (K[2] if r < 0.8 else K[0])
                            if level == "half" and depth == 1 and r < 0.6:
                                c = K[2]
                else:  # water
                    if level == "empty":
                        c = P[3] if depth == 0 else P[2]
                        if depth == 0 and u > 0.3:
                            c = P[4]
                    else:
                        if level == "half" and depth == 0:
                            c = P[3]
                        else:
                            c = W[2] if depth <= (1 if level == "half" else 0) else W[1]
                            if u > 0.45:
                                c = W[3] if c == W[2] else W[2]
                            # parıltı (2 kare: hafif kayar)
                            gx = -0.35 + 0.12 * frame
                            if abs(u - gx) < 0.1 and depth == n_rows // 2:
                                c = W[0]
                            if abs(u - (gx + 0.32)) < 0.05 and depth == n_rows // 2:
                                c = W[0]
            tgt[y, x] = (*c, 255)
    return back, front


# --------------------------------------------------------------------------- kum kabı
LW, LH = 88, 26
LCX = 44.0
GROUND = 25            # zemin satırı (en alt dolu satır)
F_TOP = 12             # ön duvarın üst satırı → duvar 14 px
F_HW_TOP = 38.5
SAND_TOP = 10          # kum yüzeyinin üst satırı (kedi kabın içinde buraya basar)


# Satır satır sabit genişlikler (pürüzsüz kenar için analitik değil): (ilk x, son x)
FRONT_SPANS = {12: (6, 81)}
FRONT_SPANS.update({y: (5, 82) for y in range(13, 19)})
FRONT_SPANS.update({y: (6, 81) for y in range(19, 24)})
FRONT_SPANS.update({24: (7, 80), 25: (9, 78)})
BACK_SPANS = {8: (8, 79), 9: (6, 81), 10: (6, 81), 11: (6, 81)}


def litter_labels(state):
    raw = np.empty((LH, LW), dtype=object)
    for y, (x0, x1) in FRONT_SPANS.items():
        for x in range(x0, x1 + 1):
            raw[y, x] = ("front", "wall")
    for y, (x0, x1) in BACK_SPANS.items():
        for x in range(x0, x1 + 1):
            if y == 8:
                part = "blip"
            elif x in (x0, x1):
                part = "bside"   # yan duvarların üst kenarı
            elif y == 9:
                part = "bwall"
            else:
                part = "sand"
            raw[y, x] = ("back", part)
    if state == "used":
        # topaklar: kumun içinde koyu lekeler + yüzeyden 1 px taşan tümsekler (arka iç duvarın önünde, satır 9);
        # küçük kaka tümseği (satır 9–11). Arka kenarın (satır 8) üstüne hiçbir şey taşmaz.
        bumps = {"clump": [(22, 9, 4), (21, 10, 6), (57, 9, 3), (56, 10, 5), (68, 10, 3), (13, 11, 3), (47, 11, 2)],
                 "poo": [(37, 9, 4), (36, 10, 6), (37, 11, 4)]}
        for part, rows in bumps.items():
            for (x0, y, n) in rows:
                for x in range(x0, x0 + n):
                    raw[y, x] = ("back", part)
    return raw, outline_ring(raw)


def color_litter(state, pal):
    raw, ring = litter_labels(state)
    P = [hexc(c) for c in pal["box"]]
    S = [hexc(c) for c in SAND]
    CL = [hexc(c) for c in CLUMP]
    PO = [hexc(c) for c in POO]
    h, w = raw.shape
    back = np.zeros((h, w, 4), np.uint8)
    front = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            v = raw[y, x]
            if v is None:
                if ring[y, x]:
                    layers = set()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < w and 0 <= yy < h and raw[yy, xx] is not None:
                            layers.add(raw[yy, xx][0])
                    (front if "front" in layers else back)[y, x] = (*LINE, 255)
                continue
            layer, part = v
            tgt = front if layer == "front" else back
            u = (x + 0.5 - LCX) / F_HW_TOP
            if part == "wall":
                d = y - F_TOP
                if d < 1.5:
                    c = P[0]                      # ön dudak (en açık)
                elif d < 2.5:
                    c = P[2]                      # dudak altı gölge çizgisi
                elif y >= GROUND - 0.5:
                    c = P[3]
                else:
                    c = P[1] if u < 0.55 else P[2]
                    if u > 0.85:
                        c = P[3]
                    if u < -0.86:
                        c = P[2]
                if d >= 2.5 and y < GROUND - 0.5 and -0.78 < u < -0.70:
                    c = P[0]                      # sol parlama
            elif part == "blip":
                c = P[1] if u < 0.6 else P[2]
            elif part == "bside":
                c = P[2] if u < 0 else P[3]
            elif part == "bwall":
                c = P[3] if u < 0.5 else P[4]
            elif part == "sand":
                r = hash01(x, y, 11)
                c = S[1] if r < 0.55 else (S[2] if r < 0.85 else S[0])
                if y < SAND_TOP + 0.9:
                    c = S[0] if r < 0.6 else S[1]   # yüzeyin tepesi ışık alır
            elif part == "clump":
                r = hash01(x, y, 5)
                c = CL[0] if y < SAND_TOP else (CL[1] if r < 0.6 else CL[2])
            elif part == "poo":
                c = PO[0] if y < SAND_TOP else (PO[1] if (x + y) % 3 else PO[2])
            tgt[y, x] = (*c, 255)
    if state == "used":
        # kabın önüne saçılmış birkaç kum tanesi (zemin satırı, ön katman)
        for gx in (2, 5, 83, 86):
            front[GROUND, gx] = (*S[3], 255)
    return back, front


# --------------------------------------------------------------------------- tanımlar
def build(palette=DEFAULT_PALETTE):
    pal = PALETTES[palette]
    props = {}
    for kind in ("food", "water"):
        frames, states = [], {}
        for level in ("empty", "half", "full"):
            nfr = 2 if (kind == "water" and level != "empty") else 1
            st = {"back": [], "front": []}
            for f in range(nfr):
                b, fr = color_bowl(kind, level, pal, f)
                st["back"].append(len(frames)); frames.append(b)
                st["front"].append(len(frames)); frames.append(fr)
            states[level] = st
        props[f"prop_{kind}_bowl"] = dict(w=BW, h=BH, ax=16, ay=15, frames=frames, states=states,
                                           ms=700 if kind == "water" else None,
                                           mouth=[16, 5])
    frames, states = [], {}
    for state in ("clean", "used"):
        b, fr = color_litter(state, pal)
        states[state] = {"back": [len(frames)], "front": [len(frames) + 1]}
        frames += [b, fr]
    props["prop_litter_box"] = dict(w=LW, h=LH, ax=44, ay=GROUND, frames=frames, states=states, ms=None,
                                    floor=[int(SAND_TOP + 0.5), int(F_TOP)])
    return props


def meta_of(name, p):
    m = {"name": name, "kind": "prop", "frame_w": p["w"], "frame_h": p["h"], "ax": p["ax"], "ay": p["ay"],
         "states": p["states"]}
    if p.get("ms"):
        m["ms"] = p["ms"]
    if "mouth" in p:
        m["mouth"] = p["mouth"]
    if "floor" in p:
        m["floor_y"] = p["floor"][0]
        m["rim_y"] = p["floor"][1]
    return m


def strip_of(p):
    n = len(p["frames"])
    im = np.zeros((p["h"], p["w"] * n, 4), np.uint8)
    for i, f in enumerate(p["frames"]):
        im[:, i * p["w"]:(i + 1) * p["w"]] = f
    return Image.fromarray(im, "RGBA")


def composite(p, state, f=0):
    """back + front tek resim (kedi yokken eşyanın görünüşü)."""
    st = p["states"][state]
    k = f % len(st["back"])
    b = p["frames"][st["back"][k]].copy()
    fr = p["frames"][st["front"][k]]
    m = fr[..., 3] > 0
    b[m] = fr[m]
    return b


# --------------------------------------------------------------------------- komutlar
CH = {}


def ascii_dump(palette=DEFAULT_PALETTE):
    """Renk adına göre karakter: eşya tonları 0–4 (0 en açık), k mama, w su, s kum, c topak, p kaka, # çizgi."""
    pal = PALETTES[palette]
    names = {LINE: "#"}
    for group, ch in ((KIBBLE, "k"), (WATER, "w"), (SAND, "s"), (CLUMP, "c"), (POO, "p")):
        for i, h in enumerate(group):
            names[hexc(h)] = ch if i else ch.upper()   # büyük harf = grubun en açığı
    props = build(palette)
    for name, p in props.items():
        tones = pal["box"] if "litter" in name else pal["food" if "food" in name else "water"]
        nm = dict(names)
        nm.update({hexc(h): str(i) for i, h in enumerate(tones)})
        for state in p["states"]:
            im = composite(p, state)
            print(f"== {name} {state} ({p['w']}x{p['h']}, ax {p['ax']} ay {p['ay']})")
            for y in range(p["h"]):
                print("".join("." if im[y, x, 3] == 0 else nm.get(tuple(im[y, x, :3]), "?") for x in range(p["w"])))


def scene_of(props, cat, sit, desk, scene_w=420, scene_h=120):
    """Masaüstü üzerinde 1× sahne: oturan kedi, dolu kaplar, ayakta kedi, kum kabı."""
    scene = desk.crop((900, desk.height - scene_h, 900 + scene_w, desk.height)).convert("RGBA")
    gy = scene_h - 8
    def put(img, ax, ay, x):
        scene.alpha_composite(img, (int(x - ax), int(gy - ay)))
    fb, wb, lb = props["prop_food_bowl"], props["prop_water_bowl"], props["prop_litter_box"]
    put(sit, 48, 109, 40)
    put(Image.fromarray(composite(fb, "full"), "RGBA"), fb["ax"], fb["ay"], 120)
    put(Image.fromarray(composite(wb, "half"), "RGBA"), wb["ax"], wb["ay"], 160)
    put(cat, 48, 109, 230)
    put(Image.fromarray(composite(lb, "clean"), "RGBA"), lb["ax"], lb["ay"], 350)
    return scene


def preview():
    """props-<palet>.png: durumlar 4× + 2× sahne; props-paletler.png: bütün paletlerin 2× sahneleri alt alta."""
    from PIL import ImageDraw
    out = LOCAL / "onizleme"
    out.mkdir(parents=True, exist_ok=True)
    cat = Image.open(ASSETS / "stand_idle.png").convert("RGBA").crop((0, 0, 112, 112))
    sit = Image.open(ASSETS / "sit_idle.png").convert("RGBA").crop((0, 0, 112, 112))
    desk = Image.open(LOCAL / "desktop.jpg").convert("RGB")
    scenes = []
    for pk in PALETTES:
        props = build(pk)
        sc = scene_of(props, cat, sit, desk)
        sc = sc.resize((sc.width * 2, sc.height * 2), Image.NEAREST)
        scenes.append((pk, sc))
        if pk != DEFAULT_PALETTE:
            continue
        items = [(n, s) for n, p in props.items() for s in p["states"]]
        Z = 4
        cells = [Image.fromarray(composite(props[n], s), "RGBA") for n, s in items]
        Wb = sum(c.width * Z + 12 for c in cells) + 12
        top_h = max(c.height for c in cells) * Z + 24
        im = Image.new("RGB", (max(Wb, sc.width + 24), top_h + sc.height + 36), (236, 234, 228))
        x = 12
        for c in cells:
            big = c.resize((c.width * Z, c.height * Z), Image.NEAREST)
            im.paste(big, (x, 12 + (top_h - 24 - big.height)), big)
            x += big.width + 12
        im.paste(sc.convert("RGB"), (12, top_h + 24))
        im.save(out / f"props-{pk}.png")
    # genel bakış: 2 sütun
    cols, pad, lab = 2, 12, 18
    cw, ch = scenes[0][1].width, scenes[0][1].height
    rows = (len(scenes) + cols - 1) // cols
    im = Image.new("RGB", (cols * (cw + pad) + pad, rows * (ch + lab + pad) + pad), (236, 234, 228))
    d = ImageDraw.Draw(im)
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except OSError:
        font = ImageFont.load_default()
    for i, (pk, sc) in enumerate(scenes):
        x = pad + (i % cols) * (cw + pad); y = pad + (i // cols) * (ch + lab + pad)
        d.text((x, y), f"{PALETTES[pk]['name']}  ({pk})", fill=(30, 30, 30), font=font)
        im.paste(sc.convert("RGB"), (x, y + lab))
    im.save(out / "props-paletler.png")
    print("yazıldı", out / "props-paletler.png", im.size)


def export():
    """Her palet için ayrı şerit: prop_<ad>_<palet>.png; geometri/durumlar ortak: prop_<ad>.json (eki-4)."""
    names = None
    for pk in PALETTES:
        props = build(pk)
        names = list(props)
        for name, p in props.items():
            strip_of(p).save(ASSETS / f"{name}_{pk}.png", optimize=True)
            if pk == DEFAULT_PALETTE:
                (ASSETS / f"{name}.json").write_text(json.dumps(meta_of(name, p), indent=1) + "\n")
    man_p = ASSETS / "manifest.json"
    man = json.loads(man_p.read_text())
    man["props"] = {"names": names, "default": DEFAULT_PALETTE,
                    "palettes": [{"id": k, "name": v["name"]} for k, v in PALETTES.items()]}
    man_p.write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n")
    print("dışa aktarıldı:", ", ".join(names), "×", len(PALETTES), "palet")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "ascii"
    arg = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_PALETTE
    {"ascii": lambda: ascii_dump(arg), "preview": preview, "export": export}[cmd]()
