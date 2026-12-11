"""app/assets/ denetimi (docs/sprite-format.md v2 + ekleri): dosyalar, boyutlar, alfa, kare alanları, manifest,
çeşitler ve geçiş dikişleri (A'nın son karesi = B'nin ilk karesi, piksel piksel ve zemin noktası).

Kullanım:  python3 studio/tools/check_assets.py [app/assets]
Hata varsa çıkış kodu 1. Yalnız sayı/yazı yazar; resim açmaz/göstermez.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "app" / "assets"

# (ad, başladığı döngü, bittiği döngü); "~ad" = o döngünün aynası (yön değiştiren turn)
STAND, SIT, LOAF, SLEEP = "stand_idle", "sit_idle", "loaf_idle", "sleep"
EDGES = [
    ("stand_to_sit", STAND, SIT), ("sit_to_stand", SIT, STAND),
    ("sit_to_loaf", SIT, LOAF), ("loaf_to_sit", LOAF, SIT),
    ("loaf_to_sleep", LOAF, SLEEP), ("sleep_to_loaf", SLEEP, LOAF),
    ("sleep_to_curl", SLEEP, "sleep_curl"), ("curl_to_sleep", "sleep_curl", SLEEP),
    ("sleep_to_side", SLEEP, "sleep_side"), ("side_to_sleep", "sleep_side", SLEEP),
    ("stand_to_walk", STAND, "walk"), ("turn", STAND, "~" + STAND),
    ("sit_to_corner", SIT, "sit_corner"), ("corner_to_sit", "sit_corner", SIT),
    ("loaf_to_front", LOAF, "loaf_front"), ("front_to_loaf", "loaf_front", LOAF),
    ("front_to_sleep_front", "loaf_front", "sleep_front"), ("sleep_front_to_front", "sleep_front", "loaf_front"),
    ("front_to_knead", "loaf_front", "knead_loop"), ("knead_to_front", "knead_loop", "loaf_front"),
    ("stand_to_stalk", STAND, "stalk"), ("stalk_to_stand", "stalk", STAND),
    ("stalk_to_crouch", "stalk", "crouch"),
    ("pounce", "crouch", "@pounce_caught"), ("pounce", "crouch", "@pounce_missed"),
    ("pounce_caught", None, SIT), ("pounce_missed", None, SIT),
    ("walk_to_run", "walk", "run"), ("run_to_walk", "run", "walk"),
    # Adım 9 B — kapta yeme/içme (eki-4)
    ("stand_to_eat", STAND, "eat"), ("eat_to_stand", "eat", STAND),
    ("stand_to_drink", STAND, "drink"), ("drink_to_stand", "drink", STAND),
    # Adım 9 — ense tutma: konma, asılı pozdan (drag_scruff kare 0) başlar, ayakta biter
    ("scruff_land", "drag_scruff", STAND),
    # Adım 9 C — kum kabı: gir → çömel (döngü) → ört → çık
    ("litter_in", STAND, "litter_squat"), ("litter_cover", "litter_squat", "litter_out"),
    ("litter_out", None, STAND),
    # Adım 9 C2 — kapaklı kum kabı: kapıdan girer (son kareler boş) / çıkar (ilk kareler boş)
    ("litter_hooded_in", STAND, None), ("litter_hooded_out", None, STAND),
    # Adım 10 — sevme: oturuştan sevilme döngüsüne ve geri (eki-7)
    ("sit_to_pet", SIT, "pet_purr"), ("pet_to_sit", "pet_purr", SIT),
]
MICROS = {
    STAND: ["stand_blink", "stand_stretch", "stand_look_around", "stand_tail_swish", "wall_scratch"],
    SIT: ["sit_blink", "sit_yawn", "sit_lick", "sit_look_around", "sit_ear_twitch", "sit_tail_swish", "sit_wait_bowl", "head_rub"],
    LOAF: ["loaf_blink", "loaf_lick", "loaf_stretch", "loaf_look_around", "loaf_tail_swish"],
    SLEEP: ["sleep_twitch", "sleep_sigh"],
    "loaf_front": ["front_blink", "front_slow_blink", "knead"],
    "crouch": ["crouch_wiggle"],
}
for st, ms in MICROS.items():
    EDGES += [(m, st, st) for m in ms]
EDGES.append(("loaf_head_track", LOAF, None))     # yön çizelgesi: yalnız kare 0 = loaf_idle
# Bilinen, kabul edilmiş farklar (piksel): turn'ün son karesinde aynalı kedinin bıyığı sol kenarda 1–2 sütun kesik.
KNOWN = {"turn": 4}
# Kedi kapaklı kabın içindeyken kare bilerek boştur (eki-4 C2).
EMPTY_OK = {"litter_hooded_in", "litter_hooded_out"}


def main() -> int:
    errs, warns = [], []
    man = json.loads((ASSETS / "manifest.json").read_text())
    if man.get("version") != 2:
        errs.append(f"manifest version {man.get('version')} (beklenen 2)")
    names = man["animations"]
    if len(set(names)) != len(names):
        errs.append("manifestte tekrar eden ad")
    anims, total = {}, 0
    for n in names:
        pj, pp = ASSETS / f"{n}.json", ASSETS / f"{n}.png"
        if not pj.exists() or not pp.exists():
            errs.append(f"{n}: dosya eksik")
            continue
        meta = json.loads(pj.read_text())
        im = np.asarray(Image.open(pp).convert("RGBA"))
        total += pj.stat().st_size + pp.stat().st_size
        fw, fh, fr = meta["frame_w"], meta["frame_h"], meta["frames"]
        if meta["name"] != n: errs.append(f"{n}: JSON adı {meta['name']}")
        if (fw, fh) != (112, 112): errs.append(f"{n}: kare {fw}x{fh}")
        if meta["view"] not in ("side", "front"): errs.append(f"{n}: view {meta['view']}")
        if im.shape[:2] != (fh, fw * len(fr)): errs.append(f"{n}: PNG {im.shape[1]}x{im.shape[0]}, kare {len(fr)}")
        a = im[..., 3]
        if not np.isin(a, (0, 255)).all(): errs.append(f"{n}: yarı saydam piksel")
        for i, f in enumerate(fr):
            if not (isinstance(f["ms"], int) and 20 <= f["ms"] <= 2000): errs.append(f"{n}[{i}]: ms {f['ms']}")
            if not (0 <= f["ax"] < fw and 0 <= f["ay"] < fh): errs.append(f"{n}[{i}]: ax/ay")
            if not isinstance(f["dx"], int): errs.append(f"{n}[{i}]: dx")
        frames = [im[:, i * fw:(i + 1) * fw] for i in range(len(fr))]
        if n not in EMPTY_OK and any(not (fm[..., 3] > 0).any() for fm in frames): errs.append(f"{n}: boş kare")
        anims[n] = dict(meta=meta, frames=frames)
    props = man.get("props") or {}
    pnames = props.get("names", []) if isinstance(props, dict) else []
    pals = [p["id"] for p in props.get("palettes", [])] if isinstance(props, dict) else []
    if pnames and props.get("default") not in pals: errs.append("props: default paletlerde yok")
    # kum kabı (props.litter tipleri) kap paletlerini değil kum paletlerini kullanır; eski kap paletli PNG'leri Adım 7'de silindi
    litter_props = {t["prop"] for t in ((props.get("litter") or {}).get("types", []) if isinstance(props, dict) else [])}
    for n in pnames:
        if n in litter_props: continue
        pj = ASSETS / f"{n}.json"
        if not pj.exists():
            errs.append(f"{n}: JSON eksik"); continue
        meta = json.loads(pj.read_text())
        idx = [i for st in meta["states"].values() for lay in st.values() for i in lay]
        for pk in pals:
            pp = ASSETS / f"{n}_{pk}.png"
            if not pp.exists():
                errs.append(f"{n}_{pk}: PNG eksik"); continue
            im = np.asarray(Image.open(pp).convert("RGBA"))
            total += pp.stat().st_size
            if im.shape[:2] != (meta["frame_h"], meta["frame_w"] * (max(idx) + 1)): errs.append(f"{n}_{pk}: boyut")
            if not np.isin(im[..., 3], (0, 255)).all(): errs.append(f"{n}_{pk}: yarı saydam piksel")
    lit = props.get("litter") if isinstance(props, dict) else None
    if lit:
        lpals = [p["id"] for p in lit.get("palettes", [])]
        if lit.get("default_palette") not in lpals: errs.append("props.litter: default_palette yok")
        if lit.get("default_type") not in [t["id"] for t in lit.get("types", [])]: errs.append("props.litter: default_type yok")
        for t in lit.get("types", []):
            n = t["prop"]; pnames = pnames + [n]
            pj = ASSETS / f"{n}.json"
            if not pj.exists():
                errs.append(f"{n}: JSON eksik"); continue
            meta = json.loads(pj.read_text())
            idx = [i for st in meta["states"].values() for lay in st.values() for i in lay]
            for pk in lpals:
                pp = ASSETS / f"{n}_{pk}.png"
                if not pp.exists():
                    errs.append(f"{n}_{pk}: PNG eksik"); continue
                im = np.asarray(Image.open(pp).convert("RGBA"))
                total += pp.stat().st_size
                if im.shape[:2] != (meta["frame_h"], meta["frame_w"] * (max(idx) + 1)): errs.append(f"{n}_{pk}: boyut")
                if not np.isin(im[..., 3], (0, 255)).all(): errs.append(f"{n}_{pk}: yarı saydam piksel")
    for n in (props.get("refill") or {}).values() if isinstance(props, dict) else []:
        pnames = pnames + [n]
        pj, pp = ASSETS / f"{n}.json", ASSETS / f"{n}.png"
        if not (pj.exists() and pp.exists()):
            errs.append(f"{n}: JSON/PNG eksik"); continue
        meta = json.loads(pj.read_text())
        idx = [i for st in meta["states"].values() for lay in st.values() for i in lay]
        im = np.asarray(Image.open(pp).convert("RGBA")); total += pp.stat().st_size
        if im.shape[:2] != (meta["frame_h"], meta["frame_w"] * (max(idx) + 1)): errs.append(f"{n}: boyut")
        if not np.isin(im[..., 3], (0, 255)).all(): errs.append(f"{n}: yarı saydam piksel")
        if not (0 <= meta.get("fill_at", -1) <= max(idx)): errs.append(f"{n}: fill_at")
    bal = man.get("balloons") or {}
    for n in bal.get("names", []):
        pnames = pnames + [n]
        pj, pp = ASSETS / f"{n}.json", ASSETS / f"{n}.png"
        if not (pj.exists() and pp.exists()):
            errs.append(f"{n}: JSON/PNG eksik"); continue
        meta = json.loads(pj.read_text())
        im = np.asarray(Image.open(pp).convert("RGBA")); total += pj.stat().st_size + pp.stat().st_size
        fw, fh, fr = meta["frame_w"], meta["frame_h"], meta["frames"]
        if meta.get("name") != n or meta.get("kind") != "balloon": errs.append(f"{n}: name/kind")
        if im.shape[:2] != (fh, fw * fr): errs.append(f"{n}: boyut")
        if not np.isin(im[..., 3], (0, 255)).all(): errs.append(f"{n}: yarı saydam piksel")
        if not (0 <= meta["ax"] < fw and 0 <= meta["ay"] < fh): errs.append(f"{n}: ax/ay")
        for k in ("intro", "loop", "outro"):
            if any(not (0 <= i < fr) for i in meta.get(k, [])): errs.append(f"{n}: {k} sırası")
            if meta.get(k) and not (20 <= meta["ms"].get(k, 0) <= 2000): errs.append(f"{n}: ms {k}")
        if not meta.get("loop"): errs.append(f"{n}: loop yok")
        if any(not (im[:, i * fw:(i + 1) * fw, 3] > 0).any() for i in range(fr)): errs.append(f"{n}: boş kare")
    if bal:
        loops = {a for a in names}
        for k, v in (bal.get("head_top") or {}).items():
            if k not in loops: errs.append(f"balloons.head_top: bilinmeyen anim {k}")
            if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) for x in v)): errs.append(f"balloons.head_top[{k}]")
        if not isinstance(bal.get("gap"), int): errs.append("balloons.gap")
    mg = man.get("minigame") or {}
    if mg:
        mdir = ASSETS / mg.get("dir", "minigame")
        pal_ids = {"props.palettes": [p["id"] for p in (man.get("props") or {}).get("palettes", [])],
                   "props.litter.palettes": [p["id"] for p in ((man.get("props") or {}).get("litter") or {}).get("palettes", [])]}
        nmg = 0
        for n in mg.get("names", []):
            pj = mdir / f"mg_{n}.json"
            if not pj.exists():
                errs.append(f"minigame {n}: JSON eksik"); continue
            meta = json.loads(pj.read_text())
            if meta.get("name") != f"mg_{n}" or meta.get("kind") != "minigame": errs.append(f"minigame {n}: name/kind")
            src = (mg.get("palette_parts") or {}).get(n)
            pngs = [mdir / f"mg_{n}_{pid}.png" for pid in pal_ids.get(src, [])] if src else [mdir / f"mg_{n}.png"]
            if src and not pngs: errs.append(f"minigame {n}: palet listesi boş ({src})")
            if src and meta.get("palettes") != pal_ids[src]: errs.append(f"minigame {n}: palet listesi manifestle aynı değil")
            fw, fh, fr = meta["frame_w"], meta["frame_h"], meta["frames"]
            pv = meta.get("pivot")
            if pv is not None and not (0 <= pv[0] < fw and 0 <= pv[1] < fh): errs.append(f"minigame {n}: pivot")
            for pp in pngs:
                if not pp.exists():
                    errs.append(f"minigame {pp.name}: PNG eksik"); continue
                im = np.asarray(Image.open(pp).convert("RGBA")); total += pp.stat().st_size; nmg += 1
                if im.shape[:2] != (fh, fw * fr): errs.append(f"minigame {pp.name}: boyut")
                if not np.isin(im[..., 3], (0, 255)).all(): errs.append(f"minigame {pp.name}: yarı saydam piksel")
                if any(not (im[:, i * fw:(i + 1) * fw, 3] > 0).any() for i in range(fr)): errs.append(f"minigame {pp.name}: boş kare")
            if "angles" in meta and "mouth" in meta and len(meta["mouth"]) != len(meta["angles"]): errs.append(f"minigame {n}: mouth/angles")
            if "angles" in meta and "spout" in meta and len(meta["spout"]) != len(meta["angles"]): errs.append(f"minigame {n}: spout/angles")
            if "surface_y" in meta and len(meta["surface_y"]) != len(meta["levels"]): errs.append(f"minigame {n}: surface_y/levels")
            if n in ("food_bag", "litter_bag") and fr != meta["opened_start"] + len(meta["angles"]) * len(meta["lefts"]):
                errs.append(f"minigame {n}: kare sayısı (açık açı×kalan)")
            if n == "bowl_water" and fr != len(meta["levels"]) * meta["shimmer_frames"]: errs.append(f"minigame {n}: kare sayısı")
            if n == "hint" and fr != len(meta["names"]): errs.append(f"minigame {n}: ad sayısı")
        print(f"mini oyun: {len(mg.get('names', []))} parça, {nmg} şerit")
    extra = sorted({p.stem for p in ASSETS.glob("*.json")} - set(names) - set(pnames) - {"manifest"})
    if extra: warns.append(f"manifestte olmayan dosyalar: {extra}")

    def frame(spec, first):
        mirror = spec.startswith("~")
        n = spec.lstrip("~@")
        a = anims[n]
        img, f = (a["frames"][0], a["meta"]["frames"][0]) if first else (a["frames"][-1], a["meta"]["frames"][-1])
        ax = f["ax"]
        if mirror:
            img, ax = img[:, ::-1], a["meta"]["frame_w"] - 1 - ax
        return img, (ax, f["ay"])

    def same(x, y):
        """Zemin noktaları üst üste getirilerek piksel farkı (kare dışına taşan sütunlar saydam sayılır)."""
        (ia, pa), (ib, pb) = x, y
        if pa[1] != pb[1]:
            return False, -1, pa, pb
        d = pa[0] - pb[0]
        sb = np.zeros_like(ib)
        if d >= 0: sb[:, d:] = ib[:, :ib.shape[1] - d]
        else: sb[:, :d] = ib[:, -d:]
        diff = int((ia != sb).any(axis=2).sum())
        return diff <= KNOWN.get(name_now[0], 0), diff, pa, pb

    checked = 0
    name_now = [None]
    for name, src, dst in EDGES:
        name_now[0] = name
        if name not in anims:
            errs.append(f"{name}: manifestte yok")
            continue
        for spec, first_of_name in ((src, True), (dst, False)):
            if spec is None:
                continue
            if spec.lstrip("~@") not in anims:
                errs.append(f"{name}: bağlandığı {spec} yok")
                continue
            # src: name'in ilk karesi = spec'in ilk karesi; dst: name'in son karesi = spec'in ilk karesi
            ok, diff, pa, pb = same(frame(name, first_of_name), frame(spec, True))
            checked += 1
            if ok and diff:
                warns.append(f"{name} {'başı' if first_of_name else 'sonu'} ≈ {spec}: {diff} px (bilinen)")
            if not ok:
                errs.append(f"{name} {'başı' if first_of_name else 'sonu'} ≠ {spec} ilk kare ({diff} px, zemin {pa} / {pb})")

    for base, opts in man.get("variants", {}).items():
        if opts[0] != base: errs.append(f"variants[{base}]: ilk ad kendisi olmalı")
        for o in opts:
            if o not in anims or not anims[o]["meta"]["loop"]:
                errs.append(f"variants[{base}]: {o} yok ya da döngü değil")
                continue
            # döngüde son kare ilk kareye akar (tekrarlanmaz) → eş döngülerin İLK kareleri aynı olmalı
            name_now[0] = o
            ok, diff, *_ = same(frame(o, True), frame(base, True))
            checked += 1
            if not ok:
                errs.append(f"variants[{base}]: {o} ilk kare ≠ {base} ilk kare ({diff} px)")
    covered = {e[0] for e in EDGES} | {o for v in man.get("variants", {}).values() for o in v}
    loops = {n for n, a in anims.items() if a["meta"]["loop"]}
    lonely = sorted(set(anims) - covered - loops)
    if lonely: warns.append(f"dikişi denetlenmeyen tek seferlikler: {lonely}")

    nfr = sum(len(a["frames"]) for a in anims.values())
    print(f"{len(anims)} animasyon, {nfr} kare, {total / 1024:.0f} KB, {checked} dikiş denetlendi")
    for w in warns: print("UYARI:", w)
    for e in errs: print("HATA:", e)
    print("TAMAM" if not errs else f"{len(errs)} hata")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
